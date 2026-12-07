#!/usr/bin/env python3
"""Persistent Kakarot GPU worker for the utility campaign.

The worker uses per-attempt ledgers so it never races the serialized data runner.
It adopts a live attempt after supervisor restart, verifies terminal artifacts,
records resource samples, and dispatches the next eligible logical job atomically.
"""
import ctypes
import hashlib
import importlib.util
import json
import os
import select
import shlex
import shutil
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

CAMPAIGN = Path('/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c')
REPO = Path('/home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800')
LEDGER = CAMPAIGN / 'ledger/job_ledger_utility.jsonl'
STATUS = LEDGER.with_suffix('.status.json')
DB = CAMPAIGN / 'orchestration/campaign.sqlite3'
ATTEMPTS = CAMPAIGN / 'attempts'
LOG = CAMPAIGN / 'orchestration/logs/kakarot-supervisor.log'
GPU_UUID = 'GPU-afd673d9-2d18-0fe5-f8f6-e506b7bae080'
GPU_INDEX = '0'
EXPECTED_VRAM = 4400
SAFETY_MARGIN = 1200
ENV_FINGERPRINT = hashlib.sha256(b'Python3.14.4|torch2.11.0+cu128|torchvision0.26.0+cu128|CUDA12.8|RTX3050|ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3').hexdigest()
POLL_SECONDS = 600
LOCAL_GPU_EXECUTION_ALLOWED = False

sys.path[:0] = [str(CAMPAIGN / 'orchestration'), str(REPO / 'scripts'), str(REPO / 'system')]
import coordinator as coord

STOP = False

def log(event, **data):
    row = {'at': time.time(), 'event': event, **data}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open('a') as f:
        f.write(json.dumps(row, sort_keys=True) + '\n')
        f.flush()

def stop(_sig, _frame):
    global STOP
    STOP = True

signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)

def shell_out(args, timeout=15):
    return subprocess.check_output(args, text=True, timeout=timeout, stderr=subprocess.DEVNULL).strip()

def gpu_snapshot():
    row=shell_out(['nvidia-smi','--query-gpu=index,uuid,name,memory.total,memory.used,memory.free','--format=csv,noheader,nounits']).splitlines()
    fields=[x.strip() for x in row[0].split(',')]
    apps=shell_out(['nvidia-smi','--query-compute-apps=gpu_uuid,pid,used_gpu_memory','--format=csv,noheader,nounits']).splitlines()
    process_rows=[]
    for line in apps:
        p=[x.strip() for x in line.split(',')]
        if len(p)==3 and p[0]==GPU_UUID:
            try:process_rows.append((int(p[1]),int(p[2])))
            except ValueError:pass
    return {'index':fields[0],'uuid':fields[1],'model':fields[2],'total':int(fields[3]),'used':int(fields[4]),'free':int(fields[5]),'processes':process_rows}

def ram_available():
    out=shell_out(['free','-m']).splitlines()
    fields=out[1].split()
    return int(fields[6])

def descendants(root_pid):
    if not root_pid:return set()
    rows=shell_out(['ps','-e','-o','pid=,ppid=']).splitlines()
    parents={}
    for row in rows:
        p=row.split()
        if len(p)==2:
            try:parents[int(p[0])]=int(p[1])
            except ValueError:pass
    out={int(root_pid)};changed=True
    while changed:
        changed=False
        for pid,ppid in parents.items():
            if ppid in out and pid not in out:out.add(pid);changed=True
    return out

def current_active(c):
    rows=c.execute("SELECT a.*,j.semantic_id,j.current_state FROM attempts a JOIN jobs j USING(logical_job_id) WHERE a.host='Kakarot' AND a.state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED') ORDER BY a.submitted_at").fetchall()
    return rows[0] if rows else None

def rows_by_id():
    return {j['id']:j for j in (json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip())}

def write_attempt_ledger(path, rows, closure):
    path.write_text(''.join(json.dumps(row,sort_keys=True)+'\n' for row in rows.values() if row['id'] in closure))

def canonical_status():
    return json.loads(STATUS.read_text()) if STATUS.exists() else {}

def eligible_jobs(c, rows, state):
    good=[]
    for r in c.execute("SELECT logical_job_id,dependencies_json FROM jobs WHERE current_state IN ('READY','RETRY_READY') AND job_kind IN ('train','calibration') ORDER BY priority,stage,logical_job_id").fetchall():
        todo=list(json.loads(r['dependencies_json']));seen=set();ok=True
        while todo:
            dep=todo.pop()
            if dep in seen:continue
            seen.add(dep)
            if dep not in state or state[dep].get('status')!='completed' or dep not in rows:
                ok=False;break
            todo.extend(rows[dep]['dependencies'])
        if ok and rows[r['logical_job_id']]['config'].get('clients',5)==5:
            good.append(r['logical_job_id'])
    return good

def attempt_layout(job, c, state, rows, free_vram):
    if not LOCAL_GPU_EXECUTION_ALLOWED:
        raise RuntimeError('Kakarot is coordinator-only; local campaign GPU execution is prohibited')
    eligible=eligible_jobs(c,rows,state)
    if not eligible:return None
    mem=ram_available()
    disk=shutil.disk_usage(REPO).free
    if mem<5000 or disk<20*1024**3:
        log('ADMISSION_WAIT',reason='host_ram_or_disk',ram_available_mib=mem,disk_available_bytes=disk)
        return None
    picked=coord.claim(c,'Kakarot',GPU_INDEX,GPU_UUID,EXPECTED_VRAM,EXPECTED_VRAM,free_vram,eligible,SAFETY_MARGIN)
    return picked

def prepare_and_start(job, c, state, rows, free_vram):
    if not LOCAL_GPU_EXECUTION_ALLOWED:
        raise RuntimeError('Kakarot is coordinator-only; local campaign GPU execution is prohibited')
    aid=job['attempt_id'];jid=job['logical_job_id'];attempt=ATTEMPTS/aid
    if attempt.exists():raise RuntimeError('attempt directory already exists')
    closure=set()
    def visit(i):
        if i in closure:return
        closure.add(i)
        for d in rows[i]['dependencies']:visit(d)
    visit(jid)
    seed={i:state[i] for i in closure-{jid}}
    if any(seed[i].get('status')!='completed' for i in seed):raise RuntimeError('unverified local dependency')
    attempt.mkdir(parents=True)
    subset=attempt/'job_ledger_attempt.jsonl'
    write_attempt_ledger(subset,rows,closure)
    status=subset.with_suffix('.status.json');status.write_text(json.dumps(seed,indent=2,sort_keys=True)+'\n')
    session='fedqclutil-'+aid[:8]
    log_path=attempt/'session.log';exit_path=attempt/'exit_code';launch=attempt/'launch.sh'
    cmd=f"{sys.executable} {REPO/'scripts/run_campaign.py'} --ledger {subset} --job-id {jid} --resume --device cuda --gpu-id 0 --workers 1"
    launch.write_text('#!/usr/bin/env bash\nset -uo pipefail\n'+f'cd {shlex.quote(str(REPO/"system"))}\nexport CUDA_VISIBLE_DEVICES={GPU_UUID}\nexport PYTHONUNBUFFERED=1\nexport PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c\n'+cmd+f' >> {shlex.quote(str(log_path))} 2>&1\nrc=$?\nprintf "%s\\n" "$rc" > {shlex.quote(str(exit_path)+".tmp")}\nmv {shlex.quote(str(exit_path)+".tmp")} {shlex.quote(str(exit_path))}\nexit "$rc"\n')
    launch.chmod(0o700)
    meta={'attempt_id':aid,'logical_job_id':jid,'semantic_id':job['semantic_id'],'session':session,'ledger':str(subset),'runner_state':str(status),'launch_script':str(launch),'session_log':str(log_path),'exit_code_file':str(exit_path),'source_commit':job['source_commit'],'gpu_uuid':GPU_UUID,'expected_vram_mib':EXPECTED_VRAM,'reserved_vram_mib':EXPECTED_VRAM,'safety_margin_mib':SAFETY_MARGIN,'environment_fingerprint':ENV_FINGERPRINT,'dependencies':sorted(closure-{jid})}
    (attempt/'attempt.json').write_text(json.dumps(meta,indent=2,sort_keys=True)+'\n')
    coord.transition(c,aid,'STARTING',persistent_session=session,environment_fingerprint=ENV_FINGERPRINT)
    subprocess.run(['screen','-dmS',session,'/bin/bash',str(launch)],check=True)
    time.sleep(1)
    ps=shell_out(['ps','-eo','pid=,args=']).splitlines();pid=None
    for line in ps:
        if str(subset) in line and 'run_campaign.py' in line and 'ps -eo' not in line:
            try:pid=int(line.strip().split(None,1)[0]);break
            except ValueError:pass
    if not pid:raise RuntimeError('persistent screen worker did not start')
    coord.transition(c,aid,'RUNNING',process_id=pid,persistent_session=session,environment_fingerprint=ENV_FINGERPRINT)
    log('JOB_STARTED',job_id=jid,semantic_id=job['semantic_id'],attempt_id=aid,session=session,pid=pid,gpu_uuid=GPU_UUID,free_vram_mib=free_vram,expected_vram_mib=EXPECTED_VRAM)

def terminal_status(state_entry, job, log_path):
    if state_entry and state_entry.get('status')=='completed' and state_entry.get('exit_code')==0:
        sys.path[:0]=[str(REPO/'scripts'),str(REPO/'system')]
        spec=importlib.util.spec_from_file_location('campaign_runner',REPO/'scripts/run_campaign.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        if module.valid(job):return 'VERIFIED_COMPLETE','run_campaign.valid passed'
        return 'NEEDS_AUDIT','terminal artifact validator rejected output'
    message=Path(log_path).read_text(errors='replace')[-200000:].lower() if Path(log_path).exists() else ''
    if 'out of memory' in message or 'cuda oom' in message:return 'FAILED','CUDA_OOM'
    return 'FAILED','RUNNER_FAILED'

def finalize(c, active, rows, state):
    aid=active['attempt_id'];jid=active['logical_job_id'];attempt=ATTEMPTS/aid
    meta=json.loads((attempt/'attempt.json').read_text());exit_path=Path(meta['exit_code_file'])
    if not exit_path.is_file():return False
    try:code=int(exit_path.read_text().strip())
    except ValueError:code=255
    worker_state=json.loads(Path(meta['runner_state']).read_text())
    entry=worker_state.get(jid)
    job=rows[jid]
    if code!=0:
        kind,validation=terminal_status(None,job,meta['session_log'])
    else:
        kind,validation=terminal_status(entry,job,meta['session_log'])
    if kind=='VERIFIED_COMPLETE':
        canonical=canonical_status();canonical[jid]=entry
        temp=STATUS.with_suffix('.tmp');temp.write_text(json.dumps(canonical,indent=2,sort_keys=True));os.replace(temp,STATUS)
    checksums=json.dumps((entry or {}).get('artifact_sha256',{}),sort_keys=True)
    coord.transition(c,aid,kind,exit_code=code,validation_result=validation,checksums_json=checksums,failure_class=None if kind=='VERIFIED_COMPLETE' else validation)
    c.execute('UPDATE attempts SET reserved_vram_mib=0 WHERE attempt_id=?',(aid,))
    c.execute('UPDATE jobs SET reserved_vram_mib=0 WHERE logical_job_id=?',(jid,))
    coord.update_readiness(c)
    log('JOB_TERMINAL',job_id=jid,semantic_id=job['semantic_id'],attempt_id=aid,state=kind,exit_code=code,validation=validation)
    return True

def watch_directory(path):
    libc=ctypes.CDLL(None,use_errno=True);fd=libc.inotify_init1(0)
    if fd<0:raise OSError(ctypes.get_errno(),'inotify_init1')
    mask=0x00000008|0x00000080|0x00000100
    wd=libc.inotify_add_watch(fd,os.fsencode(path),mask)
    if wd<0:raise OSError(ctypes.get_errno(),'inotify_add_watch')
    return fd

def sample_active(c,active):
    g=gpu_snapshot();apps=g['processes'];pids=descendants(active['process_id']);campaign=sum(mem for pid,mem in apps if pid in pids);other=sum(mem for pid,mem in apps if pid not in pids)
    expected=int(active['expected_vram_mib'] or EXPECTED_VRAM);remaining=max(0,expected-campaign);old=int(active['observed_peak_vram_mib'] or 0);peak=max(old,campaign);ram=ram_available();disk=shutil.disk_usage(REPO).free
    c.execute('BEGIN IMMEDIATE');c.execute('UPDATE attempts SET observed_peak_vram_mib=?,reserved_vram_mib=?,heartbeat_at=?,progress_at=? WHERE attempt_id=?',(peak,remaining,time.time(),time.time(),active['attempt_id']));c.execute('UPDATE jobs SET observed_peak_vram_mib=?,reserved_vram_mib=?,heartbeat_at=?,progress_at=? WHERE logical_job_id=?',(peak,remaining,time.time(),time.time(),active['logical_job_id']));coord.event(c,active['logical_job_id'],active['attempt_id'],'VRAM_SAMPLE',{'observed_peak_mib':peak,'campaign_current_mib':campaign,'reservation_remaining_mib':remaining,'free_mib':g['free']});coord.record_sample(c,'Kakarot',GPU_UUID,g['total'],g['used'],g['free'],{'campaign_pids':len([pid for pid,_ in apps if pid in pids]),'campaign_process_memory_mib':campaign,'unrelated_processes':len([pid for pid,_ in apps if pid not in pids])},other,campaign,remaining,ram,disk);c.execute('COMMIT')
    log('RESOURCE_SAMPLE',job_id=active['logical_job_id'],gpu_free_mib=g['free'],campaign_mib=campaign,other_mib=other,reservation_remaining_mib=remaining,ram_available_mib=ram,disk_available_bytes=disk)

def main():
    if not LOCAL_GPU_EXECUTION_ALLOWED:
        raise SystemExit('Kakarot is coordinator-only; use the remote fleet supervisor for campaign GPU jobs')
    c=coord.connect(DB);rows=rows_by_id();poller=select.poll();active_watch=None;watch_fd=None
    while not STOP:
        active=current_active(c)
        if active:
            adir=ATTEMPTS/active['attempt_id']
            exit_file=adir/'exit_code'
            if exit_file.is_file():
                if finalize(c,active,rows,canonical_status()):continue
            if watch_fd is None or active_watch!=str(adir):
                if watch_fd is not None:
                    try:os.close(watch_fd)
                    except OSError:pass
                watch_fd=watch_directory(adir);active_watch=str(adir);poller.register(watch_fd,select.POLLIN)
            events=poller.poll(POLL_SECONDS*1000)
            if events:
                try:os.read(watch_fd,65536)
                except BlockingIOError:pass
                continue
            # Ten-minute healthy-run sample; do not infer a stall from a quiet log.
            active=current_active(c)
            if active:
                if active['process_id'] and not Path(f'/proc/{active["process_id"]}').exists() and not exit_file.exists():
                    log('ATTEMPT_PROCESS_MISSING',attempt_id=active['attempt_id'],pid=active['process_id'])
                    coord.transition(c,active['attempt_id'],'INTERRUPTED',exit_code=255,failure_class='PROCESS_MISSING')
                    c.execute('UPDATE attempts SET reserved_vram_mib=0 WHERE attempt_id=?',(active['attempt_id'],));c.execute('UPDATE jobs SET reserved_vram_mib=0 WHERE logical_job_id=?',(active['logical_job_id'],));continue
                sample_active(c,active)
            continue
        if watch_fd is not None:
            try:poller.unregister(watch_fd);os.close(watch_fd)
            except OSError:pass
            watch_fd=None;active_watch=None
        coord.update_readiness(c)
        g=gpu_snapshot();state=canonical_status();eligible=eligible_jobs(c,rows,state)
        if not eligible or ram_available()<5000 or shutil.disk_usage(REPO).free<20*1024**3:
            log('QUEUE_WAIT',eligible_local=len(eligible),free_vram_mib=g['free'],ram_available_mib=ram_available())
            time.sleep(POLL_SECONDS);continue
        job=coord.claim(c,'Kakarot',GPU_INDEX,GPU_UUID,EXPECTED_VRAM,EXPECTED_VRAM,g['free'],eligible,SAFETY_MARGIN)
        if not job:
            log('QUEUE_WAIT',eligible_local=len(eligible),free_vram_mib=g['free'],reason='VRAM reservation plus safety margin does not fit')
            time.sleep(POLL_SECONDS);continue
        try:prepare_and_start(job,c,state,rows,g['free'])
        except Exception as e:
            import traceback
            coord.transition(c,job['attempt_id'],'NEEDS_AUDIT',failure_class='PREPARATION_FAILURE',exit_code=255,validation_result=repr(e));c.execute('UPDATE attempts SET reserved_vram_mib=0 WHERE attempt_id=?',(job['attempt_id'],));c.execute('UPDATE jobs SET reserved_vram_mib=0 WHERE logical_job_id=?',(job['logical_job_id'],));log('PREPARATION_FAILED',job_id=job['logical_job_id'],error=repr(e),traceback=traceback.format_exc());break
    log('SUPERVISOR_STOPPED')

if __name__=='__main__':
    main()
