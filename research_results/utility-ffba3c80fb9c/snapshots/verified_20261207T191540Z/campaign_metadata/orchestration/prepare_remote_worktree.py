#!/usr/bin/env python3
"""Fetch the campaign bundle into an isolated worktree without changing checkouts."""
import argparse
import re
import shlex
import subprocess
from pathlib import Path

import paramiko

INVENTORY = Path('/home/anurag-basistha/machines.md')
COMMIT = 'ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3'
REF = 'refs/heads/codex/utility-campaign-audit-20261128'
REMOTE_REF = 'refs/remotes/codex-sync/utility-ffba3c80fb9c'
CAMPAIGN_NAME = 'FedQCL_Utility_ffba3c80fb9c'
HOSTS = {
    'b550': ('key', None, '/home/anurag/Projects/FedQCL_Task',
             '/home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c',
             '/home/anurag/Projects/' + CAMPAIGN_NAME + '/source/source.bundle',
             '65ced6195777d824c77f3c26152b066ef5f47f18'),
    'mtech': ('key', None, '/home/anurag24092/Projects/FedQCL_Task',
              '/home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c',
              '/home/anurag24092/Projects/' + CAMPAIGN_NAME + '/source/source.bundle',
              '856e82d24ee838485af4e2819113b30468d6ccb2'),
    'v100': ('key', None, '/home/anurag24092/Projects/FedQCL_Task',
             '/home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c',
             '/home/anurag24092/Projects/' + CAMPAIGN_NAME + '/source/source.bundle',
             '856e82d24ee838485af4e2819113b30468d6ccb2'),
    'iiitd': ('password', 'Additional GPU server', '/home/anurag/Projects/FedQCL_Task',
              '/home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c',
              '/home/anurag/Projects/' + CAMPAIGN_NAME + '/source/source.bundle',
              '856e82d24ee838485af4e2819113b30468d6ccb2'),
    'h100': ('password', 'H100 server (gpu2)', '/home/rl-group4/Projects/FedQCL_Task',
             '/home/rl-group4/Projects/FedQCL_Task-utility-ffba3c80fb9c',
             '/home/rl-group4/Projects/' + CAMPAIGN_NAME + '/source/source.bundle',
             '856e82d24ee838485af4e2819113b30468d6ccb2'),
}


def password_for(label):
    for line in INVENTORY.read_text().splitlines():
        if line.startswith('| ' + label + ' |'):
            cells = [part.strip() for part in line.strip('|').split('|')]
            match = re.search(r'password\s+([^;|]+)', cells[3], re.I)
            if match:
                return match.group(1).strip()
    raise RuntimeError('authorized host credentials not found in local inventory')


def remote_script(repo, target, bundle, baseline):
    q = shlex.quote
    return f'''set -euo pipefail
export GIT_OPTIONAL_LOCKS=0
repo={q(repo)}
target={q(target)}
bundle={q(bundle)}
ref={q(REF)}
remote_ref={q(REMOTE_REF)}
expected={q(baseline)}
commit={q(COMMIT)}
if [[ ! -d "$repo/.git" && ! -f "$repo/.git" ]]; then exit 41; fi
test -f "$bundle"
before_head=$(git -C "$repo" rev-parse HEAD)
test "$before_head" = "$expected"
before_status=$(git -C "$repo" status --porcelain=v1 --untracked-files=all)
if test -e "$target"; then
  test "$(git -C "$target" rev-parse HEAD)" = "$commit"
  test -z "$(git -C "$target" status --porcelain=v1 --untracked-files=all)"
  printf 'ALREADY_VERIFIED %s\\n' "$commit"
else
  git -C "$repo" bundle verify "$bundle"
  test "$(git bundle list-heads "$bundle" | awk '$2=="{REF}"{{print $1}}')" = "$commit"
  if git -C "$repo" show-ref --verify --quiet "$remote_ref"; then
    test "$(git -C "$repo" rev-parse "$remote_ref")" = "$commit"
  else
    git -C "$repo" fetch --no-tags "$bundle" "$ref:$remote_ref"
  fi
  test "$(git -C "$repo" rev-parse "$remote_ref")" = "$commit"
  git -C "$repo" worktree add --detach "$target" "$remote_ref"
  test "$(git -C "$target" rev-parse HEAD)" = "$commit"
  test -z "$(git -C "$target" status --porcelain=v1 --untracked-files=all)"
  printf 'WORKTREE_CREATED %s\\n' "$target"
fi
after_head=$(git -C "$repo" rev-parse HEAD)
after_status=$(git -C "$repo" status --porcelain=v1 --untracked-files=all)
test "$after_head" = "$before_head"
test "$after_status" = "$before_status"
printf 'ORIGINAL_CHECKOUT_PRESERVED head=%s\\n' "$after_head"
'''


def run_password_host(alias, label, script):
    line = next(x for x in INVENTORY.read_text().splitlines() if x.startswith('| ' + label + ' |'))
    cells = [part.strip() for part in line.strip('|').split('|')]
    address = cells[1].split(';')[0].strip()
    username = 'anurag' if alias == 'iiitd' else 'rl-group4'
    gateway = paramiko.SSHClient()
    gateway.load_system_host_keys()
    gateway.set_missing_host_key_policy(paramiko.RejectPolicy())
    gateway.connect('100.93.38.91', username='anurag',
                    key_filename='/home/anurag-basistha/.ssh/id_ed25519',
                    timeout=20, allow_agent=True, look_for_keys=False)
    channel = gateway.get_transport().open_channel(
        'direct-tcpip', (address, 22), ('127.0.0.1', 0), timeout=20)
    host = paramiko.SSHClient()
    host.load_system_host_keys()
    host.set_missing_host_key_policy(paramiko.RejectPolicy())
    host.connect(address, username=username, password=password_for(label), sock=channel,
                 timeout=30, allow_agent=False, look_for_keys=False)
    _, stdout, stderr = host.exec_command('bash -lc ' + shlex.quote(script), timeout=3600)
    output = stdout.read().decode(errors='replace')
    error = stderr.read().decode(errors='replace')
    status = stdout.channel.recv_exit_status()
    host.close()
    gateway.close()
    if status:
        raise RuntimeError(f'{alias} worktree preparation failed: {error[-2000:]}')
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', choices=HOSTS, required=True)
    args = parser.parse_args()
    mode, label, repo, target, bundle, baseline = HOSTS[args.host]
    script = remote_script(repo, target, bundle, baseline)
    if mode == 'key':
        result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20',
                                 args.host, 'bash -lc ' + shlex.quote(script)], text=True,
                                capture_output=True, timeout=3600)
        if result.returncode:
            raise RuntimeError(f'{args.host} worktree preparation failed: {result.stderr[-2000:]}')
        print(result.stdout.strip())
    else:
        print(run_password_host(args.host, label, script).strip())


if __name__ == '__main__':
    main()
