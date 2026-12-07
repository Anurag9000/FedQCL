#!/usr/bin/env python3
"""Copy prepared utility datasets to password-auth hosts through B550."""
import argparse
import hashlib
import re
import shlex
from pathlib import Path

import paramiko

ROOT = Path('/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c')
INVENTORY = Path('/home/anurag-basistha/machines.md')
CAMPAIGN_NAME = 'FedQCL_Utility_ffba3c80fb9c'
FILES = {
    'datasets.tar.gz': ROOT / 'datasets/utility_datasets_ffba3c80fb9c.tar.gz',
    'datasets.tar.manifest.json': ROOT / 'datasets/utility_datasets_ffba3c80fb9c.tar.manifest.json',
    'cifar-100-python.tar.gz': ROOT / 'datasets/cifar-100-python.tar.gz',
}
TARGETS = {
    'mtech': ('MtechDEServer1', 'anurag24092', '/home/anurag24092/Projects'),
    'v100': ('V100-server', 'anurag24092', '/home/anurag24092/Projects'),
    'iiitd': ('Additional GPU server', 'anurag', '/home/anurag/Projects'),
    'h100': ('H100 server (gpu2)', 'rl-group4', '/home/rl-group4/Projects'),
}


def credentials(label):
    for line in INVENTORY.read_text().splitlines():
        if line.startswith('| ' + label + ' |'):
            cells = [part.strip() for part in line.strip('|').split('|')]
            match = re.search(r'password\s+([^;|]+)', cells[3], re.I)
            if match:
                return cells[1].split(';')[0].strip(), match.group(1).strip()
    raise RuntimeError('authorized host credentials unavailable in local inventory')


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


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
    address, password = credentials(label)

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
    base = f'{projects}/{CAMPAIGN_NAME}/datasets'
    if not exists(sftp, base):
        sftp.mkdir(base)

    for name, source in FILES.items():
        if not source.is_file():
            raise RuntimeError(f'local dataset artifact missing: {name}')
        final = f'{base}/{name}'
        partial = final + '.partial'
        expected = sha256(source)
        if exists(sftp, final):
            _, out, err = host.exec_command('sha256sum ' + shlex.quote(final), timeout=60)
            actual = out.read().decode().split()[0]
            if err.read().decode(errors='replace').strip() or actual != expected:
                raise RuntimeError(f'existing remote dataset checksum differs: {name}')
            print(f'VERIFIED_EXISTING {args.host} {name} sha256={expected}', flush=True)
            continue
        if exists(sftp, partial):
            raise RuntimeError(f'remote partial exists; refusing overwrite: {name}')
        size = source.stat().st_size
        print(f'TRANSFER_START {args.host} {name} bytes={size}', flush=True)
        last = [0]

        def progress(transferred, total):
            if transferred == total or transferred - last[0] >= 128 * 1024 * 1024:
                print(f'TRANSFER {args.host} {name} {transferred}/{total}', flush=True)
                last[0] = transferred

        sftp.put(str(source), partial, callback=progress, confirm=True)
        if sftp.stat(partial).st_size != size:
            raise RuntimeError(f'remote size mismatch: {name}')
        _, out, err = host.exec_command('sha256sum ' + shlex.quote(partial), timeout=180)
        actual = out.read().decode().split()[0]
        if err.read().decode(errors='replace').strip() or actual != expected:
            raise RuntimeError(f'remote checksum mismatch: {name}')
        sftp.rename(partial, final)
        print(f'VERIFIED {args.host} {name} bytes={size} sha256={expected}', flush=True)

    sftp.close()
    host.close()
    gateway.close()


if __name__ == '__main__':
    main()
