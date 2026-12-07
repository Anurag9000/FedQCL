#!/usr/bin/env python3
"""Persistent campaign coordinator with exact allowlist for the approved Mtech audit correction."""
import hashlib
import json
import shlex
import sys
from pathlib import Path

CAMPAIGN = Path('/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c')
sys.path.insert(0, str(CAMPAIGN / 'orchestration'))
import fleet_supervisor as f

correction = json.loads((CAMPAIGN / 'orchestration/corrections/utility_overhead_guard_scaled_20261207.json').read_text())
assert hashlib.sha256(Path(correction['patch_path']).read_bytes()).hexdigest() == correction['patch_sha256']
original_runtime = f.runtime_record
original_make_attempt_files = f.make_attempt_files


def correction_aware_runtime(alias, client, cfg):
    if alias != 'mtech':
        return original_runtime(alias, client, cfg)
    head = f.remote_exec(client, 'git -C ' + shlex.quote(cfg['repo']) + ' rev-parse HEAD')
    dirty = f.remote_exec(client, 'git -C ' + shlex.quote(cfg['repo']) + ' status --porcelain=v1 --untracked-files=all')
    file_hash = f.remote_exec(client, 'sha256sum ' + shlex.quote(cfg['repo'] + '/system/flcore/sync/utility.py')).split()[0]
    if head != f.COMMIT or dirty != 'M system/flcore/sync/utility.py' or file_hash != correction['remote_utility_sha256']:
        raise RuntimeError('Mtech source differs from the single approved audit-only correction')
    report = json.loads((CAMPAIGN / 'inventory/remote_runtime_mtech_correction_20261207.json').read_text())
    if report.get('source_commit') != f.COMMIT or report.get('patch_sha256') != correction['patch_sha256'] or report.get('dirty_files') != [{'path': 'system/flcore/sync/utility.py', 'sha256': file_hash}]:
        raise RuntimeError('Mtech correction runtime fingerprint evidence is missing or inconsistent')
    return report['fingerprint']


def correction_tagged_attempt(*args, **kwargs):
    meta, launch = original_make_attempt_files(*args, **kwargs)
    meta['source_correction'] = {
        'id': correction['correction_id'],
        'patch_sha256': correction['patch_sha256'],
        'file': 'system/flcore/sync/utility.py',
        'remote_file_sha256': correction['remote_utility_sha256'],
        'scope': 'audit-only utility telemetry ceiling',
    }
    (f.ATTEMPTS / meta['attempt_id'] / 'attempt.json').write_text(json.dumps(meta, indent=2, sort_keys=True) + '\n')
    return meta, launch


f.runtime_record = correction_aware_runtime
f.make_attempt_files = correction_tagged_attempt
# Current explicit admission settings: fill Mtech to physical availability; retain the later user floors elsewhere.
f.MTECH_MIN_FREE_MIB = 0
f.V100_MIN_FREE_MIB = 6144
f.L40_MIN_FREE_MIB = 10240
# The user explicitly prohibited any new FedQCL work on H100.
f.DISABLED_DISPATCH_HOSTS = {'h100'}
f.main()
