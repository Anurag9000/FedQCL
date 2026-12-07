#!/usr/bin/env python3
"""Relay the already-staged full source bundle from B550 to both V100 hosts."""
import hashlib
import shlex
import subprocess
from pathlib import Path

ROOT = Path('/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c')
BUNDLE = ROOT / 'orchestration/source.bundle'
SIZE = 5160114550
SHA256 = '31c445f6b4ddf0ac8ca26f39e9241022c0cc351acd025a5ef520a2c2a8578423'
CAMPAIGN = 'FedQCL_Utility_ffba3c80fb9c'
HOSTS = [
    ('MtechDEServer1', 'anurag24092', '192.168.3.30'),
    ('V100-server', 'anurag24092', '192.168.2.252'),
]


def local_hash():
    digest = hashlib.sha256()
    with BUNDLE.open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    if BUNDLE.stat().st_size != SIZE or local_hash() != SHA256:
        raise SystemExit('local source bundle size/hash mismatch')
    rows = '\n'.join(f'{name}|{user}|{host}' for name, user, host in HOSTS)
    script = f'''set -euo pipefail
src=/home/anurag/Projects/{CAMPAIGN}/source/source.bundle
test "$(stat -c %s "$src")" = {SIZE}
test "$(sha256sum "$src" | cut -d' ' -f1)" = {SHA256}
while IFS='|' read -r label user host; do
  campaign="/home/$user/Projects/{CAMPAIGN}"
  target="$campaign/source/source.bundle"
  if ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15 "$user@$host" "test -f '$target'" </dev/null 2>/dev/null; then
    remote_hash=$(ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15 "$user@$host" "sha256sum '$target'" </dev/null | cut -d' ' -f1)
    test "$remote_hash" = {SHA256}
    printf 'VERIFIED_EXISTING %s %s\\n' "$label" "$remote_hash"
    continue
  fi
  if ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15 "$user@$host" "test -e '$target.partial'" </dev/null 2>/dev/null; then
    printf 'PARTIAL_EXISTS %s\\n' "$label" >&2
    exit 42
  fi
  ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15 "$user@$host" "mkdir -p '$campaign/source'" </dev/null
  scp -B -p -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15 "$src" "$user@$host:$target.partial" </dev/null
  remote_hash=$(ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15 "$user@$host" "sha256sum '$target.partial'" </dev/null | cut -d' ' -f1)
  test "$remote_hash" = {SHA256}
  ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes "$user@$host" "mv '$target.partial' '$target'" </dev/null
  printf 'VERIFIED %s %s\\n' "$label" "$remote_hash"
done <<'HOSTLIST'
{rows}
HOSTLIST
'''
    result = subprocess.run(
        ['ssh', '-A', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20', 'b550',
         'bash -lc ' + shlex.quote(script)],
        text=True, capture_output=True, timeout=6 * 3600)
    if result.returncode:
        raise SystemExit(f'B550 relay failed: {result.stderr[-3000:]}')
    print(result.stdout.strip())


if __name__ == '__main__':
    main()
