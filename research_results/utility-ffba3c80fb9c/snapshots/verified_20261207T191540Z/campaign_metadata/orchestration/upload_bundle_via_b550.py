#!/usr/bin/env python3
"""Transfer the verified source bundle through B550 to password-auth hosts."""
import argparse
import hashlib
import re
import shlex
import sys
from pathlib import Path

import paramiko

ROOT = Path('/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c')
BUNDLE = ROOT / 'orchestration/source.bundle'
INVENTORY = Path('/home/anurag-basistha/machines.md')
TARGETS = {
    'iiitd': ('Additional GPU server', 'anurag', '/home/anurag/Projects'),
    'h100': ('H100 server (gpu2)', 'rl-group4', '/home/rl-group4/Projects'),
}
CAMPAIGN_NAME = 'FedQCL_Utility_ffba3c80fb9c'


def inventory_password(label):
    for line in INVENTORY.read_text().splitlines():
        if line.startswith('| ' + label + ' |'):
            cells = [part.strip() for part in line.strip('|').split('|')]
            match = re.search(r'password\s+([^;|]+)', cells[3], re.I)
            if match:
                return cells[1].split(';')[0].strip(), match.group(1).strip()
    raise RuntimeError('authorized credentials not found in local inventory')


def exists(sftp, path):
    try:
        sftp.stat(path)
        return True
    except OSError:
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', choices=TARGETS, required=True)
    args = parser.parse_args()
    label, username, projects = TARGETS[args.host]
    address, password = inventory_password(label)
    campaign = f'{projects}/{CAMPAIGN_NAME}'
    target_dir = f'{campaign}/source'
    final_path = f'{target_dir}/source.bundle'
    partial_path = final_path + '.partial'
    if not BUNDLE.is_file():
        raise RuntimeError('verified local source bundle is missing')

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
    host.connect(address, username=username, password=password, sock=channel,
                 timeout=30, allow_agent=False, look_for_keys=False)
    sftp = host.open_sftp()
    if exists(sftp, campaign):
        raise RuntimeError('campaign staging path already exists; refusing overwrite')
    sftp.mkdir(campaign)
    sftp.mkdir(target_dir)
    size = BUNDLE.stat().st_size
    print(f'HOST_CONNECTED {args.host} {address}; staging {size} bytes', flush=True)
    last = [0]

    def progress(transferred, total):
        if transferred == total or transferred - last[0] >= 128 * 1024 * 1024:
            print(f'TRANSFER {transferred}/{total}', flush=True)
            last[0] = transferred

    sftp.put(str(BUNDLE), partial_path, callback=progress, confirm=True)
    if sftp.stat(partial_path).st_size != size:
        raise RuntimeError('remote bundle size mismatch')
    cmd = 'sha256sum ' + shlex.quote(partial_path)
    _, stdout, stderr = host.exec_command(cmd, timeout=180)
    remote_hash = stdout.read().decode().split()[0]
    remote_error = stderr.read().decode(errors='replace').strip()
    digest = hashlib.sha256()
    with BUNDLE.open('rb') as source:
        for block in iter(lambda: source.read(4 * 1024 * 1024), b''):
            digest.update(block)
    local_hash = digest.hexdigest()
    if remote_error or remote_hash != local_hash:
        raise RuntimeError('remote bundle checksum mismatch')
    sftp.rename(partial_path, final_path)
    print(f'VERIFIED {args.host} sha256={local_hash} bytes={size}', flush=True)
    sftp.close()
    host.close()
    gateway.close()


if __name__ == '__main__':
    main()
