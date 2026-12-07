#!/usr/bin/env python3
"""Relay the verified utility dataset package from B550 to both V100 hosts."""
import hashlib
import shlex
import subprocess
from pathlib import Path

ROOT = Path('/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c')
FILES = [
    ('datasets.tar.gz', ROOT / 'datasets/utility_datasets_ffba3c80fb9c.tar.gz',
     2773981647, '7af467f82c5fd4fe97cdfca486581c6c5ff50d4b05e97f5ea6d31f7c36f0e4b4'),
    ('datasets.tar.manifest.json', ROOT / 'datasets/utility_datasets_ffba3c80fb9c.tar.manifest.json',
     5092, '2a2d116375e34214542be3849ca54a558b6a90a4cff742aae33d217920b3f7c9'),
    ('cifar-100-python.tar.gz', ROOT / 'datasets/cifar-100-python.tar.gz',
     169001437, '85cd44d02ba6437773c5bbd22e183051d648de2e7d6b014e1ef29b855ba677a7'),
]
HOSTS = [
    ('MtechDEServer1', 'anurag24092', '192.168.3.30'),
    ('V100-server', 'anurag24092', '192.168.2.252'),
]
CAMPAIGN = 'FedQCL_Utility_ffba3c80fb9c'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def main():
    for _, path, size, digest in FILES:
        if path.stat().st_size != size or sha(path) != digest:
            raise SystemExit(f'local dataset checksum mismatch: {path.name}')
    hosts = '\n'.join(f'{name}|{user}|{address}' for name, user, address in HOSTS)
    transfer_rows = '\n'.join(f'{name}|{size}|{digest}' for name, _, size, digest in FILES)
    script = f'''set -euo pipefail
campaign="/home/anurag/Projects/{CAMPAIGN}"
test -f "$campaign/source/source.bundle"
while IFS='|' read -r name size digest; do
  file="$campaign/datasets/$name"
  test "$(stat -c %s "$file")" = "$size"
  test "$(sha256sum "$file" | cut -d' ' -f1)" = "$digest"
done <<'FILELIST'
{transfer_rows}
FILELIST
while IFS='|' read -r label user host; do
  campaign="/home/$user/Projects/{CAMPAIGN}"
  test -d "$campaign/source"
  ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes "$user@$host" "mkdir -p '$campaign/datasets'" </dev/null
  while IFS='|' read -r name size digest; do
    src="/home/anurag/Projects/{CAMPAIGN}/datasets/$name"
    target="$campaign/datasets/$name"
    if ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes "$user@$host" "test -f '$target'" </dev/null 2>/dev/null; then
      remote_hash=$(ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes "$user@$host" "sha256sum '$target'" </dev/null | cut -d' ' -f1)
      test "$remote_hash" = "$digest"
      printf 'VERIFIED_EXISTING %s %s %s\\n' "$label" "$name" "$remote_hash"
      continue
    fi
    if ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes "$user@$host" "test -e '$target.partial'" </dev/null 2>/dev/null; then
      printf 'PARTIAL_EXISTS %s %s\\n' "$label" "$name" >&2
      exit 42
    fi
    scp -B -p -o BatchMode=yes -o StrictHostKeyChecking=yes "$src" "$user@$host:$target.partial" </dev/null
    remote_hash=$(ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes "$user@$host" "sha256sum '$target.partial'" </dev/null | cut -d' ' -f1)
    test "$remote_hash" = "$digest"
    ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes "$user@$host" "mv '$target.partial' '$target'" </dev/null
    printf 'VERIFIED %s %s %s\\n' "$label" "$name" "$remote_hash"
  done <<'FILELIST'
{transfer_rows}
FILELIST
done <<'HOSTLIST'
{hosts}
HOSTLIST
'''
    result = subprocess.run(
        ['ssh', '-A', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20', 'b550',
         'bash -lc ' + shlex.quote(script)], text=True, capture_output=True, timeout=6 * 3600)
    if result.returncode:
        raise SystemExit(f'B550 dataset relay failed: {result.stderr[-3000:]}')
    print(result.stdout.strip())


if __name__ == '__main__':
    main()
