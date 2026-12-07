#!/usr/bin/env python3
"""Create a checksum-audited, non-payload export of a point-in-time FedQCL utility campaign."""
import datetime as dt
import gzip
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

CAMPAIGN = Path('/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c')
REPO = Path('/home/anurag-basistha/Projects/Untapped/FedQCL_Task')
EXPORT_PARENT = REPO/'research_results/utility-ffba3c80fb9c/snapshots'
ACTIVE = {'CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED'}
PAYLOAD_EXTS = {'.pt','.pth','.ckpt','.safetensors','.onnx','.pb','.npy','.npz','.pkl','.pickle','.h5','.hdf5','.tar','.tgz','.zip','.7z','.rar'}
MODEL_TOKENS = ('checkpoint','server.pt','global_model','client_model','model_weights','weights.')
TEXT_GZIP_EXTS = {'.jsonl','.log','.csv','.txt','.md'}
OMIT_NAMES = {'machines.md','credentials','passwords','id_rsa','id_ed25519','codex_v100_access','known_hosts'}

started = dt.datetime.now(dt.timezone.utc)
name = 'verified_'+started.strftime('%Y%m%dT%H%M%SZ')
STAGE = EXPORT_PARENT/('.'+name+'.staging')
FINAL = EXPORT_PARENT/name
if STAGE.exists() or FINAL.exists():
    raise SystemExit('snapshot staging/final path already exists; preserve and inspect it before retry')
STAGE.mkdir(parents=True, exist_ok=False)
EXPORT_PARENT.mkdir(parents=True, exist_ok=True)
manifest_path = STAGE/'ARTIFACT_MANIFEST.jsonl'
excluded_path = STAGE/'EXCLUDED_PAYLOADS.jsonl'
manifest_f = manifest_path.open('w', encoding='utf-8')
excluded_f = excluded_path.open('w', encoding='utf-8')
manifest_count=0; excluded_count=0; raw_bytes=0; stored_bytes=0
excluded_bytes=0; reason_counts=Counter(); included_by_category=Counter(); excluded_by_reason=Counter(); host_counts=Counter()

def sha256_file(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''): h.update(block)
    return h.hexdigest()

def write_jsonl_line(stream, obj):
    stream.write(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n')

def skip_reason(src, rel):
    p=Path(rel); name_low=p.name.lower(); suffixes=[s.lower() for s in p.suffixes]
    if p.name.lower() in OMIT_NAMES or any(t in name_low for t in ('credential','password','private_key')): return 'credential_or_access_material'
    if any(part.lower() in {'__pycache__','.git','.cache','venv','.venv','env','site-packages','node_modules'} for part in p.parts): return 'environment_or_cache'
    if name_low.endswith(('.sqlite3-wal','.sqlite3-shm')): return 'transient_sqlite_sidecar; authoritative_database_snapshotted'
    if name_low.endswith('.lock'): return 'transient_lock_file'
    if name_low.endswith(('.pyc','.pyo')): return 'compiled_cache'
    if name_low.endswith('.bundle') or name_low=='source.bundle': return 'repository_bundle_duplicate_of_target_git_history'
    if name_low.endswith(('.tmp','.partial.pt','.partial.pth','.partial.ckpt')) and any(t in name_low for t in MODEL_TOKENS): return 'partial_model_checkpoint'
    if any(s in PAYLOAD_EXTS for s in suffixes):
        if any(s in suffixes for s in {'.pt','.pth','.ckpt','.safetensors','.onnx','.pb'}): return 'model_or_checkpoint_payload'
        if any(s in suffixes for s in {'.npy','.npz','.pkl','.pickle','.h5','.hdf5'}): return 'dataset_or_array_payload'
        return 'dataset_archive_payload'
    if any(token in name_low for token in MODEL_TOKENS): return 'model_or_checkpoint_payload'
    return None

def gzip_choice(src):
    low=src.name.lower()
    if low.endswith('.jsonl.partial'): return True, src.name+'.gz'
    if src.suffix.lower() in TEXT_GZIP_EXTS: return True, src.name+'.gz'
    if src.suffix.lower()=='.json' and src.stat().st_size>64*1024: return True, src.name+'.gz'
    return False, src.name

def copy_one(src, source_rel, dest_rel, category, job_id=None, semantic_id=None, attempt_id=None,
             attempt_state=None, source_host=None, expected_sha=None, receipt_status=None):
    global manifest_count, raw_bytes, stored_bytes
    src=Path(src); dest_rel=Path(dest_rel)
    if src.is_symlink():
        record={'source_relative_to_campaign_root':str(source_rel),'destination_relative_to_snapshot':str(dest_rel),
                'reason':'symlink_not_followed','category':category}
        write_jsonl_line(excluded_f,record); return False
    reason=skip_reason(src, str(source_rel))
    if reason:
        record={'source_relative_to_campaign_root':str(source_rel),'source_bytes':src.stat().st_size,
                'reason':reason,'category':category,'logical_job_id':job_id,'semantic_id':semantic_id,
                'attempt_id':attempt_id,'attempt_state':attempt_state}
        if expected_sha: record['receipt_sha256']=expected_sha
        write_jsonl_line(excluded_f,record)
        excluded_by_reason[reason]+=1
        return False
    compress,stored_name=gzip_choice(src)
    dest_rel=dest_rel.with_name(stored_name)
    dest=STAGE/dest_rel;dest.parent.mkdir(parents=True,exist_ok=True)
    before=src.stat(); source_hash=hashlib.sha256(); source_size=0
    temp=dest.with_name(dest.name+'.partial-write')
    if temp.exists(): raise RuntimeError('unexpected staging temp already exists: '+str(temp))
    try:
        if compress:
            with src.open('rb') as inp, temp.open('wb') as raw_out:
                with gzip.GzipFile(filename='',mode='wb',fileobj=raw_out,mtime=0,compresslevel=6) as gz:
                    for block in iter(lambda:inp.read(2*1024*1024),b''):
                        source_hash.update(block);source_size+=len(block);gz.write(block)
        else:
            with src.open('rb') as inp, temp.open('wb') as out:
                for block in iter(lambda:inp.read(2*1024*1024),b''):
                    source_hash.update(block);source_size+=len(block);out.write(block)
        after=src.stat()
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):
            raise RuntimeError('source changed while snapshotting: '+str(source_rel))
        src_hash=source_hash.hexdigest()
        if expected_sha and src_hash!=expected_sha:
            raise RuntimeError(f'collection receipt hash mismatch: {source_rel}; expected={expected_sha}; actual={src_hash}')
        os.replace(temp,dest)
        dest_hash=sha256_file(dest);dest_size=dest.stat().st_size
        if not compress and dest_hash!=src_hash: raise RuntimeError('identity-copy hash mismatch: '+str(dest_rel))
        if compress:
            check=hashlib.sha256();uncompressed=0
            with gzip.open(dest,'rb') as stream:
                for block in iter(lambda:stream.read(2*1024*1024),b''):check.update(block);uncompressed+=len(block)
            if check.hexdigest()!=src_hash or uncompressed!=source_size: raise RuntimeError('gzip round-trip mismatch: '+str(dest_rel))
        rec={'source_relative_to_campaign_root':str(source_rel),'destination_relative_to_snapshot':str(dest_rel),
             'category':category,'encoding':'gzip' if compress else 'identity','source_bytes':source_size,
             'source_sha256':src_hash,'stored_bytes':dest_size,'stored_sha256':dest_hash,
             'logical_job_id':job_id,'semantic_id':semantic_id,'attempt_id':attempt_id,
             'attempt_state':attempt_state,'source_host':source_host,'receipt_status':receipt_status}
        write_jsonl_line(manifest_f,rec);manifest_count+=1;raw_bytes+=source_size;stored_bytes+=dest_size;included_by_category[category]+=1
        if manifest_count%500==0:
            manifest_f.flush();excluded_f.flush()
            print(json.dumps({'copied_files':manifest_count,'raw_gib':round(raw_bytes/1024**3,2),'stored_gib':round(stored_bytes/1024**3,2)}),flush=True)
        return True
    finally:
        if temp.exists(): temp.unlink()

def record_exclusion(path, source_rel, reason, category, expected_sha=None):
    global excluded_count, excluded_bytes
    size=Path(path).stat().st_size if Path(path).exists() else None
    row={'source_relative_to_campaign_root':str(source_rel),'source_bytes':size,'reason':reason,'category':category}
    if expected_sha: row['receipt_sha256']=expected_sha
    write_jsonl_line(excluded_f,row);excluded_count+=1;excluded_by_reason[reason]+=1
    if size: excluded_bytes+=size

# Snapshot the live coordinator database using SQLite's consistent backup API.
source_db=CAMPAIGN/'orchestration/campaign.sqlite3'
raw_db=STAGE/'campaign_state/campaign.sqlite3';raw_db.parent.mkdir(parents=True,exist_ok=True)
with sqlite3.connect(source_db) as src_db, sqlite3.connect(raw_db) as dst_db:
    src_db.backup(dst_db,pages=256,sleep=0.01)
with sqlite3.connect(raw_db) as check_db:
    integrity=check_db.execute('PRAGMA integrity_check').fetchone()[0]
    if integrity!='ok': raise RuntimeError('SQLite campaign snapshot failed integrity_check: '+str(integrity))
    check_db.row_factory=sqlite3.Row
    jobs=[dict(r) for r in check_db.execute('SELECT * FROM jobs ORDER BY semantic_id')]
    attempts=[dict(r) for r in check_db.execute('SELECT * FROM attempts ORDER BY submitted_at,attempt_number')]
    meta={r['key']:r['value'] for r in check_db.execute('SELECT key,value FROM campaign_meta')}
    state_counts=dict(check_db.execute('SELECT current_state,count(*) FROM jobs GROUP BY current_state').fetchall())
    kind_state=[dict(r) for r in check_db.execute('SELECT job_kind,current_state,count(*) AS count FROM jobs GROUP BY job_kind,current_state ORDER BY job_kind,current_state')]
    attempt_counts=dict(check_db.execute('SELECT state,count(*) FROM attempts GROUP BY state').fetchall())
if len(jobs)!=528: raise RuntimeError(f'expected 528 jobs in DB snapshot; found {len(jobs)}')
complete=[j for j in jobs if j['current_state']=='VERIFIED_COMPLETE']
if not complete: raise RuntimeError('no verified complete jobs in DB snapshot')
ledger=CAMPAIGN/'ledger/job_ledger_utility.jsonl';ledger_hash=sha256_file(ledger)
if meta.get('ledger_sha256')!=ledger_hash: raise RuntimeError('SQLite ledger hash does not match current campaign ledger')
job_by_id={j['logical_job_id']:j for j in jobs}
attempt_by_id={a['attempt_id']:a for a in attempts}
# Snapshot machine-readable ledger plus all coordinator tables for easier inspection.
ledger_dest=STAGE/'campaign_state/job_ledger_utility.jsonl.gz'
copy_one(ledger,'ledger/job_ledger_utility.jsonl','campaign_state/job_ledger_utility.jsonl','campaign_ledger',expected_sha=ledger_hash)
# The live runner status is supplemental; SQLite snapshot remains authoritative for coordinator states.
status=CAMPAIGN/'ledger/job_ledger_utility.status.json'
if status.exists(): copy_one(status,'ledger/job_ledger_utility.status.json','campaign_state/job_ledger_utility.status.json','runner_status')
# Export SQLite table snapshots as deterministic JSONL.gz, preserving all coordinator state and event history.
with sqlite3.connect(raw_db) as db:
    db.row_factory=sqlite3.Row
    for table in ('campaign_meta','jobs','attempts','events','devices','resource_samples'):
        dest_rel=Path('campaign_state')/(table+'.jsonl.gz');dest=(STAGE/dest_rel);tmp=dest.with_name(dest.name+'.tmp')
        dest.parent.mkdir(parents=True,exist_ok=True)
        q=db.execute('SELECT * FROM '+table)
        source_hash=hashlib.sha256();source_len=0
        with tmp.open('wb') as raw_out:
            with gzip.GzipFile(filename='',mode='wb',fileobj=raw_out,mtime=0,compresslevel=6) as gz:
                for row in q:
                    line=(json.dumps(dict(row),sort_keys=True,separators=(',',':'),ensure_ascii=False,default=str)+'\n').encode()
                    source_hash.update(line);source_len+=len(line);gz.write(line)
        os.replace(tmp,dest);stored_hash=sha256_file(dest);stored_len=dest.stat().st_size
        write_jsonl_line(manifest_f,{'source_relative_to_campaign_root':'orchestration/campaign.sqlite3#'+table,'destination_relative_to_snapshot':str(dest_rel),'category':'coordinator_table','encoding':'gzip','source_bytes':source_len,'source_sha256':source_hash.hexdigest(),'stored_bytes':stored_len,'stored_sha256':stored_hash,'receipt_status':'serialized from consistent SQLite backup'})
        manifest_count+=1;raw_bytes+=source_len;stored_bytes+=stored_len;included_by_category['coordinator_table']+=1
# gzip the consistent SQLite backup and retain only the compressed form in the snapshot.
raw_db_rel='orchestration/campaign.sqlite3';raw_db_size=raw_db.stat().st_size;raw_db_sha=sha256_file(raw_db)
db_gz=STAGE/'campaign_state/campaign.sqlite3.gz'
with raw_db.open('rb') as inp,db_gz.open('wb') as out,gzip.GzipFile(filename='',mode='wb',fileobj=out,mtime=0,compresslevel=6) as gz:shutil.copyfileobj(inp,gz,2*1024*1024)
raw_db.unlink(); db_stored_sha=sha256_file(db_gz);db_stored_size=db_gz.stat().st_size
write_jsonl_line(manifest_f,{'source_relative_to_campaign_root':raw_db_rel,'destination_relative_to_snapshot':'campaign_state/campaign.sqlite3.gz','category':'coordinator_database','encoding':'gzip','source_bytes':raw_db_size,'source_sha256':raw_db_sha,'stored_bytes':db_stored_size,'stored_sha256':db_stored_sha,'receipt_status':'SQLite backup integrity_check passed; gzip stored'})
manifest_count+=1;raw_bytes+=raw_db_size;stored_bytes+=db_stored_size;included_by_category['coordinator_database']+=1
# Include an easy-to-read complete job and attempt roster from the consistent backup.
for table,rows in [('jobs',jobs),('attempts',attempts)]:
    dest_rel=Path('campaign_state')/(table+'_roster.jsonl.gz');dest=STAGE/dest_rel
    with dest.open('wb') as out,gzip.GzipFile(filename='',mode='wb',fileobj=out,mtime=0,compresslevel=6) as gz:
        for row in rows: gz.write((json.dumps(row,sort_keys=True,separators=(',',':'),ensure_ascii=False,default=str)+'\n').encode())
    src_hash=hashlib.sha256();src_bytes=0
    for row in rows:
        line=(json.dumps(row,sort_keys=True,separators=(',',':'),ensure_ascii=False,default=str)+'\n').encode();src_hash.update(line);src_bytes+=len(line)
    write_jsonl_line(manifest_f,{'source_relative_to_campaign_root':'orchestration/campaign.sqlite3#'+table,'destination_relative_to_snapshot':str(dest_rel),'category':'campaign_roster','encoding':'gzip','source_bytes':src_bytes,'source_sha256':src_hash.hexdigest(),'stored_bytes':dest.stat().st_size,'stored_sha256':sha256_file(dest),'receipt_status':'serialized from consistent SQLite backup'})
    manifest_count+=1;raw_bytes+=src_bytes;stored_bytes+=dest.stat().st_size;included_by_category['campaign_roster']+=1
# The expected collection directories and their collection receipts define the complete output set.
output_root=CAMPAIGN/'verified_results/outputs'
expected_ids={j['semantic_id'] for j in complete}
actual_ids={p.name for p in output_root.iterdir() if p.is_dir()}
if expected_ids!=actual_ids:
    raise RuntimeError(f'complete-job/output directory mismatch: missing={len(expected_ids-actual_ids)} extra={len(actual_ids-expected_ids)}')
for index,job in enumerate(sorted(complete,key=lambda x:x['semantic_id']),1):
    sid=job['semantic_id'];jid=job['logical_job_id'];src_dir=output_root/sid;receipt_path=src_dir/'collection_receipt.json'
    if not receipt_path.is_file():raise RuntimeError('missing collection receipt: '+sid)
    receipt=json.loads(receipt_path.read_text())
    if receipt.get('semantic_id')!=sid or receipt.get('logical_job_id')!=jid or not receipt.get('artifact_checksums'):
        raise RuntimeError('collection receipt identity/hash map invalid: '+sid)
    host=receipt.get('assigned_host');host_counts[host or 'UNATTRIBUTED']+=1
    expected={str(k).replace('\\','/').lstrip('/'):v for k,v in receipt['artifact_checksums'].items()}
    files=sorted(p for p in src_dir.rglob('*') if p.is_file())
    for src in files:
        rel=src.relative_to(src_dir).as_posix();expected_sha=expected.get(rel)
        receipt_status='receipt_sha256_match' if expected_sha else ('collection_receipt_self_record' if rel=='collection_receipt.json' else 'unlisted_extra_preserved')
        copy_one(src,Path('verified_results/outputs')/sid/rel,Path('verified_results')/sid/rel,'verified_output',jid,sid,
                 source_host=host,expected_sha=expected_sha,receipt_status=receipt_status)
    actual={p.relative_to(src_dir).as_posix() for p in files if p.name!='collection_receipt.json'}
    missing=set(expected)-actual
    if missing:
        raise RuntimeError('receipt-listed files missing while exporting: '+sid+' '+repr(sorted(missing)[:3]))
    if index%50==0: print(json.dumps({'verified_jobs_exported':index,'total_verified_jobs':len(complete),'host_counts':dict(host_counts)}),flush=True)
# Include all complete-job receipt files and all dataset generation/validation receipts.
for sub,cat in [('remote_receipts','remote_receipt'),('data_receipts','data_receipt')]:
    src_dir=CAMPAIGN/'verified_results'/sub
    for src in sorted(src_dir.glob('*.json')):
        copy_one(src,Path('verified_results')/sub/src.name,Path('receipts')/sub/src.name,cat)
# Preserve every terminal attempt's provenance, diagnostic logs and non-payload files; active logs remain live and are excluded.
terminal_attempts=[a for a in attempts if a['state'] not in ACTIVE]
for i,a in enumerate(terminal_attempts,1):
    aid=a['attempt_id'];src_dir=CAMPAIGN/'attempts'/aid
    if not src_dir.is_dir():raise RuntimeError('terminal attempt directory missing: '+aid)
    for src in sorted(p for p in src_dir.rglob('*') if p.is_file()):
        rel=src.relative_to(src_dir).as_posix()
        copy_one(src,Path('attempts')/aid/rel,Path('attempts')/aid/rel,'terminal_attempt',a['logical_job_id'],job_by_id[a['logical_job_id']]['semantic_id'],aid,a['state'],a.get('host'))
    if i%200==0: print(json.dumps({'terminal_attempts_exported':i,'total_terminal_attempts':len(terminal_attempts)}),flush=True)
# Keep static metadata for active attempts, never copy their changing logs/output trees.
for a in [a for a in attempts if a['state'] in ACTIVE]:
    aid=a['attempt_id'];src_dir=CAMPAIGN/'attempts'/aid
    for name in ('attempt.json','job_ledger_attempt.jsonl','job_ledger_attempt.status.json'):
        src=src_dir/name
        if src.is_file():
            copy_one(src,Path('attempts')/aid/name,Path('active_attempt_metadata')/aid/name,'active_attempt_metadata',a['logical_job_id'],job_by_id[a['logical_job_id']]['semantic_id'],aid,a['state'],a.get('host'))
    for src in src_dir.rglob('*'):
        if src.is_file() and src.name not in ('attempt.json','job_ledger_attempt.jsonl','job_ledger_attempt.status.json'):
            record_exclusion(src,Path('attempts')/aid/src.relative_to(src_dir),'active_attempt_payload_omitted_mutable', 'active_attempt',None)
# Campaign analysis, logs, reports, checksums and orchestration tooling; no access inventory or credentials.
for relroot in ('analysis','logs','checksums','reports'):
    srcdir=CAMPAIGN/relroot
    if srcdir.exists():
        for src in sorted(p for p in srcdir.rglob('*') if p.is_file()):
            copy_one(src,Path(relroot)/src.relative_to(srcdir),Path('campaign_metadata')/relroot/src.relative_to(srcdir),relroot)
# Include runtime version fingerprints only; omit fleet address/access inventories.
for src in sorted((CAMPAIGN/'inventory').glob('remote_runtime*.json')):
    copy_one(src,Path('inventory')/src.name,Path('campaign_metadata/inventory')/src.name,'runtime_environment')
# Orchestration code and correction evidence, excluding source bundle, live SQLite files, locks and environment/cache artifacts.
for src in sorted(p for p in (CAMPAIGN/'orchestration').rglob('*') if p.is_file()):
    rel=src.relative_to(CAMPAIGN)
    if src.name in {'campaign.sqlite3','campaign.sqlite3-wal','campaign.sqlite3-shm','fleet-supervisor.lock'}: continue
    if src.name=='source.bundle':
        record_exclusion(src,rel,'repository_bundle_duplicate_of_target_git_history','campaign_source_bundle')
        continue
    if '__pycache__' in src.parts: continue
    copy_one(src,rel,Path('campaign_metadata')/rel,'orchestration_source')
# Preserve only textual dataset manifests, never dataset archives or generated payloads.
for src in sorted((CAMPAIGN/'datasets').glob('*')):
    if src.is_file():
        copy_one(src,Path('datasets')/src.name,Path('campaign_metadata/datasets')/src.name,'dataset_manifest_or_payload')
# Exclusion inventory for the explicitly excluded CIFAR and generated dataset payload archives.
for src in sorted((CAMPAIGN/'datasets').glob('*')):
    if src.is_file() and skip_reason(src,Path('datasets')/src.name):
        reason=skip_reason(src,Path('datasets')/src.name)
        if not any(json.loads(x).get('source_relative_to_campaign_root')==str(Path('datasets')/src.name) for x in excluded_path.read_text().splitlines() if x):
            record_exclusion(src,Path('datasets')/src.name,reason,'dataset_payload')
# Snapshot definition and strict coverage receipt.
counts_by_kind=Counter(j['job_kind'] for j in complete)
# Calculate exact exclusion counts and bytes from the manifest, including LFS files.
reason_bytes=defaultdict(int); reason_file_counts=Counter()
for line in excluded_path.read_text().splitlines():
    if line:
        row=json.loads(line);reason_bytes[row['reason']]+=int(row.get('source_bytes') or 0);reason_file_counts[row['reason']]+=1
exclusions_by_reason={k:{'files':reason_file_counts[k],'source_bytes':reason_bytes[k]} for k in reason_file_counts}
excluded_count=sum(reason_file_counts.values());excluded_bytes=sum(reason_bytes.values())
snapshot={
 'campaign':'FedQCL utility-representative-matched-off campaign','campaign_id':'ffba3c80fb9c','snapshot_at_utc':started.isoformat(),
 'logical_job_count':len(jobs),'job_state_counts':state_counts,'verified_complete_count':len(complete),
 'verified_complete_by_kind':dict(counts_by_kind),'attempt_count':len(attempts),'attempt_state_counts':attempt_counts,
 'terminal_attempts_included':len(terminal_attempts),'active_attempts_metadata_only':len(attempts)-len(terminal_attempts),
 'source_commit':meta.get('source_commit'),'ledger_sha256':ledger_hash,'source_collection_root':'verified_results/outputs',
 'verified_output_directories':len(actual_ids),'collection_receipts_checked':len(complete),'receipt_source_host_counts':dict(host_counts),
 'included_file_count':manifest_count,'included_source_bytes':raw_bytes,'included_stored_bytes':stored_bytes,
 'excluded_file_count':excluded_count,'excluded_source_bytes':excluded_bytes,'exclusions_by_reason':exclusions_by_reason,
 'excluded_payload_policy':['model/checkpoint weights','dataset and array payloads','environment/cache files','live attempt payloads','credential/access inventory','temporary database sidecars'],
 'git_lfs_tracked_in_checkout':0,'export_encoding':'deterministic gzip for JSONL/log/text and large JSON; identity otherwise',
 'sqlite_integrity_check':integrity,'campaign_state_authority':'campaign_state/campaign.sqlite3.gz','runner_status_is_supplemental':True,
 'final_aggregate_analysis_status':'not complete; utility-analysis remains blocked in snapshot',
}
(STAGE/'campaign_snapshot.json').write_text(json.dumps(snapshot,indent=2,sort_keys=True)+'\n')
readme='''# Verified FedQCL utility campaign snapshot\n\n'''+f'''Snapshot time: **{started.isoformat()}**. This is a point-in-time archival snapshot of the 528-job `utility-representative-matched-off` campaign (source commit `{meta.get('source_commit')}`). The coordinator ledger marked **{len(complete)} jobs VERIFIED_COMPLETE** at capture time.\n\n## Captured scope\n\n- Every one of the {len(complete)} verified job output directories, matched by logical job ID and semantic ID to the authoritative SQLite snapshot.\n- All terminal attempt provenance and diagnostics ({len(terminal_attempts)} attempts); active attempt metadata only, to avoid copying changing logs.\n- The 528-row campaign ledger, its runner status supplement, SQLite coordinator snapshot, inspectable job/attempt/event/resource tables, all remote and dataset receipts, campaign reports, runtime fingerprints, orchestration sources, and the utility overhead correction patch and record.\n- Each output collection receipt is included and its listed artifact checksums were checked against the local collected files while exporting. `rounds.jsonl.partial` (if present) is retained as an unlisted extra, clearly marked in the manifest.\n\n## Files and checksums\n\n`ARTIFACT_MANIFEST.jsonl` maps every included file to its source path, destination, original and stored SHA-256, byte counts, compression, job/attempt identity and receipt status. Compressed files are decompressed and checked against the source digest during export. `EXCLUDED_PAYLOADS.jsonl` records excluded model, checkpoint, dataset, array, cache and live-attempt payload files with sizes and receipt hashes when available. `campaign_snapshot.json` contains state counts, source revision, ledger hash, host assignment counts and coverage totals.\n\nJSONL and log files are deterministic gzip files ending in `.gz`; JSON files larger than 64 KiB are also gzip-compressed. Dataset manifests, specifications, schedules, configs, metrics, communications, decisions, summaries, validation receipts, collection receipts and diagnostics are retained. Model/checkpoint weights, dataset/array payloads, environments, caches, credentials and access inventories are excluded. The full final aggregate campaign analysis is not included because the campaign was not complete at snapshot time.\n\nThe previous `research_results/utility-ffba3c80fb9c` files remain historical snapshots. This dated directory is the complete verified-result export at the timestamp above.\n'''
(STAGE/'README.md').write_text(readme)
manifest_f.flush();manifest_f.close();excluded_f.flush();excluded_f.close()
# Verify manifest and files before publishing the snapshot directory.
manifest_rows=[json.loads(x) for x in manifest_path.read_text().splitlines() if x]
manifest_count=len(manifest_rows)
raw_bytes=sum(int(r['source_bytes']) for r in manifest_rows)
stored_bytes=sum(int(r['stored_bytes']) for r in manifest_rows)
if len(manifest_rows)!=manifest_count:raise RuntimeError(f'manifest count mismatch {len(manifest_rows)} != {manifest_count}')
for rec in manifest_rows:
    p=STAGE/rec['destination_relative_to_snapshot']
    if not p.is_file() or p.stat().st_size!=rec['stored_bytes'] or sha256_file(p)!=rec['stored_sha256']:
        raise RuntimeError('stored artifact verification failed: '+str(p))
# Ensure exactly one output record exists for every verified logical job.
out_ids={r['semantic_id'] for r in manifest_rows if r['category']=='verified_output'}
if out_ids!=expected_ids:raise RuntimeError(f'exported verified result IDs mismatch: missing={len(expected_ids-out_ids)} extra={len(out_ids-expected_ids)}')
if max((p.stat().st_size for p in STAGE.rglob('*') if p.is_file()),default=0)>=100*1024*1024:
    raise RuntimeError('a staged file meets/exceeds GitHub 100 MiB single-file limit')
# Reconcile current live DB after export; new completions are reported for a follow-up delta snapshot.
with sqlite3.connect(source_db) as live:
    latest_complete={r[0] for r in live.execute("SELECT semantic_id FROM jobs WHERE current_state='VERIFIED_COMPLETE'")}
newly_complete=latest_complete-expected_ids
snapshot['newly_verified_after_snapshot_started']=sorted(newly_complete)
snapshot['live_verified_count_after_export']=len(latest_complete)
(STAGE/'campaign_snapshot.json').write_text(json.dumps(snapshot,indent=2,sort_keys=True)+'\n')
if newly_complete:
    print(json.dumps({'newly_verified_during_export':len(newly_complete),'ids':sorted(newly_complete)}),flush=True)
# Final atomic stage rename.
os.replace(STAGE,FINAL)
print(json.dumps({'snapshot_dir':str(FINAL),'verified_jobs':len(complete),'attempts_included':len(terminal_attempts),
                  'active_attempts_metadata_only':len(attempts)-len(terminal_attempts),'included_files':manifest_count,
                  'included_raw_gib':round(raw_bytes/1024**3,3),'included_stored_gib':round(stored_bytes/1024**3,3),
                  'excluded_files':sum(excluded_by_reason.values()),'excluded_gib':round(excluded_bytes/1024**3,3),
                  'states':state_counts,'newly_verified_after_start':len(newly_complete),'host_counts':dict(host_counts)},sort_keys=True),flush=True)
