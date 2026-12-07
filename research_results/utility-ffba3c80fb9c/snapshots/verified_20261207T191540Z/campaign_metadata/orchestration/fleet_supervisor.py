#!/usr/bin/env python3
"""Persistent Kakarot coordinator for remote utility-campaign GPU workers.

All claims and terminal states go through the local SQLite coordinator. Remote
attempts use isolated one-job runner ledgers and are never allowed to mutate the
canonical runner status file while the local Kakarot worker is active.
"""
import fcntl
import hashlib
import argparse
import json
import os
import posixpath
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import paramiko

CAMPAIGN = Path('/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c')
REPO = Path('/home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800')
LEDGER = CAMPAIGN / 'ledger/job_ledger_utility.jsonl'
STATUS = LEDGER.with_suffix('.status.json')
DB = CAMPAIGN / 'orchestration/campaign.sqlite3'
INVENTORY = Path('/home/anurag-basistha/machines.md')
ATTEMPTS = CAMPAIGN / 'attempts'
RECEIPTS = CAMPAIGN / 'verified_results/remote_receipts'
COLLECTION = CAMPAIGN / 'verified_results/outputs'
LOG = CAMPAIGN / 'orchestration/logs/fleet-supervisor.log'
COMMIT = 'ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3'
LOCAL_ENV_FINGERPRINT = '4e4476131f6c67d5093a0772be3eef78a6b2f4cf90102014d1314fd558d6d343'
# Kakarot is the coordinator and artifact collector only. Campaign analyses
# must be dispatched to an authorized remote host, never executed locally.
LOCAL_ANALYSIS_EXECUTION_ALLOWED = False
CAMPAIGN_NAME = 'FedQCL_Utility_ffba3c80fb9c'
GATEWAY = ('100.93.38.91', 'anurag', '/home/anurag-basistha/.ssh/id_ed25519')
GATEWAY_LOCK = threading.RLock()
GATEWAY_CLIENT = None
POLL_SECONDS = 600
# A well-sampled profile can use an empirical peak plus a 1 GiB growth cushion
# for Mtech/V100. Other profiles keep their existing conservative estimate.
SAFETY_MIB = 0
EMPIRICAL_PROFILE_HOSTS = {'mtech', 'v100'}
EMPIRICAL_PROFILE_MIN_RUNS = 50
EMPIRICAL_PROFILE_MIN_RUNS_BY_HOST = {'mtech': 16}
EMPIRICAL_PROFILE_GROWTH_MIB = 256
EMPIRICAL_PROFILE_GROWTH_MIB_BY_HOST = {'mtech': 1024}
H100_MIN_COMBINED_FREE_MIB = 23_842  # 25 decimal GB projected free across the H100 pair
L40_MIN_FREE_MIB = 14_306  # 15 decimal GB raw free after any campaign launch
MTECH_MIN_FREE_MIB = 2_862  # 3 decimal GB raw free after any campaign launch
V100_MIN_FREE_MIB = 2_862  # 3 decimal GB raw free after any campaign launch
REMOTE_ANALYSIS_STAGES = ('archive', 'calibration', 'postprocess')
DISABLED_DISPATCH_HOSTS = {'h100'}  # Keep automatic H100 dispatch disabled after the two explicitly requested launches.
REMOTE_ANALYSIS_HOSTS = {'mtech', 'v100', 'iiitd'}
MIN_RAM_MIB = 8192
MIN_DISK_BYTES = 20 * 1024**3
REMOTE = {
    'mtech': {'label':'MtechDEServer1','db_host':'MtechDEServer1','user':'anurag24092','repo':'/home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c','python':'/home/anurag24092/.venvs/fedqcl-sync-py312/bin/python','auth':'password'},
    'v100': {'label':'V100-server','db_host':'V100-server','user':'anurag24092','repo':'/home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c','python':'/home/anurag24092/.venvs/fedqcl-sync-py312/bin/python','auth':'key'},
    'iiitd': {'label':'l40','db_host':'Additional GPU server','user':'anurag','repo':'/home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c','python':'/home/anurag/.venvs/fedqcl-taskil-py312/bin/python','auth':'password'},
    # H100 was re-added for live monitoring and reconciliation of two
    # explicitly requested attempts; DISABLED_DISPATCH_HOSTS prevents extras.
    'h100': {'label':'H100 server (gpu2)','db_host':'H100 server','user':'rl-group4','repo':'/home/rl-group4/Projects/FedQCL_Task-utility-ffba3c80fb9c','python':'/home/rl-group4/.venvs/fedqcl-sync-py312/bin/python','auth':'password'},
}

sys.path.insert(0, str(CAMPAIGN / 'orchestration'))
sys.path.insert(0, str(REPO / 'scripts'))
sys.path.insert(0, str(REPO / 'system'))
import coordinator as coord

STOP = False
STOP_EVENT = threading.Event()


def log(event, **fields):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open('a') as stream:
        stream.write(json.dumps({'at':time.time(),'event':event,**fields},sort_keys=True)+'\n')
        stream.flush()


def stop(_sig, _frame):
    global STOP
    STOP = True
    STOP_EVENT.set()


signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)


def inventory_row(label):
    for line in INVENTORY.read_text().splitlines():
        if not line.lstrip().startswith('|'):continue
        cells=[part.strip() for part in line.strip().strip('|').split('|')]
        if cells and cells[0].casefold()==label.casefold():return cells
    raise RuntimeError('authorized host record not found')


def password_for(label):
    cells=inventory_row(label)
    match=re.search(r'password\s+([^;|]+)',cells[3],re.I)
    if not match: raise RuntimeError('authorized password authentication unavailable')
    return match.group(1).strip()


class GatewayLease:
    """Compatibility handle; remote clients own their tunnel channels, not B550."""
    def close(self):
        # The shared gateway stays open across host probes and reconciliation.
        # It is closed by process exit or replaced when its transport drops.
        pass


def connect(alias):
    global GATEWAY_CLIENT
    cfg=REMOTE[alias]; cells=inventory_row(cfg['label'])
    address=cells[1].split(';')[0].strip()
    # Concurrent SSH handshakes to B550 were intermittently returning EOF and
    # "No existing session". Reuse one authenticated gateway transport and
    # serialize only channel/host handshakes; remote commands remain concurrent.
    with GATEWAY_LOCK:
        if GATEWAY_CLIENT is None or not GATEWAY_CLIENT.get_transport() or not GATEWAY_CLIENT.get_transport().is_active():
            if GATEWAY_CLIENT is not None:
                GATEWAY_CLIENT.close()
            GATEWAY_CLIENT=paramiko.SSHClient()
            GATEWAY_CLIENT.load_system_host_keys()
            GATEWAY_CLIENT.set_missing_host_key_policy(paramiko.RejectPolicy())
            GATEWAY_CLIENT.connect(GATEWAY[0],username=GATEWAY[1],key_filename=GATEWAY[2],timeout=20,banner_timeout=15,auth_timeout=30,allow_agent=True,look_for_keys=False)
            GATEWAY_CLIENT.get_transport().set_keepalive(30)
        gw=GATEWAY_CLIENT
        channel=gw.get_transport().open_channel('direct-tcpip',(address,22),('127.0.0.1',0),timeout=20)
        host=paramiko.SSHClient();host.load_system_host_keys();host.set_missing_host_key_policy(paramiko.RejectPolicy())
        kw={'username':cfg['user'],'sock':channel,'timeout':30,'banner_timeout':15,'auth_timeout':30,'allow_agent':cfg['auth']=='key','look_for_keys':False}
        if cfg['auth']=='password': kw['password']=password_for(cfg['label'])
        else: kw['key_filename']='/home/anurag-basistha/.ssh/codex_v100_access'
        try:
            host.connect(address,**kw)
        except Exception:
            channel.close()
            raise
    return GatewayLease(),host


def remote_exec(host, command, timeout=120):
    _,out,err=host.exec_command('bash -lc '+shlex.quote(command),timeout=timeout)
    stdout=out.read().decode(errors='replace');stderr=err.read().decode(errors='replace')
    code=out.channel.recv_exit_status()
    if code: raise RuntimeError(f'remote command failed ({code}): {stderr[-1500:]}')
    return stdout.strip()


def sha256(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def map_string(value, local_root, remote_root):
    if value.startswith(local_root): return remote_root+value[len(local_root):]
    return value


def map_value(value, local_root, remote_root):
    if isinstance(value,str): return map_string(value,local_root,remote_root)
    if isinstance(value,list): return [map_value(x,local_root,remote_root) for x in value]
    if isinstance(value,dict): return {map_string(k,local_root,remote_root):map_value(v,local_root,remote_root) for k,v in value.items()}
    return value


def status_value(value, local_root, remote_root):
    if isinstance(value,str): return map_string(value,local_root,remote_root)
    if isinstance(value,list): return [status_value(x,local_root,remote_root) for x in value]
    if isinstance(value,dict): return {map_string(k,local_root,remote_root):status_value(v,local_root,remote_root) for k,v in value.items()}
    return value


def migration_targets(c,job):
    """Return only explicitly staged, checkpoint-identified migration targets."""
    targets=[]
    rows=c.execute('SELECT attempt_id FROM attempts WHERE logical_job_id=? ORDER BY attempt_number',(job['id'],)).fetchall()
    for row in rows:
        attempt_dir=ATTEMPTS/row['attempt_id']
        for name in ('migration.json','migration_iiitd.json'):
            path=attempt_dir/name
            if not path.is_file():continue
            if (attempt_dir/'migration_rejected.json').is_file():continue
            try:record=json.loads(path.read_text())
            except (OSError,ValueError):continue
            if record.get('logical_job_id')!=job['id'] or record.get('semantic_id')!=job['semantic_id']:continue
            digest=record.get('checkpoint_sha256')
            if not digest:
                digest=next((x.get('sha256') for x in record.get('transferred_files',[]) if x.get('path')=='checkpoint.pt'),None)
            source=record.get('source_attempt_id')
            if not digest or not source or not record.get('destination_host') or not record.get('destination_gpu_uuid'):continue
            source_row=c.execute('SELECT host,gpu_uuid FROM attempts WHERE attempt_id=? AND logical_job_id=?',(source,job['id'])).fetchone()
            if not source_row:continue
            # Checkpoint signatures include deployment paths and device arguments.
            # Cross-host or cross-device checkpoints cannot be assumed compatible.
            if source_row['host']!=record.get('destination_host') or source_row['gpu_uuid']!=record.get('destination_gpu_uuid'):
                continue
            targets.append({'host':record['destination_host'],'gpu_uuid':record['destination_gpu_uuid'],
                            'source_attempt_id':source,'checkpoint_sha256':digest,
                            'checkpoint_round':record.get('checkpoint_round'),'manifest':str(path)})
    return targets


def matching_migration_target(targets,cfg,gpu):
    return next((x for x in targets if x['host']==cfg['label'] and x['gpu_uuid']==gpu['uuid']),None)


def migration_resume_status(job,cfg,gpu,target,sftp,client,dependency_seed):
    """Verify staged checkpoint and seed the runner state required for --sync-resume."""
    source=ATTEMPTS/target['source_attempt_id']/'job_ledger_attempt.status.json'
    if not source.is_file():raise RuntimeError('migration source attempt state is missing')
    states=json.loads(source.read_text());entry=states.get(job['id'])
    if not entry or entry.get('status') not in ('running','failed'):
        raise RuntimeError('migration source does not contain resumable runner state')
    slot=str(gpu['index'])
    if entry.get('device')!='cuda' or str(entry.get('device_slot'))!=slot:
        raise RuntimeError('migration runner state device binding does not match destination GPU slot')
    mapped=status_value(entry,str(REPO),cfg['repo'])
    if isinstance(mapped.get('command'),list) and mapped['command']:
        mapped['command'][0]=cfg['python']
    expected_dependencies={dep:dependency_seed[dep].get('artifact_sha256',{}) for dep in job.get('dependencies',[])}
    if mapped.get('dependency_artifacts')!=expected_dependencies:
        raise RuntimeError('migration runner state dependency artifacts differ from verified receipts')
    output=remote_path(str(output_root(job)),cfg)
    checkpoint=output+'/checkpoint.pt'
    actual=remote_exec(client,'sha256sum -- '+shlex.quote(checkpoint),timeout=180)
    actual_digest=actual.split()[0] if actual.split() else ''
    if actual_digest!=target['checkpoint_sha256']:
        raise RuntimeError('staged migration checkpoint checksum does not match its manifest')
    try:sftp.stat(output+'/status.json')
    except OSError as exc:raise RuntimeError('staged migration output status is missing') from exc
    return mapped


def output_root(job):
    return Path(job['artifacts'][0]).parent


def local_status_entries():
    return json.loads(STATUS.read_text()) if STATUS.is_file() else {}


def receipt_entry(job_id):
    p=RECEIPTS/(job_id+'.json')
    if not p.is_file(): return None
    return json.loads(p.read_text())['runner_entry']


def get_entry(job_id, canonical):
    # A strict remote receipt supersedes any older local runner-status entry.
    # This matters when an out-of-scope local attempt is rerun remotely.
    return receipt_entry(job_id) or canonical.get(job_id)


def dependency_closure(jid, by_id):
    seen=set()
    def visit(i):
        if i in seen:return
        seen.add(i)
        for d in by_id[i]['dependencies']:visit(d)
    visit(jid)
    return seen


def ensure_entry(c,job_id,by_id,canonical,seen=None):
    row=c.execute('SELECT current_state FROM jobs WHERE logical_job_id=?',(job_id,)).fetchone()
    if not row or row[0]!='VERIFIED_COMPLETE':return None
    entry=get_entry(job_id,canonical)
    if entry and entry.get('status')=='completed':return entry
    seen=set() if seen is None else seen
    if job_id in seen:return None
    seen.add(job_id)
    job=by_id[job_id];dependencies={}
    for dep in job['dependencies']:
        value=ensure_entry(c,dep,by_id,canonical,seen)
        if not value:return None
        dependencies[dep]=value
    module=runner_module()
    if not module.valid(job):return None
    entry={'status':'completed','exit_code':0,'artifact_sha256':module.artifact_digests(job),'dependency_artifacts':{d:dependencies[d].get('artifact_sha256',{}) for d in job['dependencies']}}
    RECEIPTS.mkdir(parents=True,exist_ok=True);path=RECEIPTS/(job_id+'.json')
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps({'logical_job_id':job_id,'semantic_id':job['semantic_id'],'source_commit':COMMIT,'validation':'local artifact validator passed while rebuilding a missing runner receipt','runner_entry':entry,'artifact_checksums':entry['artifact_sha256'],'completed_at':time.time()},indent=2,sort_keys=True)+'\n');os.replace(tmp,path)
    return entry


def completed_dependencies(c, jid, by_id):
    closure=dependency_closure(jid,by_id)-{jid};canonical=local_status_entries()
    for dep in closure:
        if not ensure_entry(c,dep,by_id,canonical):return None
    return closure


def expected_vram(job):
    clients=int(job['config'].get('clients',5))
    base=4400 if clients<=5 else 8800
    if job['config'].get('selection_mode','fixed')!='fixed':base+=1536
    return base


def memory_class(job):
    cfg=job['config'];n=int(cfg.get('clients',5));cf=len(cfg.get('counterfactual_rounds',[]));all_subsets=int(bool(cfg.get('all_subsets')));selection=cfg.get('selection_mode','fixed')
    return f'n{n}-cf{cf}-all{all_subsets}-{selection}'


def empirical_profile_ready(alias,profile):
    threshold=EMPIRICAL_PROFILE_MIN_RUNS_BY_HOST.get(alias,EMPIRICAL_PROFILE_MIN_RUNS)
    return bool(profile) and int(profile.get('runs',0))>=threshold


def empirical_profile_growth_mib(alias):
    return EMPIRICAL_PROFILE_GROWTH_MIB_BY_HOST.get(alias,EMPIRICAL_PROFILE_GROWTH_MIB)


def min_ram_for(job):
    return 2048 if int(job['config'].get('clients',5))<=5 else 4096


def host_ram_has_capacity(raw_available_mib,expected_job_mib,minimum_free_mib=MIN_RAM_MIB):
    """Keep a real RAM floor after the candidate's estimated host-memory need."""
    return int(raw_available_mib)>=int(expected_job_mib)+int(minimum_free_mib)


def read_snapshot(host, repo):
    script='''set -e
nvidia-smi --query-gpu=index,uuid,name,memory.total,memory.used,memory.free --format=csv,noheader,nounits
printf "@@APPS@@\\n"
nvidia-smi --query-compute-apps=gpu_uuid,pid,used_gpu_memory --format=csv,noheader,nounits || true
printf "@@RAM@@\\n"; free -m
printf "@@DISK@@\\n"; df -B1 --output=avail "$HOME" | tail -1
printf "@@CPUS@@\\n"; nproc
printf "@@PIDS@@\\n"; ps -e -o pid=,ppid=
'''
    out=remote_exec(host,script,timeout=40)
    parts=re.split(r'@@(APPS|RAM|DISK|CPUS|PIDS)@@\n',out)
    gpu_rows=[x.strip() for x in parts[0].splitlines() if x.strip()]
    sections=dict(zip(parts[1::2],parts[2::2]))
    apps_txt=sections.get('APPS','');ram_txt=sections.get('RAM','');disk_txt=sections.get('DISK','');cpu_txt=sections.get('CPUS','');pids_txt=sections.get('PIDS','')
    gpus=[]
    for line in gpu_rows:
        q=[x.strip() for x in line.split(',')]
        if len(q)==6:
            gpus.append({'index':q[0],'uuid':q[1],'model':q[2],'total':int(q[3]),'used':int(q[4]),'free':int(q[5])})
    apps=[]
    for line in apps_txt.splitlines():
        q=[x.strip() for x in line.split(',')]
        if len(q)==3:
            try:apps.append({'uuid':q[0],'pid':int(q[1]),'mib':int(q[2])})
            except ValueError:pass
    ram_lines=ram_txt.splitlines();ram_avail=int(ram_lines[1].split()[6]) if len(ram_lines)>1 else 0
    try:disk=int(disk_txt.strip().splitlines()[-1])
    except (ValueError,IndexError):disk=0
    try:cpus=int(cpu_txt.strip().splitlines()[-1])
    except (ValueError,IndexError):cpus=1
    parents={}
    for line in pids_txt.splitlines():
        q=line.split()
        if len(q)==2:
            try:parents[int(q[0])]=int(q[1])
            except ValueError:pass
    return {'gpus':gpus,'apps':apps,'ram':ram_avail,'disk':disk,'cpus':cpus,'parents':parents}


def descendants(pid, parents):
    if not pid:return set()
    result={int(pid)};changed=True
    while changed:
        changed=False
        for child,parent in parents.items():
            if parent in result and child not in result:result.add(child);changed=True
    return result


def sftp_mkdirs(sftp, path):
    cur='/'
    for part in Path(path).parts:
        if part in ('/',''):continue
        cur=posixpath.join(cur,part)
        try:sftp.stat(cur)
        except OSError:
            try:sftp.mkdir(cur)
            except OSError:
                sftp.stat(cur)


def remote_file_sha(host, path):
    out=remote_exec(host,'sha256sum '+shlex.quote(path),timeout=300)
    return out.split()[0]


def put_verified_file(host,sftp,local_path,remote_path):
    local_path=Path(local_path);expected=sha256(local_path)
    try:sftp.stat(remote_path)
    except OSError:
        # Keep stale partial files for diagnosis, but isolate this transfer so
        # an abandoned temporary from an earlier attempt cannot block retries.
        partial=remote_path+'.partial.'+uuid.uuid4().hex
        sftp.put(str(local_path),partial,confirm=True)
        if remote_file_sha(host,partial)!=expected:raise RuntimeError(f'control-file checksum mismatch: {remote_path}')
        sftp.rename(partial,remote_path)
    else:
        if remote_file_sha(host,remote_path)!=expected:raise RuntimeError(f'existing remote control file differs; preserving: {remote_path}')


def upload_tree(host,sftp,local_dir,remote_dir):
    local_dir=Path(local_dir)
    if not local_dir.is_dir():raise RuntimeError(f'dependency output missing locally: {local_dir}')
    sftp_mkdirs(sftp,remote_dir)
    manifest=[]
    for root,dirs,files in os.walk(local_dir):
        rel=Path(root).relative_to(local_dir)
        rdir=str(Path(remote_dir)/rel)
        sftp_mkdirs(sftp,rdir)
        for name in files:
            lp=Path(root)/name;rp=str(Path(rdir)/name);digest=sha256(lp)
            relative=(rel/name).as_posix()
            if '\n' in relative or '\r' in relative or '\\' in relative:
                raise RuntimeError(f'unsupported dependency filename for checksum manifest: {relative!r}')
            manifest.append(f'{digest}  {relative}\n')
            try:sftp.stat(rp)
            except OSError:
                # Use an attempt-specific temporary path. Preserve abandoned
                # remote partials while allowing a verified retry to proceed.
                partial=rp+'.partial.'+uuid.uuid4().hex
                sftp.put(str(lp),partial,confirm=True)
                sftp.rename(partial,rp)
            else:
                pass
    if not manifest:raise RuntimeError(f'dependency output tree is empty: {local_dir}')
    local_manifest=None;remote_manifest=posixpath.join(remote_dir,'.fedqcl-transfer-'+str(uuid.uuid4())+'.sha256')
    try:
        fd,local_manifest=tempfile.mkstemp(prefix='fedqcl-transfer-',suffix='.sha256')
        with os.fdopen(fd,'w') as stream:stream.writelines(manifest)
        sftp.put(local_manifest,remote_manifest,confirm=True)
        remote_exec(host,'cd '+shlex.quote(remote_dir)+' && sha256sum -c '+shlex.quote(posixpath.basename(remote_manifest))+' >/dev/null',timeout=600)
    finally:
        if local_manifest:
            try:os.unlink(local_manifest)
            except FileNotFoundError:pass
        try:sftp.remove(remote_manifest)
        except OSError:pass


def download_tree(host,sftp,remote_dir,local_dir):
    local_dir=Path(local_dir);local_dir.mkdir(parents=True,exist_ok=True)
    def walk(rdir,ldir):
        for entry in sftp.listdir_attr(rdir):
            rp=rdir.rstrip('/')+'/'+entry.filename;lp=ldir/entry.filename
            if stat.S_ISDIR(entry.st_mode):
                lp.mkdir(parents=True,exist_ok=True);walk(rp,lp)
            elif stat.S_ISREG(entry.st_mode):
                if lp.exists():
                    if sha256(lp)==remote_file_sha(host,rp):continue
                    raise RuntimeError(f'local result already differs; preserving it: {lp}')
                tmp=lp.with_name(lp.name+'.partial');sftp.get(rp,str(tmp))
                if sha256(tmp)!=remote_file_sha(host,rp):raise RuntimeError(f'result checksum mismatch: {rp}')
                os.replace(tmp,lp)
    walk(remote_dir,local_dir)


def mapped_job(job,cfg):
    local=str(REPO);remote=cfg['repo'];j=map_value(job,local,remote)
    j['command'][0]=cfg['python']
    return j


def relocate_paths(value,overrides):
    """Map verified dependency roots into an attempt-isolated staging tree."""
    if isinstance(value,str):
        for source,destination in sorted(overrides.items(),key=lambda item:len(item[0]),reverse=True):
            if value==source or value.startswith(source.rstrip('/')+'/'):
                return destination+value[len(source):]
        return value
    if isinstance(value,list):return [relocate_paths(x,overrides) for x in value]
    if isinstance(value,dict):return {relocate_paths(k,overrides):relocate_paths(v,overrides) for k,v in value.items()}
    return value


def remote_path(path,cfg):
    return map_string(str(path),str(REPO),cfg['repo'])


def attempt_output_job(job,cfg,remote_attempt):
    """Map fresh-attempt outputs to an attempt-specific remote directory."""
    mapped=mapped_job(job,cfg)
    canonical=remote_path(str(output_root(job)),cfg)
    destination=posixpath.join(remote_attempt,'output')
    def relocate(value):
        if isinstance(value,str):
            if value==canonical:return destination
            if value.startswith(canonical.rstrip('/')+'/'):
                return destination+value[len(canonical):]
            return value
        if isinstance(value,list):return [relocate(x) for x in value]
        if isinstance(value,dict):return {relocate(k):relocate(v) for k,v in value.items()}
        return value
    return relocate(mapped),destination


def analysis_ram_requirement(job):
    return 8192 if job.get('stage')=='calibration' else 65536


def host_resource_reservations(active,by_id):
    """Reserve host RAM and disk for this campaign's active remote attempts."""
    ram=0;disk=0
    for attempt in active:
        meta_path=ATTEMPTS/attempt['attempt_id']/'attempt.json'
        try:meta=json.loads(meta_path.read_text())
        except (OSError,ValueError):meta={}
        job=by_id[attempt['logical_job_id']]
        ram+=int(meta.get('expected_ram_mib',min_ram_for(job)))
        disk+=int(meta.get('expected_disk_bytes',2*1024**3))
    return ram,disk


def dependency_transfer_bytes(dependency_ids,by_id):
    total=0;seen_roots=set()
    for jid in dependency_ids:
        job=by_id[jid]
        if job['kind'] not in ('train','calibration','analysis') or not job.get('artifacts'):continue
        root=output_root(job)
        if root in seen_roots:continue
        seen_roots.add(root)
        if not root.is_dir():raise FileNotFoundError(f'verified dependency output is not present locally: {root}')
        for current,dirs,files in os.walk(root):
            for name in files:total+=os.path.getsize(Path(current)/name)
    return total


def remote_analysis_job(job,cfg,remote_attempt,remote_campaign_ledger):
    mapped=mapped_job(job,cfg);local_output=output_root(job)
    remote_canonical=remote_path(str(local_output),cfg);remote_output=posixpath.join(remote_attempt,'output')
    artifacts=[]
    for path in job.get('artifacts',[]):
        try:relative=Path(path).relative_to(local_output).as_posix()
        except ValueError as exc:raise RuntimeError('analysis artifact escapes its output root') from exc
        artifacts.append(posixpath.join(remote_output,relative))
    mapped['artifacts']=artifacts
    command=[];ledger_rewritten=False
    for index,value in enumerate(mapped['command']):
        if value=='--ledger' and index+1<len(mapped['command']):
            command.extend((value,remote_campaign_ledger));ledger_rewritten=True
        elif index and mapped['command'][index-1]=='--ledger':
            continue
        else:
            command.append(value.replace(remote_canonical,remote_output))
    # Some analysis tools consume the campaign ledger directly; others (such
    # as the archive audit) are self-contained. The outer run_campaign command
    # always receives the isolated attempt ledger, so an inner --ledger option
    # is optional.
    mapped['command']=command
    return mapped


def make_attempt_files(c,job,aid,alias,cfg,client,sftp,gpu,by_id,dep_closure,expected,resume_entry=None):
    attempt=ATTEMPTS/aid;attempt.mkdir(parents=True,exist_ok=False)
    remote_attempt=f'/home/{cfg["user"]}/Projects/{CAMPAIGN_NAME}/attempts/{aid}'
    sftp_mkdirs(sftp,remote_attempt)
    canonical=local_status_entries()
    # Required model/calibration outputs are copied and hash checked before launch.
    for dep in dep_closure:
        djob=by_id[dep]
        if djob['kind'] in ('train','calibration','analysis') and djob.get('artifacts'):
            src=output_root(djob);dst=remote_path(src,cfg)
            upload_tree(client,sftp,src,dst)
    closure=dependency_closure(job['id'],by_id)
    rows={x:mapped_job(by_id[x],cfg) for x in closure}
    if resume_entry is None:
        rows[job['id']],remote_output=attempt_output_job(job,cfg,remote_attempt)
    else:
        # A migration resume uses only its explicitly verified staged checkpoint.
        remote_output=remote_path(str(output_root(job)),cfg)
    (attempt/'job_ledger_attempt.jsonl').write_text(''.join(json.dumps(rows[x],sort_keys=True)+'\n' for x in by_id if x in closure))
    seed={}
    for dep in dep_closure:
        entry=ensure_entry(c,dep,by_id,canonical)
        if not entry or entry.get('status')!='completed':raise RuntimeError(f'no validated runner receipt for dependency {dep}')
        seed[dep]=status_value(entry,str(REPO),cfg['repo'])
    if resume_entry is not None:seed[job['id']]=resume_entry
    (attempt/'job_ledger_attempt.status.json').write_text(json.dumps(seed,indent=2,sort_keys=True)+'\n')
    put_verified_file(client,sftp,attempt/'job_ledger_attempt.jsonl',remote_attempt+'/job_ledger_attempt.jsonl')
    put_verified_file(client,sftp,attempt/'job_ledger_attempt.status.json',remote_attempt+'/job_ledger_attempt.status.json')
    jid=job['id'];session='fedqclutil-'+aid[:8]
    remote_log=remote_attempt+'/session.log';remote_exit=remote_attempt+'/exit_code';remote_pid=remote_attempt+'/worker.pid'
    # main.py maps -did to CUDA_VISIBLE_DEVICES. Pass the NVML index selected
    # by the coordinator; hard-coding 0 silently placed GPU-1 reservations on
    # GPU 0 even when the launcher exported the selected UUID.
    cmd=[cfg['python'],cfg['repo']+'/scripts/run_campaign.py','--ledger',remote_attempt+'/job_ledger_attempt.jsonl','--job-id',jid,'--resume','--device','cuda','--gpu-id',str(gpu['index']),'--workers','1']
    launch='\n'.join([
        '#!/usr/bin/env bash','set -uo pipefail',
        'cd '+shlex.quote(cfg['repo']+'/system'),
        'export CUDA_VISIBLE_DEVICES='+shlex.quote(gpu['uuid']),
        'export PYTHONUNBUFFERED=1',
        'export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c',
        'cmd=('+ ' '.join(shlex.quote(x) for x in cmd) +')',
        '"${cmd[@]}" >> '+shlex.quote(remote_log)+' 2>&1 &',
        'pid=$!; printf "%s\\n" "$pid" > '+shlex.quote(remote_pid),
        'wait "$pid"; rc=$?',
        'printf "%s\\n" "$rc" > '+shlex.quote(remote_exit+'.tmp'),
        'mv '+shlex.quote(remote_exit+'.tmp')+' '+shlex.quote(remote_exit),
        'exit "$rc"',''])
    (attempt/'launch.sh').write_text(launch);(attempt/'launch.sh').chmod(0o700)
    remote_launch=remote_attempt+'/launch.sh'
    put_verified_file(client,sftp,attempt/'launch.sh',remote_launch);remote_exec(client,'chmod 700 '+shlex.quote(remote_launch))
    actual_command=['CUDA_VISIBLE_DEVICES='+gpu['uuid'],*cmd]
    actual_workdir=cfg['repo']+'/system'
    meta={'attempt_id':aid,'logical_job_id':jid,'semantic_id':job['semantic_id'],'host':alias,'remote_user':cfg['user'],'repo':cfg['repo'],'remote_attempt':remote_attempt,'session':session,'remote_pid_file':remote_pid,'remote_exit_file':remote_exit,'remote_status_file':remote_attempt+'/job_ledger_attempt.status.json','remote_log':remote_log,'remote_output':remote_output,'local_output':str(output_root(job)),'source_commit':COMMIT,'gpu_uuid':gpu['uuid'],'expected_vram_mib':expected,'safety_margin_mib':SAFETY_MIB,'actual_command':actual_command,'working_directory':actual_workdir,'created_at':time.time()}
    c.execute('UPDATE attempts SET exact_command_json=?,working_directory=?,output_directory=?,log_path=?,checkpoint_path=? WHERE attempt_id=?',(json.dumps(actual_command),actual_workdir,remote_output,remote_log,remote_output+'/checkpoint.pt',aid))
    (attempt/'attempt.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
    return meta,remote_launch


def make_remote_analysis_files(c,job,aid,alias,cfg,client,sftp,by_id,dep_closure,dependency_bytes,expected_ram):
    attempt=ATTEMPTS/aid;attempt.mkdir(parents=True,exist_ok=True)
    remote_attempt=f'/home/{cfg["user"]}/Projects/{CAMPAIGN_NAME}/attempts/{aid}'
    sftp_mkdirs(sftp,remote_attempt)
    canonical=local_status_entries()
    output_overrides={}
    for dep in dep_closure:
        djob=by_id[dep]
        if djob['kind'] in ('train','calibration','analysis') and djob.get('artifacts'):
            remote_root=remote_path(str(output_root(djob)),cfg)
            staged_root=posixpath.join(remote_attempt,'dependencies',dep)
            output_overrides[remote_root]=staged_root
            upload_tree(client,sftp,output_root(djob),staged_root)
    remote_campaign_ledger=remote_attempt+'/campaign_job_ledger_utility.jsonl'
    rows={jid:relocate_paths(mapped_job(by_id[jid],cfg),output_overrides)
          for jid in dependency_closure(job['id'],by_id)}
    rows[job['id']]=relocate_paths(remote_analysis_job(job,cfg,remote_attempt,remote_campaign_ledger),output_overrides)
    # Staged verified outputs retain the effective sync_output path recorded
    # in their resolved config. That path is provenance from the original
    # training attempt; relocating the artifact tree must not rewrite it to
    # the new staging directory or strict reuse validation rejects the copy.
    def preserve_resolved_sync_output(staged,original):
        flags=staged.get('config',{}).get('expected_flags',{})
        if original.get('kind')!='train' or 'sync_output' not in flags:return
        resolved=json.loads((output_root(original)/'config.json').read_text())
        recorded=resolved.get('sync_output')
        if not recorded:raise RuntimeError(f"verified source {original['semantic_id']} lacks resolved sync_output")
        flags['sync_output']=recorded
    for dep in dep_closure:
        preserve_resolved_sync_output(rows[dep],by_id[dep])
    for source in rows[job['id']].get('config',{}).get('source_jobs',[]):
        original=by_id.get(source.get('id'))
        if original:preserve_resolved_sync_output(source,original)
    ledger_path=attempt/'job_ledger_attempt.jsonl'
    ledger_path.write_text(''.join(json.dumps(rows[jid],sort_keys=True)+'\n' for jid in by_id if jid in rows))
    seed={}
    for dep in dep_closure:
        entry=ensure_entry(c,dep,by_id,canonical)
        if not entry or entry.get('status')!='completed':raise RuntimeError(f'no validated runner receipt for analysis dependency {dep}')
        seed[dep]=relocate_paths(status_value(entry,str(REPO),cfg['repo']),output_overrides)
    state_path=attempt/'job_ledger_attempt.status.json'
    state_path.write_text(json.dumps(seed,indent=2,sort_keys=True)+'\n')
    campaign_path=attempt/'campaign_job_ledger_utility.jsonl'
    campaign_path.write_text(''.join(json.dumps(relocate_paths(mapped_job(row,cfg),output_overrides),sort_keys=True)+'\n' for row in by_id.values()))
    put_verified_file(client,sftp,ledger_path,remote_attempt+'/job_ledger_attempt.jsonl')
    put_verified_file(client,sftp,state_path,remote_attempt+'/job_ledger_attempt.status.json')
    put_verified_file(client,sftp,campaign_path,remote_campaign_ledger)
    jid=job['id'];session='fedqclanalysis-'+aid[:8]
    remote_log=remote_attempt+'/session.log';remote_exit=remote_attempt+'/exit_code';remote_pid=remote_attempt+'/worker.pid'
    remote_output=remote_attempt+'/output'
    cmd=[cfg['python'],cfg['repo']+'/scripts/run_campaign.py','--ledger',remote_attempt+'/job_ledger_attempt.jsonl','--job-id',jid,'--resume','--device','cpu','--workers','1']
    launch='\n'.join([
        '#!/usr/bin/env bash','set -uo pipefail','cd '+shlex.quote(cfg['repo']),
        'export PYTHONUNBUFFERED=1','export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c',
        'cmd=('+ ' '.join(shlex.quote(x) for x in cmd) +')','"${cmd[@]}" >> '+shlex.quote(remote_log)+' 2>&1 &',
        'pid=$!; printf "%s\\n" "$pid" > '+shlex.quote(remote_pid),'wait "$pid"; rc=$?',
        'printf "%s\\n" "$rc" > '+shlex.quote(remote_exit+'.tmp'),'mv '+shlex.quote(remote_exit+'.tmp')+' '+shlex.quote(remote_exit),
        'exit "$rc"',''])
    (attempt/'launch.sh').write_text(launch);(attempt/'launch.sh').chmod(0o700)
    remote_launch=remote_attempt+'/launch.sh';put_verified_file(client,sftp,attempt/'launch.sh',remote_launch)
    remote_exec(client,'chmod 700 '+shlex.quote(remote_launch))
    actual_workdir=cfg['repo'];actual_command=cmd
    local_output=str(output_root(job))
    meta={'attempt_id':aid,'logical_job_id':jid,'semantic_id':job['semantic_id'],'host':alias,
          'remote_user':cfg['user'],'repo':cfg['repo'],'remote_attempt':remote_attempt,
          'session':session,'remote_pid_file':remote_pid,'remote_exit_file':remote_exit,
          'remote_status_file':remote_attempt+'/job_ledger_attempt.status.json','remote_log':remote_log,
          'remote_output':remote_output,'local_output':local_output,'source_commit':COMMIT,
          'gpu_uuid':None,'gpu_index':'cpu','expected_vram_mib':0,'expected_ram_mib':expected_ram,
          'dependency_transfer_bytes':dependency_bytes,'safety_margin_mib':0,
          'actual_command':actual_command,'working_directory':actual_workdir,'created_at':time.time()}
    c.execute('UPDATE attempts SET exact_command_json=?,working_directory=?,output_directory=?,log_path=?,checkpoint_path=NULL WHERE attempt_id=?',
              (json.dumps(actual_command),actual_workdir,remote_output,remote_log,aid))
    (attempt/'attempt.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
    return meta,remote_launch


def claim_remote_analysis(c,job,alias):
    """Atomically claim a CPU analysis job for one authorized remote host."""
    if alias not in REMOTE_ANALYSIS_HOSTS:
        raise ValueError(f'remote CPU analysis is disabled on host {alias}')
    now=time.time();c.execute('BEGIN IMMEDIATE')
    try:
        live=c.execute("SELECT 1 FROM attempts WHERE gpu_index='cpu' AND state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED') LIMIT 1").fetchone()
        if live:c.execute('ROLLBACK');return None
        row=c.execute("SELECT * FROM jobs WHERE logical_job_id=? AND current_state IN ('READY','RETRY_READY') AND job_kind='analysis'",(job['id'],)).fetchone()
        if not row:c.execute('ROLLBACK');return None
        deps=json.loads(row['dependencies_json'])
        for dep in deps:
            state=c.execute('SELECT current_state FROM jobs WHERE logical_job_id=?',(dep,)).fetchone()
            if not state or state[0]!='VERIFIED_COMPLETE':c.execute('ROLLBACK');return None
        attempt_number=int(row['attempt_number'])+1;aid=str(uuid.uuid4())
        cfg=REMOTE[alias];remote_attempt=f'/home/{cfg["user"]}/Projects/{CAMPAIGN_NAME}/attempts/{aid}'
        command=[cfg['python'],cfg['repo']+'/scripts/run_campaign.py','--ledger',remote_attempt+'/job_ledger_attempt.jsonl','--job-id',job['id'],'--resume','--device','cpu','--workers','1']
        output=remote_attempt+'/output';remote_log=remote_attempt+'/session.log'
        c.execute('''INSERT INTO attempts(attempt_id,logical_job_id,attempt_number,state,host,gpu_index,gpu_uuid,expected_vram_mib,reserved_vram_mib,exact_command_json,working_directory,output_directory,log_path,checkpoint_path,submitted_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                  (aid,job['id'],attempt_number,'CLAIMED',REMOTE[alias]['db_host'],'cpu',None,0,0,json.dumps(command),cfg['repo'],output,remote_log,None,now))
        c.execute("UPDATE jobs SET current_state='CLAIMED',attempt_number=?,active_attempt_id=?,assigned_host=?,gpu_index='cpu',gpu_uuid=NULL,expected_vram_mib=0,reserved_vram_mib=0,submitted_at=?,progress_at=? WHERE logical_job_id=?",
                  (attempt_number,aid,REMOTE[alias]['db_host'],now,now,job['id']))
        coord.event(c,job['id'],aid,'CLAIMED',{'host':REMOTE[alias]['db_host'],'device':'remote-cpu','stage':job['stage']})
        c.execute('COMMIT');return {'attempt_id':aid,'attempt_number':attempt_number}
    except Exception:
        if c.in_transaction:c.execute('ROLLBACK')
        raise


def dispatch_remote_analysis(c,alias,cfg,client,snapshot,by_id):
    """Launch one dependency-ready CPU analysis on an allowed remote host."""
    if alias not in REMOTE_ANALYSIS_HOSTS:return False
    if c.execute("SELECT 1 FROM attempts WHERE gpu_index='cpu' AND state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED') LIMIT 1").fetchone():return False
    active=current_remote_attempts(c,alias);_,disk_reserved=host_resource_reservations(active,by_id)
    stage_values=','.join("'"+stage+"'" for stage in REMOTE_ANALYSIS_STAGES)
    stage_order=' '.join(f"WHEN '{stage}' THEN {index}" for index,stage in enumerate(REMOTE_ANALYSIS_STAGES))
    rows=c.execute(f"SELECT logical_job_id FROM jobs WHERE current_state IN ('READY','RETRY_READY') AND job_kind='analysis' AND stage IN ({stage_values}) ORDER BY CASE stage {stage_order} ELSE 99 END,priority,logical_job_id").fetchall()
    if not rows:return False
    for row in rows:
        job=by_id[row['logical_job_id']];dep_closure=completed_dependencies(c,job['id'],by_id)
        if dep_closure is None:continue
        try:transfer_bytes=dependency_transfer_bytes(dep_closure,by_id)
        except (FileNotFoundError,OSError) as exc:
            log('REMOTE_ANALYSIS_DEPENDENCY_NOT_STAGED',host=alias,job_id=job['id'],error=repr(exc));continue
        expected_ram=analysis_ram_requirement(job)
        if not host_ram_has_capacity(snapshot['ram'],expected_ram):
            log('REMOTE_ANALYSIS_ADMISSION_WAIT',host=alias,reason='host_ram',job_id=job['id'],ram_available_mib=snapshot['ram'],expected_ram_mib=expected_ram,safety_mib=MIN_RAM_MIB);return False
        expected_disk=transfer_bytes+MIN_DISK_BYTES
        if snapshot['disk']-disk_reserved<expected_disk+MIN_DISK_BYTES:
            log('REMOTE_ANALYSIS_ADMISSION_WAIT',host=alias,reason='host_disk',job_id=job['id'],disk_available_bytes=snapshot['disk'],reserved_disk_bytes=disk_reserved,expected_transfer_bytes=transfer_bytes,safety_bytes=MIN_DISK_BYTES);return False
        try:runtime=runtime_record(alias,client,cfg)
        except Exception as exc:
            log('REMOTE_ANALYSIS_ENVIRONMENT_FAILURE',host=alias,error=repr(exc));return False
        picked=claim_remote_analysis(c,job,alias)
        if not picked:continue
        aid=picked['attempt_id'];attempt_dir=ATTEMPTS/aid
        session='fedqclanalysis-'+aid[:8]
        remote_attempt=f'/home/{cfg["user"]}/Projects/{CAMPAIGN_NAME}/attempts/{aid}'
        remote_log=remote_attempt+'/session.log';remote_exit=remote_attempt+'/exit_code';remote_pid=remote_attempt+'/worker.pid'
        remote_status=remote_attempt+'/job_ledger_attempt.status.json';remote_output=remote_attempt+'/output'
        cmd=[cfg['python'],cfg['repo']+'/scripts/run_campaign.py','--ledger',remote_attempt+'/job_ledger_attempt.jsonl','--job-id',job['id'],'--resume','--device','cpu','--workers','1']
        attempt_dir.mkdir(parents=True,exist_ok=False)
        stub={'attempt_id':aid,'logical_job_id':job['id'],'semantic_id':job['semantic_id'],'host':alias,
              'remote_user':cfg['user'],'repo':cfg['repo'],'remote_attempt':remote_attempt,'session':session,
              'remote_pid_file':remote_pid,'remote_exit_file':remote_exit,'remote_status_file':remote_status,
              'remote_log':remote_log,'remote_output':remote_output,'local_output':str(output_root(job)),
              'source_commit':COMMIT,'gpu_uuid':None,'gpu_index':'cpu','expected_vram_mib':0,
              'expected_ram_mib':expected_ram,'expected_disk_bytes':expected_disk,
              'dependency_transfer_bytes':transfer_bytes,'safety_margin_mib':0,'actual_command':cmd,
              'working_directory':cfg['repo'],'created_at':time.time()}
        (attempt_dir/'attempt.json').write_text(json.dumps(stub,indent=2,sort_keys=True)+'\n')
        sftp=client.open_sftp()
        try:
            meta,remote_launch=make_remote_analysis_files(c,job,aid,alias,cfg,client,sftp,by_id,dep_closure,transfer_bytes,expected_ram)
            meta['environment_fingerprint']=runtime
            meta['expected_disk_bytes']=expected_disk
            (attempt_dir/'attempt.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
            coord.transition(c,aid,'STARTING',persistent_session=meta['session'],environment_fingerprint=runtime)
            remote_exec(client,'screen -dmS '+shlex.quote(meta['session'])+' bash '+shlex.quote(remote_launch),timeout=30)
            pid_text=''
            for _ in range(30):
                try:
                    pid_text=remote_exec(client,'test -s '+shlex.quote(meta['remote_pid_file'])+' && cat '+shlex.quote(meta['remote_pid_file']),timeout=10)
                    if pid_text:break
                except Exception:time.sleep(1)
            if not pid_text:raise RuntimeError('remote analysis runner did not publish its PID; reservation retained for reconciliation')
            pid=int(pid_text.strip());meta['remote_pid']=pid;meta['started_at']=time.time()
            (attempt_dir/'attempt.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
            coord.transition(c,aid,'RUNNING',process_id=pid,persistent_session=meta['session'],environment_fingerprint=runtime)
            log('REMOTE_ANALYSIS_JOB_STARTED',host=alias,job_id=job['id'],semantic_id=job['semantic_id'],attempt_id=aid,pid=pid,session=meta['session'],expected_ram_mib=expected_ram,dependency_transfer_bytes=transfer_bytes)
            return True
        except Exception as exc:
            log('REMOTE_ANALYSIS_PREPARATION_FAILURE',host=alias,job_id=job['id'],attempt_id=aid,error=repr(exc),traceback=traceback.format_exc())
            try:
                session=remote_exec(client,'screen -ls 2>/dev/null | grep -F '+shlex.quote(meta['session']),timeout=10) if 'meta' in locals() else ''
                if session:return True
            except Exception:pass
            current=c.execute('SELECT state FROM attempts WHERE attempt_id=?',(aid,)).fetchone()
            if current and current[0] in ('CLAIMED','STARTING'):
                coord.transition(c,aid,'NEEDS_AUDIT',failure_class='REMOTE_ANALYSIS_PREPARATION_FAILURE',exit_code=255,validation_result=repr(exc))
            return False
        finally:sftp.close()


def runner_module():
    import importlib.util
    spec=importlib.util.spec_from_file_location('fleet_run_campaign',REPO/'scripts/run_campaign.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def validate_remote_attempt(host,alias,meta,job):
    """Validate completed output in the same locked Python runtime that ran it."""
    cfg=REMOTE[alias]
    code=(
        'import json,sys;'
        'repo='+repr(cfg['repo'])+';'
        'attempt='+repr(meta['remote_attempt'])+';'
        'jobid='+repr(job['id'])+';'
        'sys.path[:0]=[repo+"/scripts",repo+"/system"];'
        'from run_campaign import valid;'
        'jobs=[json.loads(x) for x in open(attempt+"/job_ledger_attempt.jsonl") if x.strip()];'
        'job=next(x for x in jobs if x["id"]==jobid);'
        'print("FEDQCL_VALIDATION:"+json.dumps({"python":sys.version.split()[0],'
        '"semantic_id":job["semantic_id"],"source_commit":job["source_commit"],'
        '"valid":bool(valid(job))}))'
    )
    command='PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c '+shlex.quote(cfg['python'])+' -c '+shlex.quote(code)
    raw=remote_exec(host,command,timeout=180)
    line=next((x for x in reversed(raw.splitlines()) if x.startswith('FEDQCL_VALIDATION:')),None)
    if line is None:raise RuntimeError('remote validator returned no structured receipt')
    result=json.loads(line.split(':',1)[1])
    if result.get('semantic_id')!=job['semantic_id'] or result.get('source_commit')!=COMMIT:
        raise RuntimeError('remote validator identity or source revision mismatch')
    return result


def verify_transferred_artifacts(local_root,remote_root,remote_hashes):
    """Require every downloaded artifact byte to match the runner receipt."""
    expected={}
    for remote_path,digest in remote_hashes.items():
        relative=posixpath.relpath(remote_path,remote_root)
        if relative in ('.','..') or relative.startswith('../') or posixpath.isabs(relative):
            raise RuntimeError('remote artifact path escapes output directory')
        local=Path(local_root)/Path(relative)
        if not local.is_file() or sha256(local)!=digest:
            raise RuntimeError('downloaded artifact checksum mismatch: '+relative)
        expected[Path(relative).as_posix()]=digest
    if not expected:raise RuntimeError('remote runner returned an empty artifact checksum receipt')
    return expected


def validate_transferred(module,job,local_attempt,remote_repo):
    """Validate a remote result with host paths translated only in a temp view.

    The transferred config records paths from the execution host, while the
    canonical job and artifacts live on Kakarot. Keep the original artifact
    byte-for-byte and normalize those deployment paths only for validation.
    """
    out=output_root(job)
    view=Path(tempfile.mkdtemp(prefix='validation-view-',dir=local_attempt))
    try:
        config_path=out/'config.json'
        config=map_value(json.loads(config_path.read_text()),remote_repo,str(REPO))
        validation_job=json.loads(json.dumps(job))
        validation_artifacts=[]
        for artifact in job['artifacts']:
            source=Path(artifact)
            try:rel=source.relative_to(out)
            except ValueError:
                validation_artifacts.append(artifact)
                continue
            target=view/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            if rel.as_posix()=='config.json':
                target.write_text(json.dumps(config,indent=2,sort_keys=True,allow_nan=False)+'\n')
            else:
                target.symlink_to(source)
            validation_artifacts.append(str(target))
        validation_job['artifacts']=validation_artifacts
        return bool(module.valid(validation_job))
    finally:
        shutil.rmtree(view,ignore_errors=True)


def collect_verified(c,by_id):
    copied_jobs=0;copied_files=0;already_collected=0
    rows=c.execute("SELECT logical_job_id,assigned_host,validation_result,checksums_json FROM jobs WHERE current_state='VERIFIED_COMPLETE' ORDER BY semantic_id").fetchall()
    for row in rows:
        job=by_id[row['logical_job_id']];root=output_root(job);dest=COLLECTION/job['semantic_id'];manifest={}
        receipt_path=dest/'collection_receipt.json'
        if receipt_path.is_file():
            existing=json.loads(receipt_path.read_text())
            if existing.get('logical_job_id')!=job['id'] or existing.get('source_commit')!=COMMIT:raise RuntimeError(f'collection receipt identity mismatch: {receipt_path}')
            already_collected+=1;continue
        if job['kind']=='train':
            sources=[p for p in root.rglob('*') if p.is_file()]
        else:
            sources=[Path(p) for p in job.get('artifacts',[])]
        for source in sources:
            if not source.is_file():raise RuntimeError(f'verified job artifact missing during Trash collection: {source}')
            try:relative=source.relative_to(root)
            except ValueError:relative=Path(source.name)
            target=dest/relative;target.parent.mkdir(parents=True,exist_ok=True);digest=sha256(source)
            if target.exists():
                if sha256(target)!=digest:raise RuntimeError(f'collected result differs; preserving existing file: {target}')
                # The campaign root and Trash collection are on the same filesystem.
                # Reuse the verified source inode so collection does not duplicate
                # hundreds of GB and exhaust the coordinator's disk.
                if not os.path.samefile(source,target):
                    os.unlink(target)
                    try:os.link(source,target)
                    except OSError:
                        shutil.copy2(source,target)
                        if sha256(target)!=digest:raise RuntimeError(f'local Trash collection checksum mismatch after copy: {source}')
            else:
                try:os.link(source,target)
                except OSError:
                    temp=target.with_name(target.name+'.partial.'+uuid.uuid4().hex)
                    shutil.copy2(source,temp)
                    if sha256(temp)!=digest:raise RuntimeError(f'local Trash collection checksum mismatch: {source}')
                    os.replace(temp,target)
                copied_files+=1
            manifest[str(relative)]=digest
        receipt={'logical_job_id':job['id'],'semantic_id':job['semantic_id'],'source_commit':COMMIT,'validated_by':row['validation_result'],'assigned_host':row['assigned_host'],'artifact_checksums':manifest,'collected_at':time.time()}
        encoded=json.dumps(receipt,indent=2,sort_keys=True)+'\n'
        if receipt_path.exists():
            if json.loads(receipt_path.read_text()).get('artifact_checksums')!=manifest:raise RuntimeError(f'collection receipt differs; preserving: {receipt_path}')
        else:
            dest.mkdir(parents=True,exist_ok=True);tmp=receipt_path.with_suffix('.tmp');tmp.write_text(encoded);os.replace(tmp,receipt_path)
        copied_jobs+=1
    return {'verified_jobs':len(rows),'collected_jobs':copied_jobs,'already_collected':already_collected,'new_files':copied_files,'destination':str(COLLECTION)}


def read_remote_file(sftp,path):
    with sftp.open(path,'rb') as stream:return stream.read().decode(errors='replace')


def release_terminal_vram(c,attempt_id,reason):
    """Release a reservation once the remote process is terminal, before file collection."""
    c.execute('BEGIN IMMEDIATE')
    try:
        row=c.execute('SELECT logical_job_id,reserved_vram_mib FROM attempts WHERE attempt_id=?',(attempt_id,)).fetchone()
        if not row:raise ValueError('unknown attempt while releasing terminal VRAM')
        reserved=int(row['reserved_vram_mib'] or 0)
        if reserved:
            c.execute('UPDATE attempts SET reserved_vram_mib=0 WHERE attempt_id=?',(attempt_id,))
            c.execute('UPDATE jobs SET reserved_vram_mib=0 WHERE active_attempt_id=?',(attempt_id,))
            coord.event(c,row['logical_job_id'],attempt_id,'GPU_RESERVATION_RELEASED',
                        {'reserved_vram_mib':reserved,'reason':reason})
        c.execute('COMMIT')
        return reserved
    except Exception:
        if c.in_transaction:c.execute('ROLLBACK')
        raise


def current_remote_attempts(c,alias=None):
    hosts=tuple(REMOTE[x]['db_host'] for x in REMOTE)
    marks=','.join('?' for _ in hosts)
    sql=f"SELECT a.*,j.semantic_id,j.job_kind,j.config_hash FROM attempts a JOIN jobs j USING(logical_job_id) WHERE a.state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED') AND a.host IN ({marks})"
    # Keep display names in the durable ledger while SSH continues to use aliases.
    args=hosts
    if alias:sql+=' AND a.host=?';args=(*hosts,REMOTE[alias]['db_host'])
    return c.execute(sql+' ORDER BY a.submitted_at',args).fetchall()


def group_attempts_by_host(attempts,host_by_attempt):
    groups={alias:[] for alias in REMOTE}
    for attempt in attempts:
        alias=host_by_attempt[attempt['attempt_id']]
        if alias not in groups:raise ValueError(f'unknown execution host alias: {alias}')
        groups[alias].append(attempt)
    return groups


def dispatch_available_on_host(c,alias,client,by_id,completion_refill=False):
    """Recheck and refill one host as soon as a terminal attempt releases capacity."""
    if alias in DISABLED_DISPATCH_HOSTS:
        log('REMOTE_DISPATCH_DISABLED',host=alias,reason='user_directive')
        return False
    cfg=REMOTE[alias];progress=False;refill_attempt_ids=set()
    snap=read_snapshot(client,cfg['repo'])
    for gpu in snap['gpus']:
        coord.register_device(c,cfg['db_host'],gpu['index'],gpu['uuid'],gpu['model'],gpu['total'],
                              'Kakarot -> B550 -> '+alias)
    resource_sample(c,alias,snap,by_id)
    if alias in REMOTE_ANALYSIS_HOSTS and dispatch_remote_analysis(c,alias,cfg,client,snap,by_id):
        progress=True
    launched_round=True
    while launched_round and not STOP:
        launched_round=False
        for old_gpu in list(snap['gpus']):
            fresh=read_snapshot(client,cfg['repo']);snap=fresh
            gpu=next((g for g in fresh['gpus'] if g['uuid']==old_gpu['uuid']),None)
            if not gpu:continue
            resource_sample(c,alias,fresh,by_id)
            before_attempt_ids={a['attempt_id'] for a in current_remote_attempts(c,alias)}
            decision=dispatch_device(c,alias,cfg,client,fresh,gpu,by_id,
                                     completion_refill=completion_refill,
                                     refill_attempt_ids=refill_attempt_ids)
            if decision is None:
                # Keep H100 dispatch sequential until raw VRAM reflects the
                # preceding launch; this avoids overrunning the fleet-wide floor.
                return progress
            if decision:
                progress=True;launched_round=True
                if completion_refill:
                    for attempt in current_remote_attempts(c,alias):
                        if attempt['attempt_id'] in before_attempt_ids:continue
                        refill_attempt_ids.add(attempt['attempt_id'])
                        job=c.execute('SELECT semantic_id FROM jobs WHERE logical_job_id=?',
                                      (attempt['logical_job_id'],)).fetchone()
                        payload={'host':alias,'gpu_index':attempt['gpu_index'],
                                 'gpu_uuid':attempt['gpu_uuid'],'expected_vram_mib':attempt['expected_vram_mib'],
                                 'process_id':attempt['process_id'],'admission':'fresh physical free VRAM minus all active growth reservations, plus configured host floor'}
                        coord.event(c,attempt['logical_job_id'],attempt['attempt_id'],
                                    'COMPLETION_REFILL_STARTED',payload)
                        c.commit()
                        log('COMPLETION_REFILL_STARTED',attempt_id=attempt['attempt_id'],
                            semantic_id=job['semantic_id'] if job else None,**payload)
    return progress


def resource_sample(c,alias,snapshot,by_id=None):
    profiles=json.loads(profile_file().read_text()) if profile_file().is_file() else {}
    active=current_remote_attempts(c,alias);apps=snapshot['apps'];parents=snapshot['parents']
    for gpu in snapshot['gpus']:
        related=[];campaign_mib=0
        for attempt in active:
            if attempt['gpu_uuid']!=gpu['uuid']:continue
            pids=descendants(attempt['process_id'],parents)
            current=sum(a['mib'] for a in apps if a['uuid']==gpu['uuid'] and a['pid'] in pids)
            peak=max(int(attempt['observed_peak_vram_mib'] or 0),current)
            job=(by_id or {}).get(attempt['logical_job_id'])
            expected=int(attempt['expected_vram_mib'] or 4400)
            profile_key=(gpu['uuid']+':'+memory_class(job)) if job else None
            profile=profiles.get(profile_key) if profile_key else None
            if alias in EMPIRICAL_PROFILE_HOSTS and empirical_profile_ready(alias,profile):
                expected=max(int(profile['peak_mib']),peak)+empirical_profile_growth_mib(alias)
            # Physical free VRAM already reflects every allocation that has
            # appeared on the device. Do not hold a speculative growth reserve
            # for an active worker; retain the expected allocation only while
            # a newly launched worker has not appeared in device telemetry.
            remaining=expected if peak<=0 else 0
            c.execute('BEGIN IMMEDIATE')
            c.execute('UPDATE attempts SET observed_peak_vram_mib=?,reserved_vram_mib=?,heartbeat_at=?,progress_at=? WHERE attempt_id=?',(peak,remaining,time.time(),time.time(),attempt['attempt_id']))
            c.execute('UPDATE jobs SET observed_peak_vram_mib=?,reserved_vram_mib=?,heartbeat_at=?,progress_at=? WHERE active_attempt_id=?',(peak,remaining,time.time(),time.time(),attempt['attempt_id']))
            coord.event(c,attempt['logical_job_id'],attempt['attempt_id'],'VRAM_SAMPLE',{'observed_peak_mib':peak,'current_mib':current,'reservation_remaining_mib':remaining,'free_mib':gpu['free'],'admission_expected_mib':expected,'empirical_profile_runs':int(profile.get('runs',0)) if profile else 0})
            c.execute('COMMIT')
            related.append({'attempt_id':attempt['attempt_id'],'pid':attempt['process_id'],'current_mib':current,'peak_mib':peak,'reservation_remaining_mib':remaining})
            campaign_mib+=current
        app_total=sum(a['mib'] for a in apps if a['uuid']==gpu['uuid'])
        unrelated=max(0,app_total-campaign_mib)
        reserved=sum(int(a['reserved_vram_mib'] or 0) for a in active if a['gpu_uuid']==gpu['uuid'])
        coord.record_sample(c,REMOTE[alias]['db_host'],gpu['uuid'],gpu['total'],gpu['used'],gpu['free'],{'compute_processes':sum(1 for a in apps if a['uuid']==gpu['uuid']),'campaign':related,'unrelated_compute_memory_mib':unrelated},unrelated,campaign_mib,reserved,snapshot['ram'],snapshot['disk'])
        log('REMOTE_RESOURCE_SAMPLE',host=alias,gpu_index=gpu['index'],gpu_uuid=gpu['uuid'],model=gpu['model'],total_vram_mib=gpu['total'],used_vram_mib=gpu['used'],free_vram_mib=gpu['free'],campaign_mib=campaign_mib,reservations_mib=reserved,unrelated_mib=unrelated,ram_available_mib=snapshot['ram'],disk_available_bytes=snapshot['disk'])


def profile_file():return CAMPAIGN/'reports/remote_vram_profiles.json'


def update_profile(meta,observed):
    if observed<=0:return
    path=profile_file();path.parent.mkdir(parents=True,exist_ok=True)
    data=json.loads(path.read_text()) if path.is_file() else {}
    rows=[json.loads(x) for x in (ATTEMPTS/meta['attempt_id']/'job_ledger_attempt.jsonl').read_text().splitlines() if x.strip()]
    job=next(x for x in rows if x['id']==meta['logical_job_id'])
    clients=int(job['config'].get('clients',5));klass=memory_class(job);key=meta['gpu_uuid']+':'+klass
    row=data.get(key,{'gpu_uuid':meta['gpu_uuid'],'clients':clients,'memory_class':klass,'runs':0,'peak_mib':0})
    row['runs']+=1;row['peak_mib']=max(row['peak_mib'],int(observed))
    row['expected_vram_mib']=max(row['peak_mib']*2+512,row['peak_mib']+2048)
    data[key]=row;tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');os.replace(tmp,path)


def classify_remote_failure(log_text,status_error=''):
    evidence=str(log_text)+' '+str(status_error)
    return 'CUDA_OOM' if re.search(r'out of memory|cuda oom',evidence,re.I) else 'REMOTE_RUNNER_FAILED'


def finalize_remote(c,attempt,by_id,connection=None):
    meta=json.loads((ATTEMPTS/attempt['attempt_id']/'attempt.json').read_text())
    alias=meta['host'];owns_connection=connection is None
    if owns_connection:
        gw,host=connect(alias);sftp=host.open_sftp()
    else:
        gw,host,sftp=connection
    aid=attempt['attempt_id'];job=by_id[attempt['logical_job_id']]
    try:
        try:code=int(read_remote_file(sftp,meta['remote_exit_file']).strip())
        except OSError:
            pid=attempt['process_id']
            if not pid:
                try:pid=int(read_remote_file(sftp,meta['remote_pid_file']).strip())
                except (OSError,ValueError):pid=None
            if pid:
                args=remote_exec(host,'ps -p '+str(int(pid))+' -o args= || true',timeout=10)
                expected=(meta['repo']+'/scripts/run_campaign.py' in args and
                          '--job-id '+job['id'] in args and
                          meta['remote_attempt']+'/job_ledger_attempt.jsonl' in args)
                if expected:
                    if attempt['state']!='RUNNING' or attempt['process_id']!=pid:
                        coord.transition(c,aid,'RUNNING',process_id=pid,persistent_session=meta['session'],environment_fingerprint=meta.get('environment_fingerprint') or attempt['environment_fingerprint'])
                        log('REMOTE_STARTING_SESSION_ADOPTED',attempt_id=aid,job_id=job['id'],host=alias,pid=pid,session=meta['session'])
                        return True
                    return False
            sessions=remote_exec(host,'screen -ls 2>/dev/null || true',timeout=10)
            if meta['session'] in sessions:return False
            coord.transition(c,aid,'NEEDS_AUDIT',failure_class='REMOTE_SESSION_LOST',exit_code=255,validation_result='no matching campaign process, persistent screen, or exit receipt was found')
            c.execute('UPDATE attempts SET reserved_vram_mib=0 WHERE attempt_id=?',(aid,));c.execute('UPDATE jobs SET reserved_vram_mib=0 WHERE active_attempt_id=?',(aid,))
            log('REMOTE_SESSION_LOST',attempt_id=aid,job_id=job['id'],host=alias,pid=pid)
            return True
        local_attempt=ATTEMPTS/aid
        try:
            with sftp.open(meta['remote_log'],'rb') as src,(local_attempt/'remote-session.log').open('wb') as dst:shutil.copyfileobj(src,dst)
        except OSError:pass
        if code!=0:
            logtxt=(local_attempt/'remote-session.log').read_text(errors='replace') if (local_attempt/'remote-session.log').exists() else ''
            status_error=''
            try:status_error=json.loads(read_remote_file(sftp,posixpath.join(meta['remote_output'],'status.json'))).get('error','')
            except (OSError,ValueError,TypeError):pass
            failure=classify_remote_failure(logtxt,status_error)
            state='RETRY_READY' if failure=='CUDA_OOM' else 'NEEDS_AUDIT'
            detail='CUDA OOM confirmed in runner status; original artifacts preserved and retry queued for fresh raw-VRAM admission' if failure=='CUDA_OOM' else 'remote attempt exited nonzero; logs preserved'
            coord.transition(c,aid,state,exit_code=code,failure_class=failure,validation_result=detail)
            release_terminal_vram(c,aid,'remote process exited nonzero')
            log('REMOTE_JOB_FAILED',attempt_id=aid,job_id=job['id'],host=alias,exit_code=code,failure_class=failure);coord.update_readiness(c);return True
        remote_state=json.loads(read_remote_file(sftp,meta['remote_status_file']));runner_entry=remote_state.get(job['id'])
        if not runner_entry or runner_entry.get('status')!='completed' or runner_entry.get('exit_code')!=0:
            coord.transition(c,aid,'NEEDS_AUDIT',exit_code=code,failure_class='REMOTE_STATUS_INVALID',validation_result='runner did not record a completed job')
            release_terminal_vram(c,aid,'remote runner status was terminal but invalid')
            if not STOP:dispatch_available_on_host(c,alias,host,by_id,completion_refill=True)
            return True
        runtime_validation=validate_remote_attempt(host,alias,meta,job)
        if not runtime_validation.get('valid'):
            coord.transition(c,aid,'NEEDS_AUDIT',exit_code=code,failure_class='REMOTE_TERMINAL_VALIDATOR_REJECTED',validation_result='run_campaign.valid rejected output in the execution host runtime')
            release_terminal_vram(c,aid,'remote terminal validator rejected output')
            log('REMOTE_VALIDATION_FAILED',job_id=job['id'],attempt_id=aid,host=alias,validator_python=runtime_validation.get('python'))
            if not STOP:dispatch_available_on_host(c,alias,host,by_id,completion_refill=True)
            return True
        release_terminal_vram(c,aid,'remote process exited zero and strict execution-host validation passed')
        if not STOP:dispatch_available_on_host(c,alias,host,by_id,completion_refill=True)
        staging=local_attempt/'remote-output';download_tree(host,sftp,meta['remote_output'],staging)
        local_out=Path(meta['local_output'])
        if local_out.exists():
            old=local_attempt/'preserved-local-output'
            if old.exists():
                stamp=time.strftime('%Y%m%dT%H%M%S')+'-'+str(time.time_ns())
                old=local_attempt/('preserved-local-output-'+stamp)
                while old.exists():old=local_attempt/('preserved-local-output-'+str(time.time_ns()))
            shutil.move(str(local_out),str(old));log('LOCAL_PARTIAL_OUTPUT_PRESERVED',job_id=job['id'],attempt_id=aid,path=str(old))
        local_out.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(staging),str(local_out))
        try:
            transferred_hashes=verify_transferred_artifacts(local_out,meta['remote_output'],runner_entry.get('artifact_sha256',{}))
        except Exception as exc:
            shutil.move(str(local_out),str(staging))
            coord.transition(c,aid,'NEEDS_AUDIT',exit_code=code,failure_class='ARTIFACT_TRANSFER_CHECKSUM_MISMATCH',validation_result=str(exc))
            c.execute('UPDATE attempts SET reserved_vram_mib=0 WHERE attempt_id=?',(aid,));c.execute('UPDATE jobs SET reserved_vram_mib=0 WHERE active_attempt_id=?',(aid,));log('REMOTE_TRANSFER_VALIDATION_FAILED',job_id=job['id'],attempt_id=aid,host=alias,error=repr(exc));return True
        module=runner_module()
        canonical=local_status_entries();deps={d:get_entry(d,canonical) for d in job['dependencies']}
        if any(v is None for v in deps.values()):raise RuntimeError('dependency receipt disappeared during validation')
        artifact_hashes=module.artifact_digests(job)
        local_hashes={Path(k).relative_to(local_out).as_posix():v for k,v in artifact_hashes.items()}
        if local_hashes!=transferred_hashes:raise RuntimeError('canonical artifact checksum inventory differs from remote runner receipt')
        entry={'status':'completed','exit_code':0,'artifact_sha256':artifact_hashes,'dependency_artifacts':{d:deps[d].get('artifact_sha256',{}) for d in job['dependencies']}}
        validation=(f"run_campaign.valid passed on execution host {alias} with Python {runtime_validation['python']} at frozen source commit {runtime_validation['source_commit']}; all {len(transferred_hashes)} transferred artifact SHA256 values matched the runner receipt")
        receipt={'logical_job_id':job['id'],'semantic_id':job['semantic_id'],'attempt_id':aid,'host':alias,'gpu_uuid':meta['gpu_uuid'],'source_commit':COMMIT,'validation':validation,'runtime_validation':runtime_validation,'runner_entry':entry,'artifact_checksums':artifact_hashes,'completed_at':time.time()}
        RECEIPTS.mkdir(parents=True,exist_ok=True);rp=RECEIPTS/(job['id']+'.json');tmp=rp.with_suffix('.tmp');tmp.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');os.replace(tmp,rp)
        update_profile(meta,int(attempt['observed_peak_vram_mib'] or 0))
        coord.transition(c,aid,'VERIFIED_COMPLETE',exit_code=0,validation_result=receipt['validation'],checksums_json=json.dumps(artifact_hashes,sort_keys=True))
        c.execute('UPDATE attempts SET reserved_vram_mib=0 WHERE attempt_id=?',(aid,));c.execute('UPDATE jobs SET reserved_vram_mib=0 WHERE active_attempt_id=?',(aid,));coord.update_readiness(c)
        log('REMOTE_JOB_VERIFIED',job_id=job['id'],semantic_id=job['semantic_id'],attempt_id=aid,host=alias,artifact_count=len(artifact_hashes));return True
    except Exception as exc:
        log('REMOTE_FINALIZE_ERROR',attempt_id=aid,host=alias,error=repr(exc),traceback=traceback.format_exc());return False
    finally:
        if owns_connection:
            sftp.close();host.close();gw.close()


def candidate_jobs(c,by_id,eligible_ids=None):
    coord.update_readiness(c)
    if eligible_ids is not None:
        if not eligible_ids:return []
        marks=','.join('?' for _ in eligible_ids)
        rows=c.execute(f"SELECT logical_job_id FROM jobs WHERE current_state IN ('READY','RETRY_READY') AND job_kind='train' AND logical_job_id IN ({marks}) ORDER BY CASE current_state WHEN 'RETRY_READY' THEN 0 ELSE 1 END,priority,stage,logical_job_id",tuple(eligible_ids)).fetchall()
    else:
        rows=c.execute("SELECT logical_job_id FROM jobs WHERE current_state IN ('READY','RETRY_READY') AND job_kind='train' ORDER BY CASE current_state WHEN 'RETRY_READY' THEN 0 ELSE 1 END,priority,stage,logical_job_id").fetchall()
    return [by_id[r[0]] for r in rows if completed_dependencies(c,r[0],by_id) is not None]


def device_expected(job,gpu_uuid,profiles,alias=None):
    row=profiles.get(gpu_uuid+':'+memory_class(job))
    if row:
        if alias in EMPIRICAL_PROFILE_HOSTS and empirical_profile_ready(alias,row):
            return int(row['peak_mib'])+empirical_profile_growth_mib(alias)
        return int(row['expected_vram_mib'])
    return expected_vram(job)


def device_has_capacity(free_mib,reserved_mib,expected_mib,safety_mib=SAFETY_MIB):
    """Admit only if candidate plus already-reserved growth fits physical free VRAM."""
    return int(free_mib)-int(reserved_mib)>=int(expected_mib)+int(safety_mib)


def minimum_post_launch_free_mib(alias):
    """Return the configured raw-free floor for a host's GPU admission."""
    if alias=='mtech':return MTECH_MIN_FREE_MIB
    if alias=='v100':return V100_MIN_FREE_MIB
    if alias=='iiitd':return L40_MIN_FREE_MIB
    return 0


def preserves_vram_floor(free_mib,expected_mib,minimum_free_mib,reserved_mib=0):
    return int(free_mib)-int(reserved_mib)-int(expected_mib)>=int(minimum_free_mib)


def h100_combined_free_after_candidate(gpus,expected_mib,reserved_mib=0):
    """Keep the 50 GB combined floor after existing growth reservations and the candidate."""
    return sum(int(gpu['free']) for gpu in gpus)-int(reserved_mib)-int(expected_mib)>=H100_MIN_COMBINED_FREE_MIB


def runtime_record(alias,client,cfg):
    report=CAMPAIGN/'inventory'/f'remote_runtime_{alias}.json'
    head=remote_exec(client,'git -C '+shlex.quote(cfg['repo'])+' rev-parse HEAD',timeout=30)
    dirty=remote_exec(client,'git -C '+shlex.quote(cfg['repo'])+' status --porcelain=v1 --untracked-files=all',timeout=30)
    if head!=COMMIT or dirty:raise RuntimeError(f'{alias} source worktree is not frozen and clean: head={head}; tracked_changes={bool(dirty)}')
    if report.is_file():
        saved=json.loads(report.read_text())
        if saved.get('source_commit')==COMMIT and saved.get('repo')==cfg['repo'] and saved.get('runtime',{}).get('cuda_available'):
            return saved['fingerprint']
    script=(cfg['python']+' -c '+shlex.quote('import json,platform,torch,torchvision,numpy,scipy; print(json.dumps({"python":platform.python_version(),"torch":torch.__version__,"torchvision":torchvision.__version__,"numpy":numpy.__version__,"scipy":scipy.__version__,"cuda":torch.version.cuda,"cuda_available":torch.cuda.is_available()}))'))
    value=json.loads(remote_exec(client,script,timeout=120))
    if not value.get('cuda_available'):raise RuntimeError(f'{alias} campaign Python cannot access CUDA')
    encoded=json.dumps(value,sort_keys=True,separators=(',',':'))
    fingerprint=hashlib.sha256(encoded.encode()).hexdigest()
    report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text(json.dumps({'host':alias,'at':time.time(),'repo':cfg['repo'],'source_commit':head,'tracked_worktree_changes':dirty,'runtime':value,'fingerprint':fingerprint},indent=2,sort_keys=True)+'\n')
    return fingerprint


def dispatch_device(c,alias,cfg,client,snapshot,gpu,by_id,completion_refill=False,refill_attempt_ids=None):
    profiles=json.loads(profile_file().read_text()) if profile_file().is_file() else {}
    active=current_remote_attempts(c,alias)
    _,disk_reserved=host_resource_reservations(active,by_id)
    if snapshot['disk']-disk_reserved<MIN_DISK_BYTES:
        log('REMOTE_ADMISSION_WAIT',host=alias,reason='host_disk',disk_available_bytes=snapshot['disk'],reserved_output_bytes=disk_reserved);return False
    same_gpu=[a for a in active if a['gpu_uuid']==gpu['uuid']]
    refill_attempt_ids=refill_attempt_ids or set()
    sftp=client.open_sftp()
    try:
        rows=c.execute("SELECT logical_job_id FROM jobs WHERE current_state IN ('READY','RETRY_READY') AND job_kind='train' ORDER BY priority,stage,logical_job_id").fetchall()
        data_ready={};eligible=[]
        for row in rows:
            job=by_id[row[0]];data=remote_path(job['config']['data_root'],cfg)
            if data not in data_ready:
                try:
                    sftp.stat(data+'/manifest.json');sftp.stat(data+'/validation_receipt.json');data_ready[data]=True
                except OSError:data_ready[data]=False
            if data_ready[data]:eligible.append(job['id'])
        if rows and not eligible:
            log('REMOTE_DATA_NOT_READY',host=alias,distinct_data_roots=len(data_ready),available_data_roots=sum(data_ready.values()))
        for job in candidate_jobs(c,by_id,eligible):
            klass=memory_class(job)
            expected=device_expected(job,gpu['uuid'],profiles,alias)
            expected_ram=min_ram_for(job)
            if not host_ram_has_capacity(snapshot['ram'],expected_ram):
                log('REMOTE_ADMISSION_WAIT',host=alias,reason='host_ram',ram_available_mib=snapshot['ram'],
                    expected_ram_mib=expected_ram,minimum_free_ram_mib=MIN_RAM_MIB,job_id=job['id'])
                continue
            migration_rows=c.execute("SELECT 1 FROM attempts WHERE logical_job_id=? AND state='INTERRUPTED' LIMIT 1",(job['id'],)).fetchone()
            target=None;resume_entry=None
            if migration_rows:
                targets=migration_targets(c,job)
                target=matching_migration_target(targets,cfg,gpu)
                if targets and target is None:continue
            # Refill promptly after completions, while still accounting for
            # the projected growth of every active attempt on this device.
            # Ignore projected growth for active attempts. Their current VRAM
            # is already removed from the physical free-memory snapshot. Keep
            # reservations only for pending launches that have not allocated
            # CUDA memory yet, preventing simultaneous starts from overbooking.
            reserved=sum(int(a['reserved_vram_mib'] or 0) for a in same_gpu
                         if int(a['observed_peak_vram_mib'] or 0)<=0)
            if not device_has_capacity(gpu['free'],reserved,expected):
                if completion_refill:
                    log('COMPLETION_REFILL_ADMISSION_WAIT',host=alias,gpu_index=gpu['index'],
                        reason='physical_free_vram_or_active_growth_reservations',free_vram_mib=gpu['free'],
                        active_growth_reservations_mib=reserved,candidate_expected_mib=expected)
                continue
            minimum_free=minimum_post_launch_free_mib(alias)
            if minimum_free and not preserves_vram_floor(gpu['free'],expected,minimum_free,reserved):
                log('REMOTE_ADMISSION_WAIT',host=alias,gpu_index=gpu['index'],reason='raw_free_vram_floor',
                    free_vram_mib=gpu['free'],reserved_growth_mib=reserved,candidate_expected_mib=expected,minimum_free_mib=minimum_free)
                continue
            h100_reserved=(sum(int(a['reserved_vram_mib'] or 0) for a in active)
                           if alias=='h100' else 0)
            if alias=='h100' and not h100_combined_free_after_candidate(snapshot['gpus'],expected,h100_reserved):
                log('REMOTE_ADMISSION_WAIT',host=alias,gpu_index=gpu['index'],reason='h100_combined_raw_free_floor',
                    combined_free_mib=sum(int(item['free']) for item in snapshot['gpus']),reserved_growth_mib=h100_reserved,candidate_expected_mib=expected,
                    minimum_combined_free_mib=H100_MIN_COMBINED_FREE_MIB)
                return False
            dep_closure=completed_dependencies(c,job['id'],by_id)
            if dep_closure is None:continue
            if target is not None:
                canonical=local_status_entries();dependency_seed={}
                try:
                    for dep in dep_closure:
                        entry=ensure_entry(c,dep,by_id,canonical)
                        if not entry or entry.get('status')!='completed':raise RuntimeError(f'no validated runner receipt for dependency {dep}')
                        dependency_seed[dep]=status_value(entry,str(REPO),cfg['repo'])
                    resume_entry=migration_resume_status(job,cfg,gpu,target,sftp,client,dependency_seed)
                except Exception as exc:
                    log('MIGRATION_RESUME_ADMISSION_WAIT',host=alias,job_id=job['id'],gpu_uuid=gpu['uuid'],error=repr(exc))
                    continue
            try:runtime=runtime_record(alias,client,cfg)
            except Exception as exc:
                log('REMOTE_ENVIRONMENT_FAILURE',host=alias,error=repr(exc));return False
            picked=coord.claim(c,REMOTE[alias]['db_host'],gpu['index'],gpu['uuid'],expected,expected,
                               gpu['free'],[job['id']],SAFETY_MIB,subtract_reservations=False)
            if not picked:continue
            aid=picked['attempt_id'];spec=by_id[picked['logical_job_id']]
            try:
                meta,remote_launch=make_attempt_files(c,spec,aid,alias,cfg,client,sftp,gpu,by_id,dep_closure,expected,resume_entry)
                meta['environment_fingerprint']=runtime
                (ATTEMPTS/aid/'attempt.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
                coord.transition(c,aid,'STARTING',persistent_session=meta['session'],environment_fingerprint=runtime)
                remote_exec(client,'screen -dmS '+shlex.quote(meta['session'])+' bash '+shlex.quote(remote_launch),timeout=30)
                pid_text=''
                for _ in range(30):
                    try:
                        pid_text=remote_exec(client,'test -s '+shlex.quote(meta['remote_pid_file'])+' && cat '+shlex.quote(meta['remote_pid_file']),timeout=10)
                        if pid_text:break
                    except Exception:time.sleep(1)
                if not pid_text:raise RuntimeError('remote runner did not publish its PID; attempt remains reserved for reconciliation')
                pid=int(pid_text.strip());meta['remote_pid']=pid;meta['started_at']=time.time()
                (ATTEMPTS/aid/'attempt.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
                coord.transition(c,aid,'RUNNING',process_id=pid,persistent_session=meta['session'],environment_fingerprint=runtime)
                log('REMOTE_JOB_STARTED',host=alias,gpu_index=gpu['index'],gpu_uuid=gpu['uuid'],job_id=spec['id'],semantic_id=spec['semantic_id'],attempt_id=aid,pid=pid,session=meta['session'],expected_vram_mib=expected,free_vram_mib=gpu['free'],environment_fingerprint=runtime)
                # Do not issue a second launch against a stale pre-CUDA memory
                # sample. Wait until this attempt itself appears in raw device
                # memory telemetry; no campaign forecast is subtracted.
                for _ in range(30):
                    time.sleep(2)
                    observed=read_snapshot(client,cfg['repo'])
                    current=next((item for item in observed['gpus'] if item['uuid']==gpu['uuid']),None)
                    own_pids=descendants(pid,observed['parents'])
                    if current and any(app['uuid']==gpu['uuid'] and app['pid'] in own_pids and app['mib']>0 for app in observed['apps']):
                        break
                else:
                    log('REMOTE_ADMISSION_WAIT',host=alias,gpu_index=gpu['index'],reason='launch_vram_not_yet_observed',
                        job_id=spec['id'],attempt_id=aid,prelaunch_free_mib=gpu['free'])
                    return None
                return True
            except Exception as exc:
                log('REMOTE_PREPARATION_FAILURE',host=alias,gpu_uuid=gpu['uuid'],job_id=spec['id'],attempt_id=aid,error=repr(exc),traceback=traceback.format_exc())
                # Do not release a STARTING reservation if a detached session might still run.
                try:
                    session=remote_exec(client,'screen -ls 2>/dev/null | grep -F '+shlex.quote(meta['session']),timeout=10) if 'meta' in locals() else ''
                    if session:
                        log('REMOTE_STARTING_SESSION_ADOPT_PENDING',host=alias,attempt_id=aid,session=meta['session']);return True
                    row=c.execute('SELECT state FROM attempts WHERE attempt_id=?',(aid,)).fetchone()
                    if row and row[0] in ('CLAIMED','STARTING'):
                        coord.transition(c,aid,'NEEDS_AUDIT',failure_class='REMOTE_PREPARATION_FAILURE',exit_code=255,validation_result=repr(exc))
                        c.execute('UPDATE attempts SET reserved_vram_mib=0 WHERE attempt_id=?',(aid,));c.execute('UPDATE jobs SET reserved_vram_mib=0 WHERE active_attempt_id=?',(aid,))
                except Exception:log('REMOTE_PREPARATION_RECONCILE_ERROR',host=alias,attempt_id=aid,error=traceback.format_exc())
                return False
    finally:
        sftp.close()
    return False


def inspect_host(alias):
    cfg=REMOTE[alias];gw,host=connect(alias)
    try:return read_snapshot(host,cfg['repo'])
    finally:host.close();gw.close()


def current_cpu_attempt(c):
    return c.execute("SELECT a.*,j.semantic_id FROM attempts a JOIN jobs j USING(logical_job_id) WHERE a.host='Kakarot' AND a.gpu_index='cpu' AND a.state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED') ORDER BY a.submitted_at LIMIT 1").fetchone()


def claim_analysis(c,by_id):
    if not LOCAL_ANALYSIS_EXECUTION_ALLOWED:
        raise RuntimeError('Kakarot is coordinator/artifact collector only; local campaign analysis is forbidden')
    coord.update_readiness(c)
    candidates=c.execute("SELECT logical_job_id FROM jobs WHERE job_kind='analysis' AND stage IN ('calibration','postprocess') AND current_state IN ('READY','RETRY_READY') ORDER BY priority,stage,logical_job_id").fetchall()
    canonical=local_status_entries()
    for row in candidates:
        jid=row[0];job=by_id[jid]
        deps=completed_dependencies(c,jid,by_id)
        if deps is None:continue
        c.execute('BEGIN IMMEDIATE')
        try:
            latest=c.execute('SELECT current_state,attempt_number FROM jobs WHERE logical_job_id=?',(jid,)).fetchone()
            active=c.execute("SELECT 1 FROM attempts WHERE logical_job_id=? AND state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED')",(jid,)).fetchone()
            if not latest or latest['current_state'] not in ('READY','RETRY_READY') or active:
                c.execute('ROLLBACK');continue
            aid=str(__import__('uuid').uuid4());number=latest['attempt_number']+1;now=time.time()
            attempt_dir=ATTEMPTS/aid;attempt_dir.mkdir(parents=True,exist_ok=False)
            closure=dependency_closure(jid,by_id);rows={x:by_id[x] for x in closure}
            (attempt_dir/'job_ledger_attempt.jsonl').write_text(''.join(json.dumps(rows[x],sort_keys=True)+'\n' for x in by_id if x in closure))
            seed={}
            for dep in deps:
                entry=ensure_entry(c,dep,by_id,canonical)
                if not entry:raise RuntimeError(f'no verified runner receipt for analysis dependency {dep}')
                seed[dep]=entry
            status_path=attempt_dir/'job_ledger_attempt.status.json';status_path.write_text(json.dumps(seed,indent=2,sort_keys=True)+'\n')
            session='fedqclanalysis-'+aid[:8];log_path=attempt_dir/'session.log';exit_path=attempt_dir/'exit_code';launch=attempt_dir/'launch.sh'
            cmd=[sys.executable,str(REPO/'scripts/run_campaign.py'),'--ledger',str(attempt_dir/'job_ledger_attempt.jsonl'),'--job-id',jid,'--resume','--device','cpu','--workers','1']
            script='\n'.join(['#!/usr/bin/env bash','set -uo pipefail','cd '+shlex.quote(str(REPO)),'export PYTHONUNBUFFERED=1','export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c','cmd=('+ ' '.join(shlex.quote(x) for x in cmd) +')','"${cmd[@]}" >> '+shlex.quote(str(log_path))+' 2>&1 &','pid=$!; printf "%s\\n" "$pid" > '+shlex.quote(str(attempt_dir/'worker.pid')),'wait "$pid"; rc=$?','printf "%s\\n" "$rc" > '+shlex.quote(str(exit_path)+'.tmp'),'mv '+shlex.quote(str(exit_path)+'.tmp')+' '+shlex.quote(str(exit_path)),'exit "$rc"',''])
            launch.write_text(script);launch.chmod(0o700)
            meta={'attempt_id':aid,'logical_job_id':jid,'semantic_id':job['semantic_id'],'host':'Kakarot','gpu_index':'cpu','session':session,'launch_script':str(launch),'worker_pid_file':str(attempt_dir/'worker.pid'),'exit_code_file':str(exit_path),'status_file':str(status_path),'log_path':str(log_path),'working_directory':str(REPO),'actual_command':cmd,'source_commit':COMMIT,'created_at':now}
            (attempt_dir/'attempt.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
            output=str(Path(job['artifacts'][0]).parent) if job.get('artifacts') else None
            c.execute('''INSERT INTO attempts(attempt_id,logical_job_id,attempt_number,state,host,gpu_index,gpu_uuid,expected_vram_mib,reserved_vram_mib,exact_command_json,working_directory,output_directory,log_path,submitted_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(aid,jid,number,'CLAIMED','Kakarot','cpu',None,0,0,json.dumps(cmd),str(REPO),output,str(log_path),now))
            c.execute("UPDATE jobs SET current_state='CLAIMED',attempt_number=?,active_attempt_id=?,assigned_host='Kakarot',gpu_index='cpu',gpu_uuid=NULL,expected_vram_mib=0,reserved_vram_mib=0,submitted_at=? WHERE logical_job_id=?",(number,aid,now,jid))
            coord.event(c,jid,aid,'CLAIMED',{'host':'Kakarot','device':'cpu-control','stage':job['stage']});c.execute('COMMIT')
            try:
                coord.transition(c,aid,'STARTING',persistent_session=session,environment_fingerprint=LOCAL_ENV_FINGERPRINT)
                subprocess.run(['screen','-dmS',session,'/bin/bash',str(launch)],check=True)
                time.sleep(1);pid=int((attempt_dir/'worker.pid').read_text().strip())
                coord.transition(c,aid,'RUNNING',process_id=pid,persistent_session=session,environment_fingerprint=LOCAL_ENV_FINGERPRINT)
                log('ANALYSIS_JOB_STARTED',job_id=jid,semantic_id=job['semantic_id'],attempt_id=aid,pid=pid,session=session)
            except Exception as exc:
                log('ANALYSIS_LAUNCH_FAILED',attempt_id=aid,error=repr(exc),traceback=traceback.format_exc())
            return c.execute('SELECT * FROM attempts WHERE attempt_id=?',(aid,)).fetchone()
        except Exception:
            if c.in_transaction:c.execute('ROLLBACK')
            log('ANALYSIS_CLAIM_FAILED',job_id=jid,error=traceback.format_exc())
    return None


def finalize_analysis(c,attempt,by_id):
    aid=attempt['attempt_id'];adir=ATTEMPTS/aid;meta=json.loads((adir/'attempt.json').read_text())
    if not Path(meta['exit_code_file']).is_file():
        try:pid=int(Path(meta['worker_pid_file']).read_text().strip())
        except (OSError,ValueError):pid=None
        if pid and Path(f'/proc/{pid}/cmdline').is_file():
            cmdline=Path(f'/proc/{pid}/cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
            expected=(str(REPO/'scripts/run_campaign.py') in cmdline and
                      str(adir/'job_ledger_attempt.jsonl') in cmdline and
                      '--job-id '+meta['logical_job_id'] in cmdline)
            if expected:
                if attempt['state']!='RUNNING' or attempt['process_id']!=pid:
                    coord.transition(c,aid,'RUNNING',process_id=pid,persistent_session=meta['session'],environment_fingerprint=LOCAL_ENV_FINGERPRINT)
                    log('ANALYSIS_SESSION_ADOPTED',attempt_id=aid,job_id=meta['logical_job_id'],pid=pid,session=meta['session'])
                    return True
                return False
        sessions=subprocess.run(['screen','-ls'],text=True,capture_output=True).stdout
        if meta['session'] in sessions:return False
        coord.transition(c,aid,'NEEDS_AUDIT',failure_class='ANALYSIS_SESSION_LOST',exit_code=255,validation_result='no matching analysis process, persistent screen, or exit receipt was found')
        log('ANALYSIS_SESSION_LOST',attempt_id=aid,job_id=meta['logical_job_id'],pid=pid)
        return True
    try:code=int(Path(meta['exit_code_file']).read_text().strip())
    except ValueError:code=255
    job=by_id[attempt['logical_job_id']];state=json.loads(Path(meta['status_file']).read_text());entry=state.get(job['id']);module=runner_module()
    valid=bool(code==0 and entry and entry.get('status')=='completed' and entry.get('exit_code')==0 and module.valid(job))
    if not valid:
        coord.transition(c,aid,'NEEDS_AUDIT',exit_code=code,failure_class='ANALYSIS_VALIDATION_FAILED',validation_result='analysis runner or strict validator failed')
        log('ANALYSIS_JOB_FAILED',job_id=job['id'],attempt_id=aid,exit_code=code,log=str(meta['log_path']));return True
    RECEIPTS.mkdir(parents=True,exist_ok=True);rp=RECEIPTS/(job['id']+'.json');hashes=module.artifact_digests(job)
    receipt={'logical_job_id':job['id'],'semantic_id':job['semantic_id'],'attempt_id':aid,'host':'Kakarot','source_commit':COMMIT,'validation':'run_campaign.valid passed on Kakarot','runner_entry':entry,'artifact_checksums':hashes,'completed_at':time.time()}
    tmp=rp.with_suffix('.tmp');tmp.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');os.replace(tmp,rp)
    coord.transition(c,aid,'VERIFIED_COMPLETE',exit_code=0,validation_result=receipt['validation'],checksums_json=json.dumps(hashes,sort_keys=True));coord.update_readiness(c)
    log('ANALYSIS_JOB_VERIFIED',job_id=job['id'],semantic_id=job['semantic_id'],attempt_id=aid,artifact_count=len(hashes));return True


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--inventory-only',action='store_true',help='refresh read-only remote device and host resource samples, then exit')
    parser.add_argument('--collect-only',action='store_true',help='checksum-copy already verified outputs into the Trash campaign collection, then exit')
    args=parser.parse_args()
    lock_path=CAMPAIGN/'orchestration/fleet-supervisor.lock';lock_path.parent.mkdir(parents=True,exist_ok=True);lock=lock_path.open('w')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise SystemExit('another fleet supervisor owns the lock')
    c=coord.connect(DB);by_id={j['id']:j for j in (json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip())}
    if args.collect_only:
        result=collect_verified(c,by_id);print(json.dumps(result,indent=2,sort_keys=True));return
    if args.inventory_only:
        report={}
        for alias in REMOTE:
            try:
                snap=inspect_host(alias);report[alias]={'gpus':snap['gpus'],'ram_available_mib':snap['ram'],'disk_available_bytes':snap['disk'],'logical_cpus':snap['cpus']}
                for gpu in snap['gpus']:coord.register_device(c,REMOTE[alias]['db_host'],gpu['index'],gpu['uuid'],gpu['model'],gpu['total'],'Kakarot -> B550 -> '+alias)
                resource_sample(c,alias,snap,by_id)
            except Exception as exc:report[alias]={'error':repr(exc)}
        out=CAMPAIGN/'inventory'/'fleet_readonly_refresh.json';out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps({'observed_at':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'route_policy':'Kakarot -> B550 -> each server','gpu_utilization_queried':False,'hosts':report},indent=2,sort_keys=True)+'\n')
        print(json.dumps(report,indent=2,sort_keys=True));return
    while not STOP:
        progress=False
        cpu_active=current_cpu_attempt(c)
        if cpu_active:
            try:
                if finalize_analysis(c,cpu_active,by_id):progress=True
            except Exception as exc:log('ANALYSIS_RECONCILE_ERROR',attempt_id=cpu_active['attempt_id'],error=repr(exc),traceback=traceback.format_exc())
        if not current_cpu_attempt(c) and LOCAL_ANALYSIS_EXECUTION_ALLOWED:
            try:
                free_ram=int(subprocess.check_output(['free','-m'],text=True).splitlines()[1].split()[6])
                free_disk=shutil.disk_usage(REPO).free
                if free_ram>=4096 and free_disk>=MIN_DISK_BYTES:
                    started=claim_analysis(c,by_id)
                    if started:progress=True
                else:log('ANALYSIS_ADMISSION_WAIT',ram_available_mib=free_ram,disk_available_bytes=free_disk)
            except Exception as exc:log('ANALYSIS_DISPATCH_ERROR',error=repr(exc),traceback=traceback.format_exc())
        try:
            collected=collect_verified(c,by_id)
            if collected['new_files']:progress=True
            if collected['new_files']:log('TRASH_RESULTS_COLLECTED',**collected)
        except Exception as exc:log('TRASH_COLLECTION_ERROR',error=repr(exc),traceback=traceback.format_exc())
        # Dispatch from a fresh fleet snapshot before serial artifact reconciliation.
        # Terminal attempts may still hold ledger reservations while large outputs
        # are copied; real free VRAM plus those reservations remains the admission gate.
        snapshots={};errors={}
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures={pool.submit(inspect_host,a):a for a in REMOTE}
            for future,alias in [(f,a) for f,a in futures.items()]:
                try:snapshots[alias]=future.result(timeout=180)
                except Exception as exc:errors[alias]=repr(exc);log('REMOTE_HOST_UNAVAILABLE',host=alias,error=repr(exc))
        for alias,snap in snapshots.items():
            for gpu in snap['gpus']:
                coord.register_device(c,REMOTE[alias]['db_host'],gpu['index'],gpu['uuid'],gpu['model'],gpu['total'],'Kakarot -> B550 -> '+alias)
            resource_sample(c,alias,snap,by_id)
        for alias in snapshots:
            try:
                gw,client=connect(alias)
                try:
                    if dispatch_available_on_host(c,alias,client,by_id):progress=True
                finally:client.close();gw.close()
            except Exception as exc:log('REMOTE_DISPATCH_CYCLE_ERROR',host=alias,error=repr(exc),traceback=traceback.format_exc())
        active=current_remote_attempts(c);host_by_attempt={}
        for attempt in active:
            meta=json.loads((ATTEMPTS/attempt['attempt_id']/'attempt.json').read_text())
            host_by_attempt[attempt['attempt_id']]=meta['host']
        active_by_host=group_attempts_by_host(active,host_by_attempt)
        for alias,attempts in active_by_host.items():
            if not attempts:continue
            try:
                gw,client=connect(alias);sftp=client.open_sftp()
                try:
                    shared=(gw,client,sftp)
                    for attempt in attempts:
                        try:
                            changed=finalize_remote(c,attempt,by_id,shared)
                            if changed:
                                progress=True
                                state=c.execute('SELECT state FROM attempts WHERE attempt_id=?',(attempt['attempt_id'],)).fetchone()
                                if state and state[0] not in coord.ACTIVE and not STOP:
                                    if dispatch_available_on_host(c,alias,client,by_id,completion_refill=True):progress=True
                        except Exception as exc:log('REMOTE_RECONCILE_ERROR',attempt_id=attempt['attempt_id'],host=alias,error=repr(exc),traceback=traceback.format_exc())
                finally:sftp.close();client.close();gw.close()
            except Exception as exc:log('REMOTE_RECONCILE_CONNECT_ERROR',host=alias,active_attempts=len(attempts),error=repr(exc),traceback=traceback.format_exc())
        states=coord.summary(c);log('FLEET_CYCLE',states=states,remote_active=len(current_remote_attempts(c)),reachable_hosts=sorted(snapshots),unavailable_hosts=errors,progress=progress)
        if not STOP:STOP_EVENT.wait(POLL_SECONDS)
    log('FLEET_SUPERVISOR_STOPPED')


if __name__=='__main__':main()


