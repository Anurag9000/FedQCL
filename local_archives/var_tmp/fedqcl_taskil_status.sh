host=$(hostname)
echo "HOST=$host TIME=$(date -Is) REV=$(git -C ~/Projects/FedQCL_Task rev-parse HEAD)"
python3 - <<'PY'
import json, pathlib, collections, subprocess, os, re
host=os.uname().nodename.lower()
h='mtech' if 'mtech' in host else 'v100'
r=pathlib.Path.home()/'Projects/FedQCL_Task/experiments/task_il_pdf_six_5seed/runtime'/h
for f in ['job_ledger.jsonl','live_state.json']:
 p=r/f
 print('FILE',f,'exists',p.exists(),'mtime',p.stat().st_mtime if p.exists() else '')
 if f.endswith('.jsonl') and p.exists():
  rows=[json.loads(x) for x in p.read_text().splitlines() if x.strip()]
  print('ledger',len(rows),collections.Counter(x['kind'] for x in rows))
 if f.endswith('.json') and p.exists():
  d=json.loads(p.read_text()); j=d.get('jobs',{})
  print('state',d.get('updated_at'),d.get('mode'),d.get('training_total'),d.get('active_count'),d.get('pending_training'),collections.Counter(x.get('state') for x in j.values()))
procs=subprocess.Popen(['ps','-eo','pid=,args='],stdout=subprocess.PIPE).communicate()[0].decode().splitlines()
found=[x.strip() for x in procs if 'scripts/run_campaign.py' in x and '--job-id' in x]
print('RUN_CAMPAIGN_COUNT',len(found))
for x in found:
 m=re.search(r'--job-id\s+(\S+)',x); print('PROC',x.split()[0],m.group(1) if m else '?')
print('DISPATCHERS')
for x in procs:
 if 'dispatch_host.py' in x and 'python' in x: print(x.strip())
PY
nvidia-smi --query-gpu=index,name,memory.total,memory.used,memory.free --format=csv,noheader
