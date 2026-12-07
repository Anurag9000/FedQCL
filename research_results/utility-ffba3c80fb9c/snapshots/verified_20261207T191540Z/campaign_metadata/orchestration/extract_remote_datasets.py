#!/usr/bin/env python3
"""Verify staged utility datasets and unpack them into an isolated worktree."""
import argparse
import json
import re
import shlex
import subprocess
from pathlib import Path

import paramiko

INVENTORY = Path('/home/anurag-basistha/machines.md')
CAMPAIGN = 'FedQCL_Utility_ffba3c80fb9c'
HOSTS = {
    'b550': ('key', None, '/home/anurag/Projects', '/home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c'),
    'mtech': ('key', None, '/home/anurag24092/Projects', '/home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c'),
    'v100': ('key', None, '/home/anurag24092/Projects', '/home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c'),
    'iiitd': ('password', 'Additional GPU server', '/home/anurag/Projects', '/home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c'),
    'h100': ('password', 'H100 server (gpu2)', '/home/rl-group4/Projects', '/home/rl-group4/Projects/FedQCL_Task-utility-ffba3c80fb9c'),
}


def remote_script(projects, repo):
    q = shlex.quote
    campaign = q(f'{projects}/{CAMPAIGN}')
    repo_q = q(repo)
    return f'''set -euo pipefail
campaign={campaign}
repo={repo_q}
archive="$campaign/datasets/datasets.tar.gz"
manifest="$campaign/datasets/datasets.tar.manifest.json"
raw="$campaign/datasets/cifar-100-python.tar.gz"
test -d "$repo/.git" -o -f "$repo/.git"
test -f "$archive" -a -f "$manifest" -a -f "$raw"
python3 - "$manifest" "$archive" "$raw" "$repo" <<'PY'
import hashlib,json,sys,os,subprocess,tarfile,shutil
mf,archive,raw,repo=sys.argv[1:]
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
m=json.load(open(mf))
assert sha(mf)=='2a2d116375e34214542be3849ca54a558b6a90a4cff742aae33d217920b3f7c9'
assert m['source_commit']=='ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3'
assert os.path.getsize(archive)==m['archive_bytes']
assert sha(archive)==m['archive_sha256']
assert os.path.getsize(raw)==m['official_raw_source']['bytes']
assert sha(raw)==m['official_raw_source']['sha256']
streams=m['streams']
assert len(streams)==11
roots=[os.path.join(repo,s['folder']) for s in streams]
present=[os.path.isfile(os.path.join(root,'manifest.json')) for root in roots]
if not all(present):
 assert not any(present),'partial pre-existing dataset set; refusing to overlay'
 data_root=os.path.join(repo,'research_data')
 assert not os.path.lexists(data_root) or not os.listdir(data_root),'research_data exists and is not empty'
 with tarfile.open(archive,'r:gz') as tf:
  members=tf.getmembers()
  assert members
  for member in members:
   parts=member.name.split('/')
   assert not member.name.startswith('/') and '..' not in parts and parts[0]=='research_data',member.name
   assert not (member.issym() or member.islnk()),member.name
  listed={{x for x in tf.getnames() if x.endswith('/manifest.json')}}
  assert listed=={{s['folder']+'/manifest.json' for s in streams}}
 subprocess.run(['tar','--no-same-owner','-xzf',archive,'-C',repo],check=True)
raw_dest=os.path.join(repo,'data/raw/cifar-100-python.tar.gz')
os.makedirs(os.path.dirname(raw_dest),exist_ok=True)
if os.path.exists(raw_dest):
 assert sha(raw_dest)==m['official_raw_source']['sha256'],'existing raw archive differs; refusing overwrite'
else:
 with open(raw,'rb') as src,open(raw_dest,'xb') as dst:shutil.copyfileobj(src,dst,4*1024*1024)
for s in streams:
 root=os.path.join(repo,s['folder'])
 assert os.path.isfile(os.path.join(root,'manifest.json')),root
 assert sha(os.path.join(root,'manifest.json'))==s['manifest_sha256'],root
 assert sha(os.path.join(root,'validation_receipt.json'))==s['validation_receipt_sha256'],root
 d=json.load(open(os.path.join(root,'manifest.json')))
 assert d['manifest_id']==s['manifest_id'],root
print('VERIFIED_DATASET_SET streams=11 archive_sha256='+m['archive_sha256'])
PY
'''


def credential(label):
    for line in INVENTORY.read_text().splitlines():
        if line.startswith('| ' + label + ' |'):
            cells = [part.strip() for part in line.strip('|').split('|')]
            return cells[1].split(';')[0].strip(), re.search(r'password\s+([^;|]+)', cells[3], re.I).group(1).strip()
    raise RuntimeError('authorized host credentials unavailable in local inventory')


def run_password_host(label, address, user, password, script):
    gateway = paramiko.SSHClient()
    gateway.load_system_host_keys()
    gateway.set_missing_host_key_policy(paramiko.RejectPolicy())
    gateway.connect('100.93.38.91', username='anurag', key_filename='/home/anurag-basistha/.ssh/id_ed25519',
                    timeout=20, allow_agent=True, look_for_keys=False)
    channel = gateway.get_transport().open_channel('direct-tcpip', (address, 22), ('127.0.0.1', 0), timeout=20)
    host = paramiko.SSHClient()
    host.load_system_host_keys()
    host.set_missing_host_key_policy(paramiko.RejectPolicy())
    host.connect(address, username=user, password=password, sock=channel, timeout=30,
                 allow_agent=False, look_for_keys=False)
    _, out, err = host.exec_command('bash -lc ' + shlex.quote(script), timeout=1800)
    output = out.read().decode(errors='replace')
    error = err.read().decode(errors='replace')
    status = out.channel.recv_exit_status()
    host.close()
    gateway.close()
    if status:
        raise RuntimeError(f'{label} dataset verification failed: {error[-2000:]}')
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', choices=HOSTS, required=True)
    args = parser.parse_args()
    mode, label, projects, repo = HOSTS[args.host]
    script = remote_script(projects, repo)
    if mode == 'key':
        result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20', args.host,
                                 'bash -lc ' + shlex.quote(script)], text=True, capture_output=True, timeout=1800)
        if result.returncode:
            raise RuntimeError(f'{args.host} dataset verification failed: {result.stderr[-2000:]}')
        print(result.stdout.strip())
    else:
        address, password = credential(label)
        user = 'anurag' if args.host == 'iiitd' else 'rl-group4'
        print(run_password_host(label, address, user, password, script).strip())


if __name__ == '__main__':
    main()
