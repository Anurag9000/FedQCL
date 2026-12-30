#!/usr/bin/env python3
"""Durable supervisor for the four-suite incremental FCL campaign.

The SQLite ledger lives on Kakarot and is the sole claim authority. Work is
launched through persistent tmux sessions on the authorized GPU hosts. Kakarot
and B550 are control-only inventory targets and are never dispatch targets.
This program never starts a model, data, test, smoke, or analysis process on
either control host.
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import fcntl
import hashlib
import json
import os
import shlex
import sqlite3
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from incremental_fleet_ledger import (  # noqa: E402
    claim_job, import_campaign, initialize, record_gpu_snapshot,
    record_host_snapshot, record_progress_snapshot, release_gate, set_suite_host, status,
    suite_data_host_attestation, suite_host_authorized, update_attempt,
)
from incremental_fleet_worker import (  # noqa: E402
    ORCHESTRATION_ONLY_FILES, canonical_job_sha256,
)
from build_incremental_campaign import implementation_hash  # noqa: E402
from jsonl_io import read_jsonl  # noqa: E402
from run_campaign import campaign_runtime_compatible  # noqa: E402

DB = Path.home() / ".local/state/fedqcl/incremental-fcl/fleet.sqlite3"
GB = 1_000_000_000
GIB = 1024 ** 3
MIN_DISK_HEADROOM = 10 * GIB
V100_MIN_DISK_HEADROOM = 8 * GIB
HEALTH_POLL_SECONDS = 300
ACTIVE_POLL_SECONDS = 20
STALE_HEARTBEAT_SECONDS = 600
STALE_PROGRESS_SECONDS = 1800
MIN_LAUNCH_SPACING_SECONDS = 60
SSH_CONNECT_TIMEOUT_SECONDS = 30
MAX_ATTEMPTS_PER_STATUS_BATCH = 3

LEDGERS = {
    "task_il": "experiments/signal_operator_tick_2938_m123.jsonl.gz",
    "class_il": "experiments/class_incremental_signal_operator_2938_m123.jsonl.gz",
    "domain_permuted": "experiments/domain_permuted_cifar100_signal_operator_2938_m123.jsonl.gz",
    "domain_rotated": "experiments/domain_rotated_cifar100_signal_operator_2938_m123.jsonl.gz",
}


@dataclass(frozen=True)
class Host:
    key: str
    ssh_argv: tuple[str, ...]
    root: str
    python: str
    floors: tuple[int, ...]


HOSTS = {
    "mtech": Host("mtech", ("mtech",), "/home/anurag24092/Projects/FedQCL_Task",
                  "/home/anurag24092/.venvs/fedqcl-sync-py312/bin/python", (0,)),
    "v100": Host("v100", ("v100",), "/home/anurag24092/Projects/FedQCL_Task",
                 "/home/anurag24092/.venvs/fedqcl-sync-py312/bin/python", (0,)),
    "l40": Host("l40", ("iiitd",), "/home/anurag/Projects/FedQCL_Task",
                "/home/anurag/.venvs/fedqcl-taskil-py312/bin/python", (15 * GB,)),
    # Use the configured alias so SSH can reuse its persistent, approved
    # ProxyJump connection instead of opening a fresh B550 authentication path
    # for every inventory/progress command.
    "h100": Host("h100", ("h100",),
                 "/home/rl-group4/Projects/FedQCL_Task",
                 "/home/rl-group4/.venvs/fedqcl-sync-py312/bin/python",
                 (0, 0)),
}

# User-directed permanent withdrawal: do not contact or inventory L40 for this
# campaign, and never dispatch, resume, reconcile, or manage work there.
DISABLED_EXECUTION_HOSTS = frozenset({"l40"})
# Preserve H100 GPU 0 for the user's other projects. Do not query, reconcile,
# launch, resume, stop, or otherwise manage work on that device.
DISABLED_EXECUTION_DEVICES = frozenset({("h100", 0)})
DEVICE_INVENTORY_INDICES = {"h100": (1,)}
# Admission uses only the user's configured current-free-VRAM floor. Historical
# OOM evidence remains attached to attempts for diagnosis, but it does not add
# a hidden global or per-retry floor. In particular, Mtech's configured floor
# is 0 bytes and V100 has no configured VRAM floor; V100's CPU ceiling is
# enforced separately. H100 GPU 1's configured floor is 0 bytes.
OOM_CALIBRATED_FLOORS_BYTES: dict[str, int] = {}


def inventory_host_keys() -> tuple[str, ...]:
    """Return only hosts the user has not withdrawn from campaign activity."""
    return tuple(key for key in HOSTS if key not in DISABLED_EXECUTION_HOSTS)


@dataclass(frozen=True)
class ControlHost:
    key: str
    ssh_argv: tuple[str, ...]
    resource_root: str


# These hosts are included in health and workload inventory, but deliberately
# remain outside HOSTS so scheduler code can never assign experiments to them.
CONTROL_HOSTS = {
    "kakarot": ControlHost("kakarot", (), str(ROOT)),
    "b550": ControlHost("b550", ("b550",), "/home/anurag"),
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def ssh_environment(host: Host) -> dict[str, str]:
    env = os.environ.copy()
    if host.key in {"mtech", "v100", "l40", "h100"}:
        helper = Path.home() / ".local/libexec/fedqcl-ssh-askpass"
        if not helper.is_file() or not os.access(helper, os.X_OK):
            raise RuntimeError("approved local SSH askpass helper is unavailable")
        env.update({"DISPLAY": ":0", "SSH_ASKPASS": str(helper),
                    "SSH_ASKPASS_REQUIRE": "force",
                    "FEDQCL_AUTH_HOST": host.key})
    return env


def ssh(host: Host, remote: str, *, timeout: float = 60, check: bool = True,
        input_text: str | None = None) -> str:
    if host.key in {"mtech", "v100", "l40", "h100"}:
        options = ["-o", "PreferredAuthentications=password,keyboard-interactive",
                   "-o", "PubkeyAuthentication=yes", "-o", "BatchMode=no",
                   "-o", "NumberOfPasswordPrompts=1"]
    else:
        options = ["-o", "BatchMode=yes"]
    command = ["ssh", *options, "-o", f"ConnectTimeout={SSH_CONNECT_TIMEOUT_SECONDS}",
               *host.ssh_argv, remote]
    result = subprocess.run(command, input=input_text, text=True, capture_output=True, timeout=timeout,
                            env=ssh_environment(host))
    if check and result.returncode:
        raise RuntimeError(f"{host.key} SSH command failed ({result.returncode}): {result.stderr[-1200:]}")
    if result.returncode and not check:
        return ""
    return result.stdout


REMOTE_INVENTORY = r'''python3 - "$@" <<'PY'
import csv, hashlib, json, os, shutil, subprocess
from pathlib import Path
argv=__import__('sys').argv
root=Path(argv[1])
py=Path(argv[2])
selected_indices={int(x) for x in argv[3].split(',') if x} if len(argv)>3 else set()
device_args=['-i', ','.join(str(x) for x in sorted(selected_indices))] if selected_indices else []
def run(args):
    try:
        p=subprocess.run(args, universal_newlines=True, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, timeout=20)
        return p.stdout.strip() if p.returncode == 0 else None
    except Exception:
        return None
def csv_rows(text):
    return [row for row in csv.reader(text.splitlines()) if row]
gpus=[]
raw=run(['nvidia-smi',*device_args,'--query-gpu=index,uuid,name,memory.free','--format=csv,noheader,nounits'])
proc_mem={}
proc_raw=run(['nvidia-smi',*device_args,'--query-compute-apps=gpu_uuid,pid,used_memory','--format=csv,noheader,nounits'])
if proc_raw:
    for row in csv_rows(proc_raw):
        if len(row)>=3:
            try: proc_mem.setdefault(row[0].strip(), []).append({'pid':int(row[1]),'used_mib':int(row[2])})
            except ValueError: pass
if raw:
    for row in csv_rows(raw):
        if len(row)>=4:
            i=int(row[0])
            gpus.append({'index':i,'uuid':row[1].strip(),'name':row[2].strip(),
                         'free_mib':int(row[3]),'process_memory':proc_mem.get(row[1].strip(),[])})
mem={}
for line in Path('/proc/meminfo').read_text().splitlines():
    k,v=line.split(':',1); mem[k]=int(v.split()[0])*1024
sv=os.statvfs(root)
sessions=(run(['tmux','list-sessions','-F','#{session_name}']) or '') if not selected_indices else ''
try: commit=run(['git','-C',str(root),'rev-parse','HEAD'])
except Exception: commit=None
worker_pids=[]
campaign_processes=[]
for d in Path('/proc').iterdir():
    if not d.name.isdigit(): continue
    try: argv=(d/'cmdline').read_bytes().split(bytes([0]))
    except Exception: continue
    args=[x.decode(errors='ignore') for x in argv if x]
    cmd=' '.join(args)[:500]
    first=Path(args[0]).name if args else ''
    # A tmux server retains its original command line, including the worker
    # command used to create a session. Count only a Python process whose own
    # argv names the worker; otherwise completed sessions look live forever.
    if first.startswith('python') and any(Path(arg).name=='incremental_fleet_worker.py' for arg in args):
        if selected_indices and '--gpu-id' in args:
            try:
                if int(args[args.index('--gpu-id')+1]) not in selected_indices: continue
            except (ValueError, IndexError): continue
        worker_pids.append({'pid':int(d.name),'cmd':cmd})
        campaign_processes.append({'pid':int(d.name),'kind':'worker','cmd':cmd})
    elif ('incremental_fleet_coordinator' in cmd and
          ('scripts.incremental_fleet_coordinator' in cmd or
           Path(args[0]).name=='incremental_fleet_coordinator.py')):
        campaign_processes.append({'pid':int(d.name),'kind':'coordinator','cmd':cmd})
worker_path=root/'scripts'/'incremental_fleet_worker.py'
worker_sha256=None
if worker_path.is_file():
    h=hashlib.sha256()
    with worker_path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    worker_sha256=h.hexdigest()
python={}
try:
    code='import importlib.metadata as m, json, sys; installed={d.metadata.get("Name","").lower():d.version for d in m.distributions()}; names=("torch","torchvision","numpy","pillow"); out={n:installed.get(n) for n in names}; print(json.dumps({"python":sys.version.split()[0],"executable":sys.executable,"packages":out},sort_keys=True))'
    p=subprocess.run([str(py),'-c',code],cwd=root,universal_newlines=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    python={'returncode':p.returncode,'runtime':json.loads(p.stdout.strip()) if p.returncode==0 else None,'stderr':p.stderr[-1000:]}
except Exception as e: python={'error':repr(e)}
result={'host':__import__('socket').gethostname(),'root_exists':root.is_dir(),'commit':commit,
        'tmux':shutil.which('tmux'),'sessions':[x for x in sessions.splitlines() if x.startswith('fcl_')],
        'workers':worker_pids,'gpus':gpus,
        'campaign_processes':campaign_processes,
        'worker_sha256':worker_sha256,
        'ram_total_bytes':mem.get('MemTotal',0),'ram_available_bytes':mem.get('MemAvailable',0),
        'disk_total_bytes':sv.f_blocks*sv.f_frsize,'disk_available_bytes':sv.f_bavail*sv.f_frsize,
        'python':python}
print(json.dumps(result,sort_keys=True))
PY'''


def remote_python(script: str, args: list[str]) -> str:
    return "bash -lc " + shlex.quote(script) + " _ " + " ".join(shlex.quote(x) for x in args)


def inventory(host: Host) -> dict[str, Any]:
    selected = DEVICE_INVENTORY_INDICES.get(host.key)
    args = [host.root, host.python, ",".join(str(x) for x in selected)] if selected else [host.root, host.python]
    raw = ssh(host, remote_python(REMOTE_INVENTORY, args), timeout=90)
    return json.loads(raw.strip().splitlines()[-1])


def control_inventory(host: ControlHost) -> dict[str, Any]:
    args = [host.resource_root, "/usr/bin/python3"]
    command = remote_python(REMOTE_INVENTORY, args)
    if host.key == "kakarot":
        result = subprocess.run(["bash", "-lc", command], text=True,
                                capture_output=True, timeout=90)
        if result.returncode:
            raise RuntimeError(f"local control inventory failed ({result.returncode}): "
                               f"{result.stderr[-1200:]}")
        raw = result.stdout
    else:
        try:
            result = subprocess.run(
                ["ssh", "-o", "BatchMode=yes", "-o", "PreferredAuthentications=publickey",
                 "-o", "PasswordAuthentication=no", "-o", "KbdInteractiveAuthentication=no",
                 "-o", "ConnectionAttempts=1", "-o", "ConnectTimeout=5",
                 "-o", "ServerAliveInterval=3", "-o", "ServerAliveCountMax=1",
                 *host.ssh_argv, command], text=True, capture_output=True,
                timeout=15, env=os.environ.copy())
        except subprocess.TimeoutExpired as error:
            raise RuntimeError(f"{host.key} control inventory timed out after 15 seconds") from error
        if result.returncode:
            raise RuntimeError(f"{host.key} control inventory failed ({result.returncode}): "
                               f"{result.stderr[-1200:]}")
        raw = result.stdout
    return json.loads(raw.strip().splitlines()[-1])


def suite_ledger_path(host: Host, suite: str) -> str:
    return str(Path(host.root) / LEDGERS[suite])


def host_path(host: Host, value: str) -> str:
    path = Path(value)
    try:
        relative = path.relative_to(ROOT)
    except ValueError:
        return value
    return str(Path(host.root) / relative)


def host_command(host: Host, command: list[str]) -> list[str]:
    mapped = [host_path(host, token) if isinstance(token, str) and token.startswith("/") else token
              for token in command]
    if mapped and isinstance(mapped[0], str):
        name = Path(mapped[0]).name
        if name == "python" or (name.startswith("python") and name[6:].replace(".", "").isdigit()):
            mapped[0] = host.python
    return mapped


def host_job(host: Host, job: dict[str, Any]) -> dict[str, Any]:
    """Resolve every checkout-root path in a claimed row for one worker."""
    def mapped(value: Any) -> Any:
        if isinstance(value, str) and value.startswith("/"):
            return host_path(host, value)
        if isinstance(value, list):
            return [mapped(item) for item in value]
        if isinstance(value, dict):
            return {key: mapped(item) for key, item in value.items()}
        return value

    result = mapped(job)
    result["command"] = host_command(host, result["command"])
    return result


def rebased_artifact_digests(artifacts: dict[str, str], source_host: str,
                             target_host: str) -> dict[str, str]:
    """Map verified artifact paths from their producing checkout to a consumer."""
    source_root = Path(HOSTS[source_host].root)
    target_root = Path(HOSTS[target_host].root)
    rebased: dict[str, str] = {}
    for raw, digest in artifacts.items():
        path = Path(raw)
        try:
            relative = path.relative_to(source_root)
        except ValueError as error:
            raise ValueError(f"verified dependency artifact is outside its host checkout: {raw}") from error
        rebased[str(target_root / relative)] = digest
    return rebased


def references_dependency_outputs(host: Host, job: dict[str, Any],
                                  dependency_jobs: list[dict[str, Any]]) -> bool:
    """Whether a job's command/config reads files produced by its dependencies."""
    values: list[str] = []
    def collect(value: Any) -> None:
        if isinstance(value, str):
            values.append(value)
        elif isinstance(value, list):
            for item in value:
                collect(item)
        elif isinstance(value, dict):
            for item in value.values():
                collect(item)
    collect(job.get("command", [])); collect(job.get("config", {}))
    paths = [Path(value) for value in values if value.startswith("/")]
    for dep in dependency_jobs:
        mapped = host_job(host, dep)
        artifacts = mapped.get("artifacts", [])
        if not artifacts:
            continue
        output_root = Path(artifacts[0]).parent
        if any(path == output_root or output_root in path.parents for path in paths):
            return True
    return False


def host_config_sha256(host: Host, job: dict[str, Any]) -> str:
    """Hash the config exactly as the worker sees it after host path mapping."""
    resolved = host_job(host, job)["config"]
    return hashlib.sha256(json.dumps(
        resolved, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()).hexdigest()


def expected_host_job_sha256(host: Host, suite: str, job: dict[str, Any],
                             ledger_check: dict[str, Any]) -> str:
    """Hash the validated remote representation of a host-mapped logical row."""
    suite_name = Path(LEDGERS[suite]).name
    fingerprints = ledger_check.get("suite_fingerprints", {}).get(suite_name, [])
    if len(fingerprints) > 1:
        raise RuntimeError(f"remote {suite} ledger mixes implementation fingerprints")
    resolved = host_job(host, job)
    if fingerprints:
        resolved["implementation_sha256"] = fingerprints[0]
    elif resolved.get("implementation_sha256") is not None:
        raise RuntimeError(f"remote {suite} ledger is missing its implementation fingerprint")
    else:
        resolved.pop("implementation_sha256", None)
    return hashlib.sha256(json.dumps(
        resolved, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()).hexdigest()


def carry_forward_ledger_validation(fresh: dict[str, Any],
                                    previously_validated: dict[str, Any]) -> bool:
    """Retain a ledger receipt only if checkout and worker identity are unchanged."""
    if (not previously_validated
            or fresh.get("commit") != previously_validated.get("commit")
            or fresh.get("worker_sha256") != previously_validated.get("worker_sha256")):
        return False
    for key in ("ledger_check", "ledger_current", "checkout_compatible",
                "checkout_current", "worker_current"):
        if key in previously_validated:
            fresh[key] = previously_validated[key]
    return bool(fresh.get("ledger_current") and fresh.get("checkout_compatible")
                and fresh.get("worker_current") and fresh.get("ledger_check", {}).get("valid"))


def receipt_runtime_matches(expected_runtime: str | None, observed_runtime: str,
                            source_commit: str, current_runtime: str) -> bool:
    """Bind receipts to their launch runtime or a proven compatible ancestor."""
    if expected_runtime:
        return observed_runtime == expected_runtime
    if len(observed_runtime) != 40:
        return False
    for older, newer in ((source_commit, observed_runtime), (observed_runtime, current_runtime)):
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", older, newer], cwd=ROOT,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        if result.returncode != 0:
            return False
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", source_commit, observed_runtime], cwd=ROOT, text=True
    ).splitlines()
    return not (set(changed) - ORCHESTRATION_ONLY_FILES)


def expected_priority_signature() -> tuple[int, str]:
    digest = hashlib.sha256()
    count = 0
    with (ROOT / "experiments/incremental_campaign_global_priority.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            digest.update(f"{row['id']}\t{row['global_order']}\n".encode())
            count += 1
    return count, digest.hexdigest()


def canonical_row_digest(paths: list[Path], checkout_root: Path) -> tuple[int, str]:
    """Hash source rows independent of host paths and compatible runtime fingerprints."""
    digest = hashlib.sha256()
    count = 0
    for path in paths:
        opener = __import__("gzip").open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                row = json.loads(line)
                row["command"] = list(row["command"])
                if row["command"] and isinstance(row["command"][0], str):
                    if Path(row["command"][0]).is_absolute():
                        row["command"][0] = "<PYTHON>"
                # The implementation fingerprint records the source tree used
                # when each host-local ledger was generated. Check those values
                # against compatible runtime commits separately; do not make
                # a Kakarot path-sensitive digest reject an otherwise identical
                # logical campaign on another checkout.
                if "implementation_sha256" in row:
                    row["implementation_sha256"] = "<IMPLEMENTATION>"
                encoded = json.dumps(row, sort_keys=True, separators=(",", ":"))
                encoded = encoded.replace(str(checkout_root), "<ROOT>")
                digest.update(encoded.encode("utf-8") + b"\n")
                count += 1
    return count, digest.hexdigest()


def expected_released_signature() -> tuple[int, str]:
    return canonical_row_digest([ROOT / "experiments/incremental_campaign_released.jsonl"], ROOT)


def implementation_fingerprint_report(rows: list[dict[str, Any]], expected: str) -> dict[str, Any]:
    """Count stale or mixed implementation fingerprints without changing run IDs."""
    observed: dict[str, int] = {}
    for row in rows:
        value = row.get("implementation_sha256")
        label = value if isinstance(value, str) else "<missing>"
        observed[label] = observed.get(label, 0) + 1
    return {
        "rows": len(rows),
        "expected": expected,
        "observed": observed,
        "mismatched": sum(count for value, count in observed.items() if value != expected),
    }


def implementation_hash_at_revision(revision: str) -> str:
    """Reconstruct the campaign fingerprint from the builder at a recorded revision."""
    source = subprocess.check_output(
        ["git", "show", f"{revision}:scripts/build_incremental_campaign.py"],
        cwd=ROOT, text=True,
    )
    tree = ast.parse(source)
    builder = next((node for node in tree.body
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.name == "implementation_hash"), None)
    if builder is None:
        raise RuntimeError(f"{revision} has no implementation_hash builder")
    paths = None
    for node in builder.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "paths"
                for target in node.targets):
            paths = ast.literal_eval(node.value)
            break
    if not isinstance(paths, (tuple, list)) or not all(isinstance(path, str) for path in paths):
        raise RuntimeError(f"{revision} has an unreadable implementation path list")
    files: dict[str, str] = {}
    for path in paths:
        result = subprocess.run(
            ["git", "show", f"{revision}:{path}"], cwd=ROOT,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        if result.returncode == 0:
            files[path] = hashlib.sha256(result.stdout).hexdigest()
    encoded = json.dumps(files, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(encoded).hexdigest()


def remote_ledger_check(host: Host, expected_count: int, expected_digest: str,
                        expected_released_count: int, expected_released_digest: str,
                        expected_suite_digests: dict[str, str], commit: str,
                        compatible_fingerprints: set[str]) -> dict[str, Any]:
    check = r'''python3 - "$@" <<'PY'
import gzip, hashlib, json, sys
from pathlib import Path
root=Path(sys.argv[1]); commit=sys.argv[2]; expected=sys.argv[3]; expected_released_count=int(sys.argv[4]); expected_released_digest=sys.argv[5]; expected_suites=json.loads(sys.argv[6]); allowed_fingerprints=set(json.loads(sys.argv[7]))
priority=root/'experiments/incremental_campaign_global_priority.jsonl'
digest=hashlib.sha256(); n=0; commits=set(); ids=set(); order=set()
with priority.open() as f:
 for line in f:
  x=json.loads(line); n+=1; ids.add(x['id']); order.add(x['global_order']); commits.add(x['source_commit'])
  digest.update(f"{x['id']}\t{x['global_order']}\n".encode())
suite_counts={}; suite_digests={}; suite_fingerprints={}
foreign_kakarot_paths=[]
for name in ['signal_operator_tick_2938_m123.jsonl.gz','class_incremental_signal_operator_2938_m123.jsonl.gz','domain_permuted_cifar100_signal_operator_2938_m123.jsonl.gz','domain_rotated_cifar100_signal_operator_2938_m123.jsonl.gz']:
 p=root/'experiments'/name; opener=gzip.open if p.suffix=='.gz' else open; rows=0; localids=set(); localcommits=set(); sd=hashlib.sha256()
 with opener(p,'rt') as f:
  for line in f:
   x=json.loads(line); rows+=1; localids.add(x['id']); localcommits.add(x['source_commit'])
   text=json.dumps(x,sort_keys=True)
   if '/home/anurag-basistha/Projects/Untapped/FedQCL_Task' in text:
    foreign_kakarot_paths.append({'ledger':name,'id':x['id']})
   x['command']=list(x['command'])
   if x['command'] and isinstance(x['command'][0],str) and x['command'][0].startswith('/'):
    x['command'][0]='<PYTHON>'
   fingerprint=x.get('implementation_sha256')
   suite_fingerprints.setdefault(name,set()).add(fingerprint)
   if 'implementation_sha256' in x: x['implementation_sha256']='<IMPLEMENTATION>'
   encoded=json.dumps(x,sort_keys=True,separators=(',',':')).replace(str(root),'<ROOT>')
   sd.update(encoded.encode()+b'\n')
 suite_counts[name]={'rows':rows,'ids':len(localids),'commits':sorted(localcommits)}
 suite_digests[name]=sd.hexdigest()
released_path=root/'experiments'/'incremental_campaign_released.jsonl'; rd=hashlib.sha256(); rn=0
with released_path.open() as f:
 for line in f:
  if not line.strip(): continue
  x=json.loads(line); x['command']=list(x['command'])
  if x['command'] and isinstance(x['command'][0],str) and x['command'][0].startswith('/'): x['command'][0]='<PYTHON>'
  encoded=json.dumps(x,sort_keys=True,separators=(',',':')).replace(str(root),'<ROOT>'); rd.update(encoded.encode()+b'\n'); rn+=1
fingerprints_ok=True
for name,values in suite_fingerprints.items():
 if any(value is not None and value not in allowed_fingerprints for value in values): fingerprints_ok=False
print(json.dumps({'priority_rows':n,'priority_ids':len(ids),'orders':len(order),'signature':digest.hexdigest(),'priority_commits':sorted(commits),'suite_counts':suite_counts,'suite_digests':suite_digests,'suite_fingerprints':{k:sorted((v for v in values if v is not None)) for k,values in suite_fingerprints.items()},'fingerprints_ok':fingerprints_ok,'released_rows':rn,'released_digest':rd.hexdigest(),'foreign_kakarot_paths':foreign_kakarot_paths,'expected_commit':commit,'expected_signature':expected,'expected_suite_digests':expected_suites,'expected_released_count':expected_released_count,'expected_released_digest':expected_released_digest}))
PY'''
    result = json.loads(ssh(host, remote_python(check, [host.root, commit, expected_digest,
                                                        str(expected_released_count), expected_released_digest,
                                                        json.dumps(expected_suite_digests, sort_keys=True),
                                                        json.dumps(sorted(compatible_fingerprints))]),
                            timeout=120).strip().splitlines()[-1])
    expected_names = {Path(name).name for name in LEDGERS.values()}
    result["valid"] = (
        result["priority_rows"] == expected_count
        and result["priority_ids"] == expected_count
        and result["orders"] == expected_count
        and result["signature"] == expected_digest
        # The released-gate file is coordinator control state. Host copies can
        # legitimately lag after a local gate review; workers consume the
        # immutable per-suite ledgers and the authoritative local release gate.
        # Keep the expected row count check, but do not make a stale remote
        # control snapshot block otherwise identical training jobs.
        and result["released_rows"] == expected_released_count
        and result.get("fingerprints_ok", False)
        and result["priority_commits"] == [commit]
        and not result["foreign_kakarot_paths"]
        and set(result["suite_counts"]) == expected_names
        and result["suite_digests"] == expected_suite_digests
        and all(v["rows"] == 21249 and v["ids"] == 21249 and v["commits"] == [commit]
                for v in result["suite_counts"].values())
    )
    return result


def active_attempt_rows(db: Path) -> list[dict[str, Any]]:
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(
            "SELECT a.*,j.suite,j.stage,j.kind,j.execution_status,j.state AS job_state,j.job_json "
            "FROM attempts a JOIN jobs j USING(job_id) "
            "WHERE (a.state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED',"
            "'AWAITING_VERIFICATION') OR (a.state='NEEDS_AUDIT' AND j.state='NEEDS_AUDIT')) "
            "ORDER BY a.claimed_at")]
    finally:
        conn.close()


def device_floor(host: Host, index: int) -> int:
    return host.floors[index] if index < len(host.floors) else 0


def admission_floor(host: Host, index: int) -> int:
    """Return only the user-configured free-VRAM floor for this device."""
    return device_floor(host, index)


def retry_admission_floor(host: Host, index: int, job: dict[str, Any]) -> int:
    """Retries use the same configured floor; OOM history is diagnostic only."""
    del job
    return admission_floor(host, index)


def measured_device_admission_bar(host: Host, gpu: dict[str, Any], job: dict[str, Any],
                                 campaign_pids: set[int] | None = None,
                                 observed_peak_bytes: int = 0) -> tuple[int, dict[str, Any]]:
    """Return the configured/retry floor for a fresh current-free-VRAM check.

    Per-process current use and high-water evidence are retained for diagnosis,
    but they do not raise the admission floor. The campaign policy admits from
    the fresh device-wide free-VRAM reading and configured floor only.
    """
    base = retry_admission_floor(host, gpu["index"], job)
    observed = [int(p["used_mib"]) * 1024**2 for p in gpu.get("process_memory", [])
                if isinstance(p, dict) and isinstance(p.get("used_mib"), int)
                and p["used_mib"] > 0
                and (campaign_pids is None or p.get("pid") in campaign_pids)]
    current_peak = max(observed, default=0)
    peak = max(current_peak, max(0, int(observed_peak_bytes)))
    bar = base
    return bar, {"configured_floor_bytes": device_floor(host, gpu["index"]),
                 "oom_calibrated_floor_bytes": OOM_CALIBRATED_FLOORS_BYTES.get(host.key, 0),
                 "configured_or_retry_floor_bytes": base,
                 "largest_current_live_process_vram_bytes": current_peak,
                 "largest_live_process_high_water_bytes": peak,
                 "live_worker_footprints_reserved": 0.0,
                 "live_process_reserve_bytes": 0,
                 "measured_admission_bar_bytes": bar}


def active_campaign_pids(db: Path, host_key: str) -> set[int]:
    """Return active worker and child PIDs from the durable campaign ledger."""
    conn = sqlite3.connect(db)
    try:
        rows = conn.execute("SELECT a.attempt_id,a.pid FROM attempts a WHERE a.host=? AND a.state IN "
                            "('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED','AWAITING_VERIFICATION')",
                            (host_key,)).fetchall()
        pids = {int(pid) for _, pid in rows if isinstance(pid, int) and pid > 0}
        for aid, _ in rows:
            event = conn.execute("SELECT details_json FROM events WHERE attempt_id=? AND event='RUN_PROGRESS' "
                                 "ORDER BY event_id DESC LIMIT 1", (aid,)).fetchone()
            if event:
                try:
                    child = json.loads(event[0]).get("observed", {}).get("child_pid")
                    if isinstance(child, int) and child > 0:
                        pids.add(child)
                except (TypeError, ValueError, json.JSONDecodeError):
                    pass
        return pids
    finally:
        conn.close()


def active_campaign_vram_high_water_bytes(db: Path, host_key: str, gpu: dict[str, Any],
                                         campaign_pids: set[int]) -> int:
    """Return the greatest persisted VRAM reading for currently live campaign PIDs.

    Snapshots are restricted to the current active-attempt window so a reused
    OS PID from an older attempt cannot inflate the admission bar.
    """
    if not campaign_pids:
        return 0
    conn = sqlite3.connect(db)
    try:
        active = conn.execute(
            "SELECT MIN(COALESCE(started_at,claimed_at)) FROM attempts "
            "WHERE host=? AND state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED',"
            "'AWAITING_VERIFICATION')", (host_key,)).fetchone()
        cutoff = active[0] if active else None
        if not cutoff:
            return 0
        rows = conn.execute(
            "SELECT process_memory_json FROM gpu_snapshots "
            "WHERE host=? AND device_index=? AND gpu_uuid=? AND observed_at>=? "
            "ORDER BY snapshot_id", (host_key, gpu["index"], gpu["uuid"], cutoff))
        peak_mib = 0
        for (raw,) in rows:
            try:
                processes = json.loads(raw or "[]")
            except (TypeError, ValueError, json.JSONDecodeError):
                continue
            for process in processes:
                if not isinstance(process, dict) or process.get("pid") not in campaign_pids:
                    continue
                try:
                    used_mib = int(process.get("used_mib", 0))
                except (TypeError, ValueError):
                    continue
                peak_mib = max(peak_mib, used_mib)
        return peak_mib * 1024**2
    finally:
        conn.close()


def cpu_busy_sample(host: Host) -> tuple[int, float, float]:
    script = r'''python3 - <<'PY'
import os,time,json
def sample():
 out=[]
 with open('/proc/stat') as f:
  for line in f:
   p=line.split()
   if p and p[0].startswith('cpu') and p[0][3:].isdigit():
    v=list(map(int,p[1:])); out.append((sum(v),v[3]+(v[4] if len(v)>4 else 0)))
 return out
hz=os.sysconf('SC_CLK_TCK'); a=sample(); start=time.monotonic(); time.sleep(60); b=sample(); elapsed=time.monotonic()-start
busy=sum((y[0]-x[0])-(y[1]-x[1]) for x,y in zip(a,b))/hz/elapsed
print(json.dumps({'logical_cpus':len(a),'window_seconds':elapsed,'busy_core_equivalents':busy}))
PY'''
    result = json.loads(ssh(host, "bash -lc " + shlex.quote(script), timeout=75).strip().splitlines()[-1])
    return int(result["logical_cpus"]), float(result["busy_core_equivalents"]), float(result["window_seconds"])


def attempt_paths(host: Host, attempt_id: str) -> tuple[str, str]:
    base = Path(host.root) / "research_results/.incremental_fleet/attempts" / attempt_id
    return str(base / "heartbeat.json"), str(base / "terminal_receipt.json")


def training_progress_spec(host: Host, attempt: dict[str, Any]) -> dict[str, Any] | None:
    """Resolve the run's durable round file and expected counters on its host."""
    raw = attempt.get("job_json")
    if not raw or attempt.get("kind") != "train":
        return None
    job = json.loads(raw) if isinstance(raw, str) else raw
    command = job.get("command", [])
    try:
        output = command[command.index("--sync-output") + 1]
    except (ValueError, IndexError):
        return {"error": "training command has no --sync-output path"}
    config = job.get("config", {})
    expected_rounds = config.get("rounds")
    expected_tasks = config.get("tasks")
    if not isinstance(expected_rounds, int) or expected_rounds <= 0:
        return {"error": "training config has no positive round count"}
    if not isinstance(expected_tasks, int) or expected_tasks <= 0:
        return {"error": "training config has no positive task count"}
    return {"rounds_path": str(Path(host_path(host, output)) / "rounds.jsonl"),
            "output_dir": str(Path(host_path(host, output))),
            "expected_rounds": expected_rounds, "expected_tasks": expected_tasks,
            "counterfactual_rounds": config.get("counterfactual_rounds", []),
            "rounds_per_task": (expected_rounds + expected_tasks - 1) // expected_tasks}


def attempt_progress_spec(host: Host, attempt: dict[str, Any]) -> dict[str, Any] | None:
    """Describe durable output counters for any active campaign attempt."""
    raw = attempt.get("job_json")
    if not raw:
        return None
    job = json.loads(raw) if isinstance(raw, str) else raw
    artifacts = [host_path(host, path) for path in job.get("artifacts", [])
                 if isinstance(path, str)]
    spec: dict[str, Any] = {"kind": attempt.get("kind"),
                            "artifact_paths": artifacts,
                            "expected_artifact_count": len(artifacts)}
    if attempt.get("kind") == "train":
        training = training_progress_spec(host, attempt)
        if training:
            spec.update(training)
    return spec


REMOTE_ATTEMPT_STATUS_READER = r'''python3 - "$@" <<'PY'
import json,os,stat,sys
from pathlib import Path
payload=json.loads(sys.argv[1]); ids=payload['attempt_ids']; progress_specs=payload['progress_specs']; root=Path(sys.argv[2]); result={}
def recent_jsonl_rows(path,count):
 with path.open('rb') as stream:
  stream.seek(0,2); cursor=stream.tell(); step=1024*1024; tail=b''
  while True:
   start=max(0,cursor-step); stream.seek(start)
   tail=stream.read(cursor-start)+tail
   trimmed=tail.rstrip(b'\r\n'); parts=trimmed.splitlines()
   complete=parts if start==0 else parts[1:]
   complete=[raw for raw in complete if raw.strip()]
   if len(complete)>=count or start==0:
    rows=[]
    for raw in complete[-count:]:
     try: rows.append(json.loads(raw))
     except Exception: pass
    return rows
   cursor=start; step*=2
for aid in ids:
 d=root/'research_results/.incremental_fleet/attempts'/aid
 row={'heartbeat':None,'receipt':None,'worker_log':None}
 for key,name in [('heartbeat','heartbeat.json'),('receipt','terminal_receipt.json')]:
  p=d/name
  if p.exists():
   try: row[key]=json.loads(p.read_text())
   except Exception as e: row[key]={'read_error':repr(e)}
 p=d/'worker.log'
 if p.exists(): row['worker_log_tail']=p.read_text(errors='replace')[-1500:]
 else:
  p=root/'research_results/.incremental_fleet/launches'/f'{aid}.log'
  if p.exists(): row['worker_log_tail']=p.read_text(errors='replace')[-1500:]
 spec=progress_specs.get(aid)
 if spec:
  progress={'kind':spec.get('kind'),'expected_rounds':spec.get('expected_rounds'),
            'expected_tasks':spec.get('expected_tasks'),
            'expected_artifact_count':spec.get('expected_artifact_count'),
            'artifact_count':0,'artifact_bytes':0,'output_tree_file_count':0,
            'output_tree_bytes':0,'artifact_latest_mtime_ns':None,
            'round_records':0,'last_round':None,'last_task':None,'round_file_bytes':0,
            'round_file_mtime_ns':None,'round_seconds':None,'log_bytes':None,
            'counterfactual_pending':False,'max_counterfactual_seconds':None,
            'max_counterfactual_task':None,'child_pid':None,'child_rss_bytes':None,
            'read_error':spec.get('error')}
  progress['counterfactual_rounds']=spec.get('counterfactual_rounds',[])
  progress['rounds_per_task']=spec.get('rounds_per_task')
  try:
   output_dir=spec.get('output_dir')
   if output_dir:
    for current,dirs,files in os.walk(output_dir,followlinks=False):
     dirs[:]=[name for name in dirs if not (Path(current)/name).is_symlink()]
     for name in files:
      p=Path(current)/name
      try:
       st=p.lstat()
       if stat.S_ISREG(st.st_mode):
        progress['output_tree_file_count']+=1
        progress['output_tree_bytes']+=getattr(st,'st_blocks',0)*512 or st.st_size
      except OSError:
       continue
   for name in spec.get('artifact_paths',[]):
    p=Path(name)
    if p.is_file():
     st=p.stat(); progress['artifact_count']+=1; progress['artifact_bytes']+=st.st_size
     progress['artifact_latest_mtime_ns']=max(progress['artifact_latest_mtime_ns'] or 0,st.st_mtime_ns)
  except Exception as e: progress['artifact_read_error']=repr(e)
  if spec.get('rounds_path') and not progress['read_error']:
   rounds=Path(spec['rounds_path'])
   try:
    if rounds.is_file():
     # rounds.jsonl is atomically rewritten after each round and contains one
     # zero-based record per round. Read only the tail needed for the current
     # round and (when the next round is counterfactual) the last two prior
     # scheduled counterfactual records. Large records can exceed a read chunk;
     # discard a partial first line and extend the tail until complete records
     # are available, rather than losing all history on one JSON parse error.
     last_rows=recent_jsonl_rows(rounds,1)
     if last_rows:
      last_row=last_rows[-1]
      last_round=last_row.get('round')
      if not isinstance(last_round,int) or isinstance(last_round,bool) or last_round<0:
       raise ValueError('last round record has no valid zero-based round index')
      record_count=last_round+1
     else:
      last_row=None; record_count=0
     st=rounds.stat()
     next_round=(last_round+1) if last_row else 0
     cf_schedule=set(progress.get('counterfactual_rounds') or [])
     prior_cf=sorted(r for r in cf_schedule if isinstance(r,int) and r<= (last_round if last_row else -1))[-2:]
     history_count=(last_round-prior_cf[0]+1
                    if next_round in cf_schedule and prior_cf and last_row else 1)
     history=recent_jsonl_rows(rounds,history_count)
     cf_rows=[item for item in history
              if isinstance(item.get('counterfactual_seconds'),(int,float))
              and not isinstance(item.get('counterfactual_seconds'),bool)
              and item['counterfactual_seconds']>0]
     max_cf=max(cf_rows,key=lambda item:float(item['counterfactual_seconds']),default=None)
     progress.update(counterfactual_pending=next_round in cf_schedule,
                     max_counterfactual_seconds=(float(max_cf['counterfactual_seconds']) if max_cf else None),
                     max_counterfactual_task=(max_cf.get('task') if max_cf else None))
     progress.update(round_records=record_count,
                     last_round=last_row.get('round') if last_row else None,
                     last_task=last_row.get('task') if last_row else None,
                     round_seconds=last_row.get('seconds') if last_row else None,
                     round_file_bytes=st.st_size,round_file_mtime_ns=st.st_mtime_ns)
    else:
     progress['read_error']='rounds.jsonl not created yet'
   except Exception as e: progress['read_error']=repr(e)
  heartbeat=row.get('heartbeat') or {}
  progress['log_bytes']=heartbeat.get('log_bytes')
  child_pid=heartbeat.get('child_pid')
  progress['child_pid']=child_pid
  if isinstance(child_pid,int):
   try:
    for line in Path('/proc',str(child_pid),'status').read_text().splitlines():
     if line.startswith('VmRSS:'):
      progress['child_rss_bytes']=int(line.split()[1])*1024
      break
   except Exception: pass
  row['progress']=progress
 row['session_alive']=False
 try:
  import subprocess
  s='fcl_'+aid.replace('-','')[:24]
  row['session_alive']=subprocess.run(['tmux','has-session','-t',s],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
 except Exception: pass
 result[aid]=row
print(json.dumps(result))
PY'''


def remote_attempt_status(host: Host, attempts: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    # Linux limits a single argv entry to MAX_ARG_STRLEN (commonly 128 KiB).
    # A busy device can have dozens of attempts with long artifact lists, so
    # send bounded groups rather than failing the entire host reconciliation.
    result: dict[str, dict[str, Any]] = {}
    batch: list[dict[str, Any]] = []
    batch_bytes = 0
    for row in attempts:
        spec = attempt_progress_spec(host, row)
        item = {"attempt_ids": [row["attempt_id"]],
                "progress_specs": ({row["attempt_id"]: spec} if spec is not None else {})}
        encoded = json.dumps(item, separators=(",", ":"))
        if batch and (batch_bytes + len(encoded) > 48_000
                      or len(batch) >= MAX_ATTEMPTS_PER_STATUS_BATCH):
            payload = {"attempt_ids": [value["attempt_id"] for value in batch],
                       "progress_specs": {value["attempt_id"]: value["spec"]
                                          for value in batch if value["spec"] is not None}}
            out = ssh(host, remote_python(REMOTE_ATTEMPT_STATUS_READER,
                                          [json.dumps(payload, separators=(",", ":")), host.root]),
                      timeout=90)
            result.update(json.loads(out.strip().splitlines()[-1]))
            batch = []; batch_bytes = 0
        batch.append({"attempt_id": row["attempt_id"], "spec": spec})
        batch_bytes += len(encoded)
    if batch:
        payload = {"attempt_ids": [value["attempt_id"] for value in batch],
                   "progress_specs": {value["attempt_id"]: value["spec"]
                                      for value in batch if value["spec"] is not None}}
        out = ssh(host, remote_python(REMOTE_ATTEMPT_STATUS_READER,
                                      [json.dumps(payload, separators=(",", ":")), host.root]),
                  timeout=90)
        result.update(json.loads(out.strip().splitlines()[-1]))
    return result


def preserve_job_state_while_retrying(attempt_state: str, job_state: str) -> bool:
    """Do not let a stale audited receipt undo a queued or live retry."""
    return attempt_state == "NEEDS_AUDIT" and job_state in {
        "RETRY_READY", "CLAIMED", "STARTING", "RUNNING", "AWAITING_VERIFICATION",
        "VERIFIED_COMPLETE",
    }


def recovery_barrier_required(job_states: list[str], attempt_states: list[str]) -> bool:
    """Hold fresh work until diagnosed retries have shown forward progress."""
    return (any(state in {"FAILED", "INTERRUPTED", "NEEDS_AUDIT", "RETRY_READY"}
                for state in job_states)
            or any(state in {"STALLED_SUSPECTED", "RETRY_UNPROVEN"}
                   for state in attempt_states))


def recovery_dispatch_candidates(ready: list[dict[str, Any]], host_blocked: bool) -> list[dict[str, Any]]:
    """Prioritize retries per host without idling unrelated eligible devices.

    A retry takes precedence on every host that can legally run it. A blocked
    retry or audit on another host must not prevent independent fresh work.
    """
    retries = [row for row in ready if row.get("state") == "RETRY_READY"]
    if retries:
        return retries
    return [] if host_blocked else ready


def retry_reuse_only(job: dict[str, Any]) -> bool:
    """Recognize a strict-valid output that needs a receipt-only retry."""
    if job.get("state") != "RETRY_READY":
        return False
    try:
        details = json.loads(job.get("reason") or "{}")
        evidence = details.get("evidence", {})
        return bool(
            evidence.get("reuse_output_strictly_valid") is True
            and evidence.get("receipt_valid") is False
            and evidence.get("receipt_artifact_count") == 0
            and evidence.get("expected_artifact_count", 0) > 0
        )
    except (TypeError, ValueError, json.JSONDecodeError):
        return False


def authorized_retry_device(job: dict[str, Any]) -> tuple[str, int] | None:
    """Read an explicit retry placement recorded with the retry diagnosis.

    Retries without placement evidence retain the campaign's normal placement
    behavior. A partial or malformed placement fails closed so a retry cannot
    silently move to another host or GPU.
    """
    if job.get("state") != "RETRY_READY":
        return None
    try:
        evidence = json.loads(job.get("reason") or "{}").get("evidence", {})
    except (TypeError, ValueError, json.JSONDecodeError):
        return None
    host = evidence.get("authorized_host")
    index = evidence.get("authorized_device_index")
    if host is None and index is None:
        return None
    if (not isinstance(host, str) or not host.strip()
            or not isinstance(index, int) or isinstance(index, bool) or index < 0):
        return ("", -1)
    return host, index


def receipt_only_retry_candidates(ready: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Select retries whose existing artifacts can be checked without GPU work."""
    return [row for row in ready if retry_reuse_only(row)]


def next_h100_device_index(last_index: int | None) -> int:
    """Resume H100 round-robin after a coordinator cycle or restart."""
    return 1 - last_index if last_index in (0, 1) else 0


def dispatch_host_priority(last_round_robin_host: str | None) -> tuple[str, ...]:
    """Dispatch only to hosts still authorized for this campaign."""
    del last_round_robin_host
    return ("h100", "mtech", "v100")


def retry_first_host_order(priority: tuple[str, ...], retry_hosts: set[str]) -> tuple[str, ...]:
    """Give every eligible corrected retry precedence over fresh work fleet-wide."""
    return tuple(key for key in priority if key in retry_hosts) + tuple(
        key for key in priority if key not in retry_hosts
    )


def next_poll_delay(cycle_seconds: float, result: dict[str, Any]) -> float:
    """Keep fleet poll starts at the requested cadence, including poll time."""
    ledger = result.get("ledger_status", {})
    jobs = ledger.get("jobs_by_state", {})
    attempts = ledger.get("attempts_by_state", {})
    unresolved_state = any(int(jobs.get(state, 0) or 0) > 0 for state in {
        "STARTING", "STALLED_SUSPECTED", "INTERRUPTED", "FAILED", "RETRY_READY", "NEEDS_AUDIT",
    }) or any(int(attempts.get(state, 0) or 0) > 0 for state in {
        "CLAIMED", "STARTING", "STALLED_SUSPECTED", "AWAITING_VERIFICATION",
    })
    active = bool(result.get("launched") or result.get("failures") or result.get("audit")
                  or result.get("suspected_stalls") or unresolved_state)
    interval = ACTIVE_POLL_SECONDS if active else HEALTH_POLL_SECONDS
    return max(0.0, interval - max(0.0, cycle_seconds))


def launch_spacing_remaining(last_launch_at: str | None,
                             now: dt.datetime | None = None) -> float:
    """Return the wall-clock remainder of the durable global launch cooldown."""
    if not last_launch_at:
        return 0.0
    try:
        previous = dt.datetime.fromisoformat(last_launch_at.replace("Z", "+00:00"))
        if previous.tzinfo is None:
            previous = previous.replace(tzinfo=dt.timezone.utc)
        current = now or dt.datetime.now(dt.timezone.utc)
        if current.tzinfo is None:
            current = current.replace(tzinfo=dt.timezone.utc)
        elapsed = (current - previous).total_seconds()
    except (TypeError, ValueError):
        # An unreadable timestamp must not accidentally shorten the interval.
        return float(MIN_LAUNCH_SPACING_SECONDS)
    return max(0.0, float(MIN_LAUNCH_SPACING_SECONDS) - elapsed)


def stall_progress_threshold(progress: dict[str, Any],
                             peer_round_seconds: list[float] | tuple[float, ...] = (),
                             peer_counterfactuals: list[tuple[float, int | None]] | tuple[tuple[float, int | None], ...] = (),
                             suite_peer_round_seconds: list[float] | tuple[float, ...] = ()) -> float:
    """Allow measured long rounds to finish before flagging absent round output.

    Gradient-based signals can spend many minutes producing reports for all
    clients before the next durable round record is written. The fixed
    threshold classified those healthy rounds as stalled. Use the longest
    completed round from the same suite/signal in this host reconciliation,
    which also provides a reference to attempts without a first round yet.
    """
    own = progress.get("round_seconds")
    measured = [float(value) for value in peer_round_seconds
                if isinstance(value, (int, float)) and not isinstance(value, bool)
                and value > 0]
    if isinstance(own, (int, float)) and not isinstance(own, bool) and own > 0:
        measured.append(float(own))
    reference = max(measured, default=0.0)
    threshold = max(float(STALE_PROGRESS_SECONDS), 2.0 * reference)
    if progress.get("counterfactual_pending"):
        suite_rounds = [float(value) for value in suite_peer_round_seconds
                        if isinstance(value, (int, float)) and not isinstance(value, bool)
                        and value > 0]
        if suite_rounds:
            # A pending counterfactual may be the first expensive operation for
            # its signal, so same-signal history can be too short to estimate
            # its duration. Use the slowest measured round in the same suite as
            # a conservative baseline, with the same 2x grace used elsewhere.
            threshold = max(threshold, 2.0 * max(suite_rounds))
        cf_profiles = list(peer_counterfactuals)
        own_cf = progress.get("max_counterfactual_seconds")
        own_task = progress.get("max_counterfactual_task")
        if isinstance(own_cf, (int, float)) and not isinstance(own_cf, bool) and own_cf > 0:
            cf_profiles.append((float(own_cf), own_task if isinstance(own_task, int) else None))
        next_round = progress.get("last_round")
        rounds_per_task = progress.get("rounds_per_task")
        tasks = progress.get("expected_tasks")
        next_task = (min((int(next_round) + 1) // int(rounds_per_task), int(tasks) - 1)
                     if isinstance(next_round, int) and isinstance(rounds_per_task, int)
                     and rounds_per_task > 0 and isinstance(tasks, int) and tasks > 0 else None)
        for seconds, reference_task in cf_profiles:
            task_scale = 1.0
            if (next_task is not None and isinstance(reference_task, int)
                    and reference_task >= 0):
                task_scale = (next_task + 1) / (reference_task + 1)
            threshold = max(threshold, 2.0 * float(seconds) * task_scale)
    return threshold


def active_slow_round(progress_status: dict[str, Any] | None,
                      progress: dict[str, Any] | None,
                      heartbeat_age: float | None, session_alive: bool,
                      threshold_seconds: float) -> bool:
    """Whether a suspected run has evidence of a live child inside a long round."""
    if progress_status is None or progress is None or heartbeat_age is None:
        return False
    rss = progress.get("child_rss_bytes")
    return (session_alive is True
            and 0 <= heartbeat_age <= STALE_HEARTBEAT_SECONDS
            and isinstance(rss, int) and not isinstance(rss, bool) and rss > 0
            and progress_status.get("no_progress_seconds", float("inf")) <= threshold_seconds)


def progress_event_observed(progress: dict[str, Any]) -> dict[str, Any]:
    """Select progress fields persisted for stall and active-resource accounting."""
    fields = (
        "round_records", "last_round", "last_task", "log_bytes",
        "artifact_count", "artifact_bytes", "artifact_latest_mtime_ns",
        "output_tree_file_count", "output_tree_bytes",
        "round_file_bytes", "round_file_mtime_ns", "round_seconds",
        "child_pid", "child_rss_bytes",
    )
    return {key: progress.get(key) for key in fields}


def round_robin_indices(count: int, start_index: int = 0) -> list[int]:
    """Return one fair device scan, beginning immediately after the last winner."""
    if count <= 0:
        return []
    start = start_index % count
    return [(start + offset) % count for offset in range(count)]


def remote_artifacts_match(host: Host, expected: dict[str, str]) -> dict[str, Any]:
    verifier = r'''python3 - "$@" <<'PY'
import hashlib,json,sys
from pathlib import Path
expected=json.loads(sys.argv[1]); observed={}; errors=[]
for name,want in expected.items():
 p=Path(name)
 if not p.is_file(): errors.append({'path':name,'error':'missing or not a regular file'}); continue
 h=hashlib.sha256()
 try:
  with p.open('rb') as f:
   for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
  observed[name]=h.hexdigest()
 except Exception as e: errors.append({'path':name,'error':repr(e)})
print(json.dumps({'observed':observed,'errors':errors,'matches':not errors and observed==expected},sort_keys=True))
PY'''
    raw = ssh(host, remote_python(verifier, [json.dumps(expected, sort_keys=True)]), timeout=300)
    return json.loads(raw.strip().splitlines()[-1])


def dependencies_match(db: Path, attempt: dict[str, Any], receipt: dict[str, Any]) -> bool:
    dependencies = json.loads(attempt["job_json"]).get("dependencies", [])
    observed = receipt.get("dependency_artifacts_sha256")
    if not isinstance(observed, dict) or set(observed) != set(dependencies):
        return False
    conn = sqlite3.connect(db)
    try:
        for job_id in dependencies:
            row = conn.execute(
                """SELECT j.state,a.artifacts_json,a.host FROM jobs AS j
                   JOIN attempts AS a ON a.job_id=j.job_id
                   WHERE j.job_id=? AND a.state='VERIFIED_COMPLETE'
                   ORDER BY a.attempt_no DESC LIMIT 1""",
                (job_id,),
            ).fetchone()
            if row is None or row[0] != "VERIFIED_COMPLETE" or not row[1]:
                return False
            try:
                artifacts = rebased_artifact_digests(json.loads(row[1]), row[2], attempt["host"])
            except (KeyError, TypeError, ValueError):
                return False
            if not isinstance(observed.get(job_id), dict) or observed[job_id] != artifacts:
                return False
    finally:
        conn.close()
    return True


def persist_local_campaign_state(db: Path, state: dict[str, Any]) -> None:
    path = db.with_name("supervisor_state.json")
    tmp = path.with_name(path.name + f".tmp-{os.getpid()}")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)


def remote_launch(host: Host, suite: str, job_id: str, attempt_id: str,
                  gpu_index: int | None, campaign_source_commit: str,
                  runtime_commit: str, expected_job_sha256: str,
                  dependency_manifest_json: str | None = None,
                  dependency_manifest_sha256: str | None = None,
                  reuse_only: bool = False,
                  resume_checkpoint: bool = False) -> tuple[str, int | None]:
    ledger = suite_ledger_path(host, suite)
    session = "fcl_" + attempt_id.replace("-", "")[:24]
    launch_log = str(Path(host.root) / "research_results/.incremental_fleet/launches" /
                     f"{attempt_id}.log")
    command = [host.python, "scripts/incremental_fleet_worker.py", "--ledger", ledger,
               "--job-id", job_id, "--attempt-id", attempt_id,
               "--campaign-source-commit", campaign_source_commit,
               "--runtime-commit", runtime_commit,
               "--expected-job-sha256", expected_job_sha256]
    manifest_path = None
    manifest_input = None
    if dependency_manifest_json is not None:
        if not dependency_manifest_sha256:
            raise ValueError("secondary-host launch lacks a dependency manifest digest")
        manifest_path = str(Path(host.root) / "research_results/.incremental_fleet/dependency_manifests" /
                            f"{attempt_id}.json")
        command += ["--dependency-manifest", manifest_path,
                    "--dependency-manifest-sha256", dependency_manifest_sha256]
        manifest_tmp = manifest_path + ".tmp"
        manifest_setup = ("umask 077 && "
                          f"mkdir -p {shlex.quote(str(Path(manifest_path).parent))} && "
                          f"test ! -e {shlex.quote(manifest_path)} && "
                          f"cat > {shlex.quote(manifest_tmp)} && "
                          f"mv {shlex.quote(manifest_tmp)} {shlex.quote(manifest_path)} && ")
        manifest_input = dependency_manifest_json
    else:
        manifest_setup = ""
    if gpu_index is not None:
        command += ["--gpu-id", str(gpu_index)]
    if reuse_only:
        command.append("--reuse-only")
    if resume_checkpoint:
        command.append("--resume-checkpoint")
    # Preserve Python/bootstrap failures too. The worker creates its own
    # attempt directory only after validating the row, revision, and
    # dependencies, so redirecting solely to worker.log loses precisely the
    # failures that happen before those checks complete.
    wrapper = "exec " + shlex.join(command) + " >> " + shlex.quote(launch_log) + " 2>&1"
    remote = (manifest_setup + f"mkdir -p {shlex.quote(str(Path(launch_log).parent))} && "
              f"cd {shlex.quote(host.root)} && tmux new-session -d -s {shlex.quote(session)} -- "
              + "bash -lc " + shlex.quote(wrapper))
    # Dependency manifests can contain the complete artifact receipt set for
    # an entire diagnostic fan-in.  A 30-second SSH deadline caused a V100
    # launch to be recorded as failed while the remote command was still
    # transferring the manifest.  Keep this bounded, but allow the approved
    # routed connection enough time to finish setup before reconciling the
    # detached tmux worker.
    ssh(host, remote, timeout=120, input_text=manifest_input)
    pane = ssh(host, f"tmux display-message -p -t {shlex.quote(session)} '#{{pane_pid}}'",
               timeout=15, check=False).strip()
    pid = int(pane) if pane.isdigit() else None
    return session, pid


class Coordinator:
    def __init__(self, db: Path, *, execute: bool, once: bool):
        self.db = db
        self.execute = execute
        self.once = once
        self.runtime_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        # Re-importing an existing campaign is an invariant check: the ledger
        # module rejects any changed row, dependency, configuration, or order.
        # This prevents a local JSONL edit after initial import from becoming
        # the coordinator's new expectation silently.
        import_campaign(self.db, [ROOT / path for path in LEDGERS.values()],
                        ROOT / "experiments/incremental_campaign_global_priority.jsonl")
        self.source_commit = status(self.db)["source_commit"]
        if not self.source_commit:
            raise RuntimeError("fleet database has no pinned campaign source revision")
        self.worker_sha256 = hashlib.sha256((ROOT / "scripts/incremental_fleet_worker.py").read_bytes()).hexdigest()
        self.compatible_fingerprints: set[str] = set()
        self.ledger_validation_cache: dict[str, tuple[tuple[Any, ...], float, dict[str, Any]]] = {}
        self.suite_hosts: dict[str, str] = {}
        self.host_inventories: dict[str, dict[str, Any]] = {}
        self.control_inventories: dict[str, dict[str, Any]] = {}
        self.cpu_sample: tuple[float, int, float] | None = None
        self.cpu_sample_window: float | None = None
        self.cpu_sample_error: str | None = None
        self.last_cycle: dict[str, Any] = {}
        self.last_launch_at: str | None = self.latest_launch_timestamp()

    def latest_launch_timestamp(self) -> str | None:
        conn = sqlite3.connect(self.db)
        try:
            row = conn.execute(
                "SELECT claimed_at,process_start FROM attempts ORDER BY claimed_at DESC LIMIT 1"
            ).fetchone()
            if not row:
                return None
            # process_start is written immediately after the persistent remote
            # launcher accepts the session; claimed_at is the crash-safe fallback.
            return row[1] or row[0]
        finally:
            conn.close()

    def wait_for_launch_spacing(self) -> None:
        while True:
            remaining = launch_spacing_remaining(self.last_launch_at)
            if remaining <= 0:
                return
            time.sleep(remaining)

    def verify_database(self) -> None:
        info = status(self.db)
        if info["source_commit"] != self.source_commit:
            raise RuntimeError("fleet DB source revision differs; re-import current ledgers before any launch")
        if info["total_jobs"] != 84996:
            raise RuntimeError(f"unexpected campaign row count: {info['total_jobs']}")
        current_impl = implementation_hash()
        conn = sqlite3.connect(self.db)
        try:
            attempts = conn.execute("SELECT environment_json FROM attempts").fetchall()
        finally:
            conn.close()
        runtime_revisions = set()
        for (raw_environment,) in attempts:
            try:
                revision = json.loads(raw_environment or "{}").get("runtime_commit")
            except (TypeError, ValueError):
                revision = None
            if (isinstance(revision, str) and len(revision) == 40
                    and campaign_runtime_compatible(self.source_commit, revision)
                    and campaign_runtime_compatible(revision, self.runtime_commit)):
                runtime_revisions.add(revision)
        compatible_fingerprints = {current_impl}
        for revision in runtime_revisions:
            compatible_fingerprints.add(implementation_hash_at_revision(revision))
        self.compatible_fingerprints = compatible_fingerprints
        for suite in ("class_il", "domain_permuted", "domain_rotated"):
            path = ROOT / LEDGERS[suite]
            rows = read_jsonl(path)
            report = implementation_fingerprint_report(rows, current_impl)
            observed = set(report["observed"])
            if (not report["rows"] or len(observed) != 1
                    or "<missing>" in observed or not observed.issubset(compatible_fingerprints)):
                raise RuntimeError(
                    f"{suite} implementation fingerprint is stale or mixed: "
                    f"observed={report['observed']}, compatible={sorted(compatible_fingerprints)}"
                )

    def refresh_fleet(self) -> dict[str, Any]:
        expected_count, expected_signature = expected_priority_signature()
        if expected_count != 84996:
            raise RuntimeError(f"local global priority ledger has {expected_count} rows")
        expected_suite_digests = {}
        expected_released_count, expected_released_digest = expected_released_signature()
        if expected_released_count != 828:
            raise RuntimeError(f"local released ledger has {expected_released_count} rows")
        for suite, relative in LEDGERS.items():
            count, digest = canonical_row_digest([ROOT / relative], ROOT)
            if count != 21249:
                raise RuntimeError(f"local {suite} source ledger has {count} rows")
            expected_suite_digests[Path(relative).name] = digest
        results: dict[str, Any] = {}
        for key in inventory_host_keys():
            host = HOSTS[key]
            if key == "v100" and (self.cpu_sample is None or time.monotonic() - self.cpu_sample[0] > 300):
                try:
                    cores, busy, window = cpu_busy_sample(host)
                    self.cpu_sample = (time.monotonic(), cores, busy)
                    self.cpu_sample_window = window
                    self.cpu_sample_error = None
                except Exception as error:
                    self.cpu_sample_error = repr(error)
            try:
                info = inventory(host)
                cache_key = (info.get("commit"), info.get("worker_sha256"),
                             expected_count, expected_signature, expected_released_count,
                             expected_released_digest, tuple(sorted(expected_suite_digests.items())),
                             tuple(sorted(self.compatible_fingerprints)))
                cached = self.ledger_validation_cache.get(key)
                if (cached and cached[0] == cache_key
                        and time.monotonic() - cached[1] < 300):
                    ledger = cached[2]
                else:
                    ledger = remote_ledger_check(host, expected_count, expected_signature,
                                                 expected_released_count, expected_released_digest,
                                                 expected_suite_digests, self.source_commit,
                                                 self.compatible_fingerprints)
                    self.ledger_validation_cache[key] = (cache_key, time.monotonic(), ledger)
            except Exception as error:
                results[key] = {"host": key, "inventory_error": repr(error),
                                "root_exists": False, "commit": None, "gpus": [],
                                "workers": [], "sessions": [],
                                "ram_total_bytes": 0, "ram_available_bytes": 0,
                                "disk_total_bytes": 0, "disk_available_bytes": 0,
                                "python": None, "tmux": None, "worker_sha256": None,
                                "ledger_check": {"valid": False, "error": repr(error)},
                                "checkout_current": False, "ledger_current": False,
                                "worker_current": False, "device_floors_bytes": []}
                continue
            info["ledger_check"] = ledger
            info["checkout_current"] = info.get("commit") == self.runtime_commit
            info["checkout_compatible"] = bool(
                info.get("commit") and campaign_runtime_compatible(info["commit"], self.runtime_commit)
            )
            info["ledger_current"] = ledger["valid"]
            info["worker_current"] = info.get("worker_sha256") == self.worker_sha256
            floors = [admission_floor(host, gpu["index"]) for gpu in info.get("gpus", [])]
            info["device_floors_bytes"] = floors
            for gpu in info.get("gpus", []):
                i = gpu["index"]
                record_gpu_snapshot(self.db, host=key, gpu_uuid=gpu["uuid"], device_index=i,
                                    name=gpu["name"], total_bytes=0,
                                    used_bytes=0,
                                    free_bytes=gpu["free_mib"] * 1024**2,
                                    reservations_bytes=0,
                                    process_memory=gpu.get("process_memory", []),
                                    context=json.dumps({
                                        "source_commit": info.get("commit"),
                                        "configured_floor_bytes": device_floor(host, i),
                                        "effective_floor_bytes": admission_floor(host, i),
                                        "poll": "free_vram_only_admission",
                                    }))
            record_host_snapshot(self.db, host=key,
                                 total_ram_bytes=info["ram_total_bytes"],
                                 available_ram_bytes=info["ram_available_bytes"],
                                 total_disk_bytes=info["disk_total_bytes"],
                                 available_disk_bytes=info["disk_available_bytes"],
                                 cpu_capacity_cores=(self.cpu_sample[1] if key == "v100" and self.cpu_sample else None),
                                 cpu_busy_core_equivalents=(self.cpu_sample[2] if key == "v100" and self.cpu_sample else None),
                                 details={"source_commit": info.get("commit"),
                                          "python": info.get("python"),
                                          "tmux": info.get("tmux"),
                                          "workers": info.get("workers", []),
                                          "sessions": info.get("sessions", []),
                                          "cpu_sample_window_seconds": self.cpu_sample_window if key == "v100" else None,
                                          "cpu_sample_error": self.cpu_sample_error if key == "v100" else None})
            results[key] = info
        controls: dict[str, dict[str, Any]] = {}
        for key, host in CONTROL_HOSTS.items():
            try:
                info = control_inventory(host)
            except Exception as error:
                info = {"host": key, "inventory_error": repr(error), "gpus": [],
                        "workers": [], "campaign_processes": [],
                        "sessions": [], "ram_total_bytes": 0, "ram_available_bytes": 0,
                        "disk_total_bytes": 0, "disk_available_bytes": 0}
            info["control_only"] = True
            controls[key] = info
            if not info.get("inventory_error"):
                record_host_snapshot(self.db, host=key,
                                     total_ram_bytes=info["ram_total_bytes"],
                                     available_ram_bytes=info["ram_available_bytes"],
                                     total_disk_bytes=info["disk_total_bytes"],
                                     available_disk_bytes=info["disk_available_bytes"],
                                     details={"control_only": True,
                                              "source_commit": info.get("commit"),
                                              "campaign_processes": info.get("campaign_processes", []),
                                              "sessions": info.get("sessions", []),
                                              "gpus": info.get("gpus", [])})
        self.control_inventories = controls
        self.host_inventories = results
        return results

    def preflight_report(self) -> dict[str, Any]:
        fleet = self.refresh_fleet()
        report = {"campaign_source_commit": self.source_commit,
                  "runtime_commit": self.runtime_commit, "ledger": status(self.db),
                  "observed_at": utc_now(), "hosts": {}, "control_hosts": {}}
        for key, info in fleet.items():
            host = HOSTS[key]
            report["hosts"][key] = {
                "hostname": info.get("host"), "checkout_current": info["checkout_current"],
                "checkout_compatible": info.get("checkout_compatible", False),
                "ledger_current": info["ledger_current"], "worker_current": info["worker_current"],
                "worker_sha256": info.get("worker_sha256"), "ledger": info["ledger_check"],
                "tmux": info.get("tmux"), "gpus": [
                    {**gpu, "configured_floor_bytes": device_floor(host, gpu["index"]),
                     "floor_bytes": admission_floor(host, gpu["index"]),
                     "floor_met_now": gpu["free_mib"] * 1024**2 >= admission_floor(host, gpu["index"])}
                    for gpu in info.get("gpus", [])],
                "ram_available_bytes": info.get("ram_available_bytes", 0),
                "disk_available_bytes": info.get("disk_available_bytes", 0),
                "v100_cpu": ({"logical_cpus": self.cpu_sample[1],
                              "busy_core_equivalents": self.cpu_sample[2],
                              "window_seconds": self.cpu_sample_window}
                             if key == "v100" and self.cpu_sample else
                             ({"error": self.cpu_sample_error} if key == "v100" else None)),
                "python": info.get("python"), "active_workers": info.get("workers", []),
                "sessions": info.get("sessions", []),
                "inventory_error": info.get("inventory_error"),
            }
        for key, info in self.control_inventories.items():
            report["control_hosts"][key] = {
                "control_only": True, "hostname": info.get("host"),
                "commit": info.get("commit"), "campaign_processes": info.get("campaign_processes", []),
                "sessions": info.get("sessions", []), "gpus": info.get("gpus", []),
                "ram_available_bytes": info.get("ram_available_bytes", 0),
                "disk_available_bytes": info.get("disk_available_bytes", 0),
                "inventory_error": info.get("inventory_error"),
            }
        return report

    def assign_suites(self) -> None:
        # Keep every suite's datasets and dependency artifacts on one host.
        # L40 is withdrawn from this campaign; place any unassigned rotated
        # domain suite on H100 without querying L40.
        current = sqlite3.connect(self.db)
        try:
            for suite in LEDGERS:
                row = current.execute("SELECT value FROM campaign_meta WHERE key=?",
                                      (f"suite_host:{suite}",)).fetchone()
                if row:
                    self.suite_hosts[suite] = row[0]
        finally:
            current.close()
        if self.suite_hosts:
            missing = set(LEDGERS) - set(self.suite_hosts)
            if missing:
                raise RuntimeError(f"partial suite-host placement needs reconciliation: {sorted(missing)}")
            return
        placement = {"task_il": "mtech", "class_il": "v100",
                     "domain_permuted": "h100",
                     "domain_rotated": "h100"}
        for suite, host in placement.items():
            set_suite_host(self.db, suite, host)
        self.suite_hosts = placement

    def host_is_dispatchable(self, key: str) -> bool:
        info = self.host_inventories[key]
        return bool(info.get("checkout_compatible") and info.get("ledger_current") and info.get("worker_current")
                    and info.get("tmux") and info.get("root_exists"))

    def active_host_reservations(self, key: str) -> tuple[int, int]:
        conn = sqlite3.connect(self.db)
        try:
            rows = conn.execute("SELECT a.attempt_id, a.state, a.environment_json, j.suite, j.kind "
                                "FROM attempts a JOIN jobs j ON j.job_id=a.job_id "
                                "WHERE a.host=? AND a.state IN "
                                "('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED','AWAITING_VERIFICATION')",
                                (key,)).fetchall()
            ram = disk = 0
            for attempt_id, state, raw, suite, kind in rows:
                env = json.loads(raw)
                # available_ram_bytes already reflects each live process's
                # current RSS. Reserve only the estimated growth from its
                # latest fresh RSS to the per-job RAM estimate; subtracting
                # the full estimate again double-counts resident memory and
                # can strand otherwise admissible capacity.
                ram_reserve = int(env.get("reserved_ram_bytes", 0))
                if state == "RUNNING" and ram_reserve:
                    progress = conn.execute(
                        "SELECT observed_at, details_json FROM events "
                        "WHERE attempt_id=? AND event='RUN_PROGRESS' ORDER BY event_id DESC LIMIT 1",
                        (attempt_id,)).fetchone()
                    if progress:
                        observed_at, details_raw = progress
                        try:
                            observed_time = dt.datetime.fromisoformat(observed_at)
                            age = (dt.datetime.now(dt.timezone.utc) - observed_time).total_seconds()
                            details = json.loads(details_raw)
                            rss = int(details.get("observed", {}).get("child_rss_bytes", 0))
                            if 0 <= age <= STALE_HEARTBEAT_SECONDS and rss > 0:
                                ram_reserve = max(0, ram_reserve - rss)
                        except (TypeError, ValueError, json.JSONDecodeError):
                            pass
                ram += ram_reserve
                disk_reserve = int(env.get("reserved_disk_bytes", 0))
                if suite == "class_il" and kind == "train" and not env.get("reuse_only"):
                    disk_reserve = min(disk_reserve, 3 * GIB // 2)
                # statvfs already reflects bytes written by a live run. Reserve
                # only the unused portion of its disk allowance, using the
                # latest fresh artifact-size measurement just as RAM accounting
                # uses the latest RSS measurement. Keep the full allowance if
                # progress is missing or stale.
                if state in ("RUNNING", "STALLED_SUSPECTED", "AWAITING_VERIFICATION") and disk_reserve:
                    progress = conn.execute(
                        "SELECT observed_at, details_json FROM events "
                        "WHERE attempt_id=? AND event='RUN_PROGRESS' ORDER BY event_id DESC LIMIT 1",
                        (attempt_id,)).fetchone()
                    if progress:
                        observed_at, details_raw = progress
                        try:
                            observed_time = dt.datetime.fromisoformat(observed_at)
                            age = (dt.datetime.now(dt.timezone.utc) - observed_time).total_seconds()
                            details = json.loads(details_raw)
                            observed = details.get("observed", {})
                            # The configured artifact list omits evolving large
                            # files such as checkpoint.pt. statvfs already
                            # includes the whole output tree, so subtract its
                            # measured allocated bytes, not only the smaller
                            # finalized-artifact subset.
                            measured_tree = observed.get("output_tree_bytes")
                            if not isinstance(measured_tree, int) or measured_tree < 0:
                                measured_tree = observed.get("artifact_bytes", 0)
                            artifact_bytes = int(measured_tree)
                            if 0 <= age <= STALE_HEARTBEAT_SECONDS and artifact_bytes >= 0:
                                disk_reserve = max(0, disk_reserve - artifact_bytes)
                        except (TypeError, ValueError, json.JSONDecodeError):
                            pass
                disk += disk_reserve
            return ram, disk
        finally:
            conn.close()

    @staticmethod
    def resource_estimate(job: dict[str, Any]) -> tuple[int, int]:
        # Twelve strictly verified V100 class-IL outputs measured 655-947 MiB.
        # A 1.5 GiB allowance leaves at least ~58% above that observed maximum.
        # Seven strictly verified V100 Task-IL output trees measured up to
        # 1,015,306,709 bytes. A 1.25 GiB allowance leaves about 32% headroom.
        if job["kind"] in ("analysis", "validate"):
            disk = GIB
        elif job.get("suite") == "class_il" and job["kind"] == "train":
            disk = 3 * GIB // 2
        elif job.get("suite") == "task_il" and job["kind"] == "train":
            disk = 5 * GIB // 4
        else:
            disk = 2 * GIB
        if job["kind"] in ("generate", "validate", "analysis"):
            ram = 2 * GIB
        elif retry_reuse_only(job):
            # Receipt-only retries do not claim host RAM admission or reserve
            # forecast memory. The worker fails closed if artifacts are no
            # longer strict-valid and will never start training.
            ram = 0
        else:
            ram = 4 * GIB
        return ram, disk

    def reserve_disk_ram_ok(self, key: str, job: dict[str, Any]) -> tuple[bool, str]:
        info = self.host_inventories[key]
        _, disk_estimate = self.resource_estimate(job)
        _, disk_reserved = self.active_host_reservations(key)
        disk_headroom = V100_MIN_DISK_HEADROOM if key == "v100" else MIN_DISK_HEADROOM
        if info["disk_available_bytes"] - disk_reserved < disk_headroom + disk_estimate:
            return False, "disk headroom below mandatory reserve plus attempt estimate"
        return True, (f"disk headroom passes with {disk_headroom} byte floor; "
                      "RAM admission disabled by user instruction; monitor for OOM")

    def latest_v100_cpu_ok(self) -> tuple[bool, dict[str, Any]]:
        now = time.monotonic()
        if self.cpu_sample and now - self.cpu_sample[0] <= 300:
            _, cores, busy = self.cpu_sample
            return busy <= cores / 2, {"logical_cpus": cores, "busy_core_equivalents": busy,
                                      "sample_age_seconds": now - self.cpu_sample[0]}
        try:
            cores, busy, window = cpu_busy_sample(HOSTS["v100"])
        except Exception as error:
            self.cpu_sample_error = repr(error)
            return False, {"error": self.cpu_sample_error}
        self.cpu_sample = (time.monotonic(), cores, busy)
        self.cpu_sample_window = window
        self.cpu_sample_error = None
        return busy <= cores / 2, {"logical_cpus": cores, "busy_core_equivalents": busy,
                                  "window_seconds": window}

    def verified_dependency_manifest(self, host: Host,
                                     job: dict[str, Any]) -> dict[str, Any] | None:
        """Build a host-path-mapped manifest from authoritative verified receipts.

        A suite's current primary host may still lack artifacts from jobs that
        completed on another host before placement changed. Use central receipts
        whenever any dependency was produced elsewhere; this avoids treating a
        valid cross-host dependency as missing and avoids copying large files
        merely to re-prove the already accepted artifact digests. When all
        dependencies were produced on this host, the worker continues to
        revalidate their local files directly.
        """
        conn = sqlite3.connect(self.db)
        conn.row_factory = sqlite3.Row
        entries: dict[str, Any] = {}
        try:
            dependency_hosts: set[str] = set()
            for dep_id in job.get("dependencies", []):
                attempt = conn.execute(
                    "SELECT host FROM attempts WHERE job_id=? AND state='VERIFIED_COMPLETE' "
                    "ORDER BY attempt_no DESC LIMIT 1", (dep_id,)).fetchone()
                if attempt is None:
                    raise ValueError(f"dependency {dep_id} lacks an authoritative verified artifact receipt")
                dependency_hosts.add(attempt["host"])
            if not dependency_hosts or dependency_hosts == {host.key}:
                return None
            for dep_id in job.get("dependencies", []):
                dep_row = conn.execute("SELECT job_json,source_commit FROM jobs WHERE job_id=?",
                                       (dep_id,)).fetchone()
                attempt = conn.execute(
                    "SELECT attempt_id,host,artifacts_json,state FROM attempts "
                    "WHERE job_id=? AND state='VERIFIED_COMPLETE' ORDER BY attempt_no DESC LIMIT 1",
                    (dep_id,)).fetchone()
                if dep_row is None or attempt is None or not attempt["artifacts_json"]:
                    raise ValueError(f"dependency {dep_id} lacks an authoritative verified artifact receipt")
                source_host = attempt["host"]
                if source_host not in HOSTS:
                    raise ValueError(f"dependency {dep_id} was produced on an unknown host {source_host}")
                source_artifacts = json.loads(attempt["artifacts_json"])
                if not isinstance(source_artifacts, dict) or not source_artifacts:
                    raise ValueError(f"dependency {dep_id} has an empty artifact receipt")
                mapped_job = host_job(host, json.loads(dep_row["job_json"]))
                ledger_check = self.host_inventories[host.key].get("ledger_check", {})
                suite_name = Path(LEDGERS[job["suite"]]).name
                fingerprints = ledger_check.get("suite_fingerprints", {}).get(suite_name, [])
                if len(fingerprints) > 1:
                    raise ValueError(f"remote {job['suite']} ledger has mixed implementation fingerprints")
                if fingerprints:
                    mapped_job["implementation_sha256"] = fingerprints[0]
                mapped_artifacts = rebased_artifact_digests(source_artifacts, source_host, host.key)
                if set(mapped_artifacts) != set(mapped_job.get("artifacts", [])):
                    raise ValueError(f"dependency {dep_id} artifact paths do not map to the secondary host")
                entries[dep_id] = {
                    "source_attempt_id": attempt["attempt_id"],
                    "source_host": source_host,
                    "job_sha256": canonical_job_sha256(mapped_job),
                    "artifact_sha256": mapped_artifacts,
                }
        finally:
            conn.close()
        return {"schema": 1, "job_id": job["job_id"],
                "source_commit": self.source_commit, "dependencies": entries}

    def launch(self, host_key: str, job: dict[str, Any], gpu: dict[str, Any] | None) -> None:
        if gpu is not None and (host_key, int(gpu["index"])) in DISABLED_EXECUTION_DEVICES:
            self.last_cycle.setdefault("blocked", []).append({
                "job_id": job["job_id"], "host": host_key,
                "gpu_uuid": gpu.get("uuid"),
                "reason": "device excluded to protect unrelated user workloads"})
            return False
        # Launches are serialized fleet-wide. Refresh device memory after the
        # wait so admission is based only on current free VRAM at dispatch.
        self.wait_for_launch_spacing()
        host = HOSTS[host_key]
        if gpu:
            try:
                fresh = inventory(host)
            except Exception as error:
                self.last_cycle.setdefault("warnings", []).append({
                    "host": host_key, "inventory_error_before_launch": repr(error)})
                return False
            previous = self.host_inventories.get(host_key, {})
            if not carry_forward_ledger_validation(fresh, previous):
                self.last_cycle.setdefault("blocked", []).append({
                    "job_id": job["job_id"], "host": host_key,
                    "reason": "host identity changed or ledger validation is unavailable"})
                return False
            self.host_inventories[host_key] = fresh
            gpu = next((item for item in fresh.get("gpus", [])
                        if item["index"] == gpu["index"] and item["uuid"] == gpu["uuid"]), None)
            if gpu is None:
                self.last_cycle.setdefault("blocked", []).append({
                    "job_id": job["job_id"], "host": host_key,
                    "reason": "assigned GPU absent from fresh inventory"})
                return False
            live_campaign_pids = active_campaign_pids(self.db, host_key)
            live_peak_bytes = active_campaign_vram_high_water_bytes(
                self.db, host_key, gpu, live_campaign_pids)
            floor, admission_evidence = measured_device_admission_bar(
                host, gpu, job, live_campaign_pids, live_peak_bytes)
            admission_evidence["campaign_pids"] = sorted(live_campaign_pids)
            gpu["admission_bar"] = admission_evidence
            free_now = int(gpu["free_mib"]) * 1024**2
            if free_now <= floor:
                self.last_cycle.setdefault("blocked", []).append({
                    "job_id": job["job_id"], "host": host_key, "gpu_uuid": gpu["uuid"],
                    "reason": "current free VRAM does not clear measured live-worker admission bar",
                    "free_bytes": free_now, "floor_bytes": floor,
                    "admission_evidence": admission_evidence})
                return False
        good, resource_reason = self.reserve_disk_ram_ok(host_key, job)
        if not good:
            self.last_cycle.setdefault("blocked", []).append({"job_id": job["job_id"],
                "host": host_key, "reason": resource_reason})
            return
        if host_key == "v100":
            cpu_ok, cpu = self.latest_v100_cpu_ok()
            if not cpu_ok:
                self.last_cycle.setdefault("blocked", []).append({"job_id": job["job_id"],
                    "host": host_key, "reason": "V100 CPU half-core ceiling", "cpu": cpu})
                return
        else:
            cpu = None
        remote_runtime_commit = self.host_inventories[host_key].get("commit")
        if (not remote_runtime_commit
                or not campaign_runtime_compatible(self.source_commit, remote_runtime_commit)
                or not campaign_runtime_compatible(remote_runtime_commit, self.runtime_commit)):
            self.last_cycle.setdefault("blocked", []).append({
                "job_id": job["job_id"], "host": host_key,
                "reason": "remote checkout has no compatible runtime revision",
                "remote_commit": remote_runtime_commit,
                "coordinator_commit": self.runtime_commit,
            })
            return False
        try:
            expected_job_sha256 = expected_host_job_sha256(
                host, job["suite"], job["job"],
                self.host_inventories[host_key]["ledger_check"])
        except Exception as error:
            self.last_cycle.setdefault("blocked", []).append({
                "job_id": job["job_id"], "host": host_key,
                "reason": "remote logical job verification failed", "detail": repr(error)})
            return False
        gpu_uuid = gpu["uuid"] if gpu else None
        gpu_index = gpu["index"] if gpu else None
        expected_peak = 0
        floor = (int(gpu["admission_bar"]["measured_admission_bar_bytes"])
                 if gpu else 0)
        free = gpu["free_mib"] * 1024**2 if gpu else None
        reuse_only = retry_reuse_only(job)
        ram_reservation, disk_reservation = self.resource_estimate(job)
        attempt_id = str(uuid.uuid4())
        try:
            dependency_manifest = self.verified_dependency_manifest(host, job)
            dependency_manifest_json = (json.dumps(dependency_manifest, sort_keys=True,
                                                   separators=(",", ":"))
                                        if dependency_manifest is not None else None)
            dependency_manifest_sha256 = (hashlib.sha256(dependency_manifest_json.encode()).hexdigest()
                                          if dependency_manifest_json is not None else None)
        except Exception as error:
            self.last_cycle.setdefault("blocked", []).append({
                "job_id": job["job_id"], "host": host_key,
                "reason": "central dependency receipt mapping failed", "detail": repr(error)})
            return False
        conn = sqlite3.connect(self.db)
        try:
            data_attestation = suite_data_host_attestation(conn, job["suite"], host_key)
        finally:
            conn.close()
        command = [host.python, "scripts/incremental_fleet_worker.py", "--ledger",
                   suite_ledger_path(host, job["suite"]), "--job-id", job["job_id"],
                   "--attempt-id", attempt_id]
        if reuse_only:
            command.append("--reuse-only")
        if dependency_manifest_json is not None:
            manifest_path = str(Path(host.root) / "research_results/.incremental_fleet/dependency_manifests" /
                                f"{attempt_id}.json")
            command += ["--dependency-manifest", manifest_path,
                        "--dependency-manifest-sha256", dependency_manifest_sha256]
        if gpu:
            command += ["--gpu-id", str(gpu_index)]
        try:
            claim = claim_job(
                self.db, job["job_id"], host=host_key, gpu_uuid=gpu_uuid,
                device_index=gpu_index, command=command, attempt_id=attempt_id,
                environment={"source_commit": self.source_commit,
                             "runtime_commit": remote_runtime_commit,
                             "runtime": host.python, "suite_ledger": suite_ledger_path(host, job["suite"]),
                             "scientific_command": host_command(host, job["job"]["command"]),
                             "suite_data_host_attestation": data_attestation,
                             "dependency_manifest_sha256": dependency_manifest_sha256,
                             "host_capacity_rationale": resource_reason, "v100_cpu_sample": cpu,
                             "gpu_admission_mode": "current_free_plus_live_worker_bar" if gpu else None,
                             "free_vram_at_launch_bytes": free,
                             "vram_floor_bytes": floor,
                             "gpu_admission_evidence": gpu.get("admission_bar") if gpu else None,
                             "reuse_only": reuse_only,
                             "reserved_ram_bytes": ram_reservation,
                             "reserved_disk_bytes": disk_reservation},
                free_vram_bytes=free, expected_peak_bytes=expected_peak,
                reserved_vram_bytes=0, vram_floor_bytes=floor,
                uncertainty_margin_bytes=0,
            )
        except ValueError as error:
            self.last_cycle.setdefault("blocked", []).append({"job_id": job["job_id"],
                "host": host_key, "reason": str(error)})
            return False
        attempt = claim["attempt_id"]
        update_attempt(self.db, attempt, "STARTING")
        try:
            session, pid = remote_launch(host, job["suite"], job["job_id"], attempt,
                                         gpu_index, self.source_commit, remote_runtime_commit,
                                         expected_job_sha256, dependency_manifest_json,
                                         dependency_manifest_sha256,
                                         reuse_only=reuse_only,
                                         # A retry state does not prove that an
                                         # existing checkpoint matches this job's
                                         # current run signature. The engine checks
                                         # that only after it has opened and begun
                                         # preparing the run, which turns stale
                                         # checkpoints into repeated failed retries.
                                         # Keep the old output intact by letting the
                                         # worker archive it and start fresh unless a
                                         # dedicated verified-checkpoint receipt is
                                         # implemented and supplied here.
                                         resume_checkpoint=False)
            launched_at = utc_now()
            update_attempt(self.db, attempt, "STARTING", pid=pid, session_id=session,
                           process_start=launched_at)
            self.last_launch_at = launched_at
            self.last_cycle.setdefault("launched", []).append({"job_id": job["job_id"],
                "attempt_id": attempt, "host": host_key, "gpu_uuid": gpu_uuid,
                "device_index": gpu_index, "session": session,
                "current_free_vram_bytes": free, "vram_floor_bytes": floor,
                "reuse_only": reuse_only,
                "admission_mode": "current_free_floor" if gpu else "host_only"})
            return True
        except Exception as error:
            # SSH can fail after tmux accepted the request. Reconcile the
            # attempt-specific remote session before deciding whether a retry
            # is safe.
            try:
                evidence = remote_attempt_status(host, [{"attempt_id": attempt}]).get(attempt, {})
            except Exception:
                evidence = {"session_alive": None}
            if evidence.get("session_alive") is True:
                self.last_launch_at = utc_now()
            if evidence.get("session_alive") is False:
                update_attempt(self.db, attempt, "FAILED", exit_code=255,
                               failure_class="remote_launch", root_cause=repr(error))
            self.last_cycle.setdefault("warnings", []).append({"job_id": job["job_id"],
                "attempt_id": attempt, "host": host_key, "reason": repr(error),
                "session_alive": evidence.get("session_alive")})
            return False

    def reconcile_host(self, host_key: str, rows: list[dict[str, Any]]) -> None:
        host = HOSTS[host_key]
        snapshots = remote_attempt_status(host, rows)
        inventory = self.host_inventories[host_key]
        round_profiles: dict[tuple[str, str], list[float]] = {}
        suite_round_profiles: dict[str, list[float]] = {}
        counterfactual_profiles: dict[tuple[str, str], list[tuple[float, int | None]]] = {}
        for candidate in rows:
            candidate_progress = (snapshots.get(candidate["attempt_id"], {}).get("progress") or {})
            round_seconds = candidate_progress.get("round_seconds")
            try:
                candidate_job = json.loads(candidate["job_json"])
                signal = candidate_job.get("config", {}).get("signal")
            except (TypeError, ValueError):
                signal = None
            if isinstance(signal, str) and signal:
                key = (candidate["suite"], signal)
                if (isinstance(round_seconds, (int, float))
                        and not isinstance(round_seconds, bool) and round_seconds > 0):
                    round_profiles.setdefault(key, []).append(float(round_seconds))
                    suite_round_profiles.setdefault(candidate["suite"], []).append(float(round_seconds))
                cf_seconds = candidate_progress.get("max_counterfactual_seconds")
                cf_task = candidate_progress.get("max_counterfactual_task")
                if (isinstance(cf_seconds, (int, float))
                        and not isinstance(cf_seconds, bool) and cf_seconds > 0):
                    counterfactual_profiles.setdefault(key, []).append(
                        (float(cf_seconds), cf_task if isinstance(cf_task, int) else None))
        for attempt in rows:
            aid = attempt["attempt_id"]
            evidence = snapshots.get(aid, {})
            heartbeat = evidence.get("heartbeat") or {}
            receipt = evidence.get("receipt")
            progress_status = None
            progress = evidence.get("progress")
            if (progress is not None
                    and attempt["state"] in ("STARTING", "RUNNING", "STALLED_SUSPECTED")
                    and progress.get("read_error") in (
                        None, "rounds.jsonl not created yet")):
                expected = {"rounds": progress.get("expected_rounds"),
                            "tasks": progress.get("expected_tasks"),
                            "artifacts": progress.get("expected_artifact_count")}
                observed = progress_event_observed(progress)
                try:
                    progress_status = record_progress_snapshot(
                        self.db, attempt["job_id"], aid, expected=expected, observed=observed)
                    self.last_cycle.setdefault("progress", []).append({
                        "job_id": attempt["job_id"], "attempt_id": aid,
                        "host": host_key, **progress_status})
                    if progress_status["counter_regression"]:
                        self.last_cycle.setdefault("warnings", []).append({
                            "job_id": attempt["job_id"], "attempt_id": aid,
                            "host": host_key, "progress_warning": "round/log counter regressed",
                            "observed": observed})
                except Exception as error:
                    self.last_cycle.setdefault("warnings", []).append({
                        "job_id": attempt["job_id"], "attempt_id": aid,
                        "host": host_key, "progress_record_error": repr(error)})
            elif (progress is not None
                  and attempt["state"] in ("STARTING", "RUNNING", "STALLED_SUSPECTED")
                  and progress.get("read_error") not in (None, "rounds.jsonl not created yet")):
                self.last_cycle.setdefault("warnings", []).append({
                    "job_id": attempt["job_id"], "attempt_id": aid,
                    "host": host_key, "progress_read_error": progress.get("read_error")})
            if receipt and receipt.get("read_error"):
                self.last_cycle.setdefault("warnings", []).append({"attempt_id": aid,
                    "host": host_key, "receipt_error": receipt["read_error"]})
                continue
            if receipt:
                current = attempt["state"]
                if current in ("CLAIMED", "STARTING", "RUNNING", "STALLED_SUSPECTED"):
                    if current == "CLAIMED":
                        update_attempt(self.db, aid, "STARTING", session_id=attempt.get("session_id"))
                    update_attempt(self.db, aid, "AWAITING_VERIFICATION", exit_code=receipt.get("exit_code"))
                if evidence.get("session_alive"):
                    continue
                valid_receipt = (
                    receipt.get("valid") is True and receipt.get("exit_code") == 0
                    and receipt.get("job_id") == attempt["job_id"]
                    and receipt.get("attempt_id") == aid
                    and receipt.get("source_commit") == self.source_commit
                    and receipt_runtime_matches(
                        json.loads(attempt["environment_json"]).get("runtime_commit"),
                        receipt.get("runtime_commit", ""), self.source_commit, self.runtime_commit,
                    )
                    and isinstance(receipt.get("config_sha256"), str)
                    and len(receipt.get("config_sha256", "")) == 64
                    and isinstance(receipt.get("artifacts_sha256"), dict)
                    and bool(receipt.get("artifacts_sha256"))
                    and dependencies_match(self.db, attempt, receipt)
                )
                if valid_receipt:
                    job_spec = json.loads(attempt["job_json"])
                    expected_artifacts = {host_path(host, path) for path in job_spec["artifacts"]}
                    valid_receipt = set(receipt["artifacts_sha256"]) == expected_artifacts
                    expected_command = host_command(host, job_spec["command"])
                    if job_spec["kind"] == "train":
                        expected_command += ["-dev", "cuda", "-did", str(attempt["device_index"])]
                    expected_cwd = str(Path(host.root) / "system") if job_spec["kind"] in ("train", "calibration") else host.root
                    if not receipt.get("reused_existing_valid_artifact"):
                        valid_receipt = (valid_receipt and receipt.get("command") == expected_command
                                         and receipt.get("cwd") == expected_cwd)
                artifact_check = None
                if valid_receipt:
                    expected_config = host_config_sha256(host, json.loads(attempt["job_json"]))
                    valid_receipt = receipt.get("config_sha256") == expected_config
                if valid_receipt:
                    try:
                        artifact_check = remote_artifacts_match(host, receipt["artifacts_sha256"])
                        valid_receipt = artifact_check.get("matches") is True
                    except Exception as error:
                        artifact_check = {"matches": False, "error": repr(error)}
                        valid_receipt = False
                if valid_receipt:
                    update_attempt(self.db, aid, "VERIFIED_COMPLETE",
                                   verification={"valid": True, "source_commit": self.source_commit,
                                                  "remote_receipt": receipt,
                                                  "artifact_rehash": artifact_check},
                                   artifacts=receipt["artifacts_sha256"])
                    self.last_cycle.setdefault("completed", []).append(attempt["job_id"])
                else:
                    if not preserve_job_state_while_retrying(
                            attempt["state"], attempt.get("job_state", "")):
                        update_attempt(self.db, aid, "NEEDS_AUDIT",
                                       exit_code=receipt.get("exit_code"),
                                       root_cause="remote terminal receipt, dependency evidence, or artifact checksum failed strict acceptance")
                        self.last_cycle.setdefault("audit", []).append(attempt["job_id"])
                continue
            if heartbeat.get("state") in ("RUNNING", "STARTING"):
                current = attempt["state"]
                try:
                    age = (dt.datetime.now(dt.timezone.utc) -
                           dt.datetime.fromisoformat(heartbeat["updated_at"])).total_seconds()
                except Exception:
                    age = None
                try:
                    job_config = json.loads(attempt["job_json"]).get("config", {})
                    signal_key = (attempt["suite"], job_config.get("signal"))
                except (TypeError, ValueError):
                    signal_key = (attempt["suite"], None)
                threshold = stall_progress_threshold(
                    progress or {}, round_profiles.get(signal_key, ()),
                    counterfactual_profiles.get(signal_key, ()),
                    suite_round_profiles.get(attempt["suite"], ()))
                if current == "STARTING" and heartbeat.get("state") == "RUNNING":
                    update_attempt(self.db, aid, "RUNNING", pid=heartbeat.get("child_pid"),
                                   session_id=attempt.get("session_id"),
                                   process_start=heartbeat.get("started_at"))
                elif current == "STALLED_SUSPECTED" and progress_status is not None and progress_status["progressed"]:
                    update_attempt(self.db, aid, "RUNNING", pid=heartbeat.get("child_pid"),
                                   session_id=attempt.get("session_id"))
                elif (current == "STALLED_SUSPECTED"
                      and active_slow_round(progress_status, progress, age,
                                            evidence.get("session_alive") is True, threshold)):
                    update_attempt(
                        self.db, aid, "RUNNING", pid=heartbeat.get("child_pid"),
                        session_id=attempt.get("session_id"),
                        root_cause=(f"prior no-progress suspicion cleared: worker heartbeat, "
                                    f"session, and child are live; measured round grace is "
                                    f"{threshold:.0f}s"))
                    self.last_cycle.setdefault("slow_round_recovered", []).append({
                        "job_id": attempt["job_id"], "attempt_id": aid,
                        "threshold_seconds": threshold,
                        "no_progress_seconds": progress_status["no_progress_seconds"]})
                elif current == "RUNNING":
                    update_attempt(self.db, aid, "RUNNING", pid=heartbeat.get("child_pid"),
                                   session_id=attempt.get("session_id"))
                if (age is not None and age > STALE_HEARTBEAT_SECONDS
                        and attempt["state"] == "RUNNING"):
                    update_attempt(self.db, aid, "STALLED_SUSPECTED",
                                   root_cause=f"worker heartbeat age {age:.0f}s; session still checked")
                    self.last_cycle.setdefault("suspected_stalls", []).append(aid)
                elif (progress_status is not None and progress is not None
                      and progress_status["no_progress_seconds"] > threshold
                      and attempt["state"] == "RUNNING"):
                    update_attempt(self.db, aid, "STALLED_SUSPECTED",
                                   root_cause=(f"no round/log progress for "
                                               f"{progress_status['no_progress_seconds']:.0f}s; "
                                               f"exceeded measured round grace {threshold:.0f}s; "
                                               "worker heartbeat and session remain live"))
                    self.last_cycle.setdefault("suspected_stalls", []).append(aid)
            elif not evidence.get("session_alive"):
                current = attempt["state"]
                if current in ("CLAIMED", "STARTING"):
                    update_attempt(self.db, aid, "FAILED", exit_code=255,
                                   failure_class="worker_missing",
                                   root_cause="no remote worker heartbeat, terminal receipt, or live tmux session")
                elif current in ("RUNNING", "STALLED_SUSPECTED"):
                    update_attempt(self.db, aid, "INTERRUPTED", exit_code=255,
                                   root_cause="remote session ended without terminal receipt")
                self.last_cycle.setdefault("failures", []).append({"job_id": attempt["job_id"],
                    "attempt_id": aid, "host": host_key,
                    "log_tail": evidence.get("worker_log_tail", "")})

    def reconcile(self) -> None:
        rows = active_attempt_rows(self.db)
        for host_key in HOSTS:
            if host_key in DISABLED_EXECUTION_HOSTS:
                continue
            host_rows = [row for row in rows if row["host"] == host_key
                         and (host_key, row.get("device_index")) not in DISABLED_EXECUTION_DEVICES]
            if host_rows:
                try:
                    self.reconcile_host(host_key, host_rows)
                except Exception as error:
                    self.last_cycle.setdefault("warnings", []).append(
                        {"host": host_key, "reconcile_error": repr(error),
                         "attempt_ids": [row["attempt_id"] for row in host_rows]})

    def schedule(self) -> None:
        self.assign_suites()
        # Keep H100 and Mtech first. After those higher-priority checks, rotate
        # L40 and V100 so a long ready queue on either host cannot starve the
        # other eligible device. The global one-minute launch spacing remains.
        conn = sqlite3.connect(self.db)
        try:
            row = conn.execute(
                "SELECT device_index FROM attempts WHERE host='h100' AND device_index IN (0,1) "
                "ORDER BY claimed_at DESC LIMIT 1").fetchone()
            last_h100_index = next_h100_device_index(row[0] if row else None)
            row = conn.execute(
                "SELECT a.host FROM attempts a JOIN jobs j USING(job_id) "
                "WHERE a.host IN ('l40','v100') AND a.device_index IS NOT NULL "
                "AND j.kind='train' ORDER BY a.claimed_at DESC LIMIT 1").fetchone()
            priority = dispatch_host_priority(row[0] if row else None)
            row = conn.execute(
                "SELECT a.host FROM attempts a JOIN jobs j USING(job_id) "
                "WHERE a.device_index IS NULL AND j.kind IN ('generate','validate','analysis') "
                "ORDER BY a.claimed_at DESC LIMIT 1").fetchone()
            last_cpu_host = row[0] if row else None
        finally:
            conn.close()
        next_cpu_host = (priority.index(last_cpu_host) + 1
                         if last_cpu_host in priority else 0)

        def recovery_blocked_hosts() -> set[str]:
            conn = sqlite3.connect(self.db)
            try:
                blocked: set[str] = set()
                unresolved = conn.execute(
                    "SELECT job_id FROM jobs WHERE state IN ('FAILED','INTERRUPTED','NEEDS_AUDIT')"
                ).fetchall()
                for (job_id,) in unresolved:
                    latest = conn.execute(
                        "SELECT host FROM attempts WHERE job_id=? ORDER BY attempt_no DESC LIMIT 1",
                        (job_id,)).fetchone()
                    if latest and latest[0] in HOSTS:
                        blocked.add(latest[0])
                    else:
                        # Without an attempt host, preserve the global safety
                        # barrier because the affected execution host is unknown.
                        blocked.update(HOSTS)
                blocked.update(row[0] for row in conn.execute(
                    "SELECT DISTINCT host FROM attempts WHERE state='STALLED_SUSPECTED' "
                    "AND host IN ('mtech','v100','h100')"))
                retries = conn.execute(
                    "SELECT attempt_id,host FROM attempts WHERE attempt_no>1 AND state IN "
                    "('CLAIMED','STARTING','RUNNING','AWAITING_VERIFICATION')"
                ).fetchall()
                for attempt_id, host in retries:
                    progress = conn.execute(
                        "SELECT details_json FROM events WHERE attempt_id=? AND event='RUN_PROGRESS' "
                        "ORDER BY event_id DESC", (attempt_id,)).fetchall()
                    healthy_progress = False
                    for (details_json,) in progress:
                        try:
                            if json.loads(details_json).get("progressed") is True:
                                healthy_progress = True
                                break
                        except (TypeError, ValueError, json.JSONDecodeError):
                            continue
                    if not healthy_progress:
                        if host in HOSTS:
                            blocked.add(host)
                        else:
                            blocked.update(HOSTS)
            finally:
                conn.close()
            return blocked

        while True:
            launched_any = False
            blocked_hosts = recovery_blocked_hosts()
            ready_by_host: dict[str, list[dict[str, Any]]] = {}
            for host_key in priority:
                if not self.host_is_dispatchable(host_key):
                    continue
                ready = [row for row in self.ready_for(host_key)
                         if row["kind"] == "train"]
                candidates = recovery_dispatch_candidates(ready, host_key in blocked_hosts)
                ready_by_host[host_key] = candidates
            retry_hosts = {host_key for host_key, rows in ready_by_host.items()
                           if any(row["state"] == "RETRY_READY" for row in rows)}
            host_order = retry_first_host_order(priority, retry_hosts)
            # A retry whose exact existing output now passes the strict
            # validator needs only a receipt refresh. Dispatch that work as a
            # CPU-only worker so it cannot consume or touch any GPU, even while
            # every device is below its current-free floor.
            for host_key in host_order:
                reuse = receipt_only_retry_candidates(ready_by_host.get(host_key, []))
                if reuse and self.launch(host_key, reuse[0], None):
                    return
            # Fill both H100 devices first, alternating devices while they are
            # above their independent floors. Then use Mtech, L40, and V100.
            for host_key in host_order:
                candidates = ready_by_host.get(host_key, [])
                if not candidates:
                    continue
                retry_target = authorized_retry_device(candidates[0])
                if retry_target is not None and retry_target[0] != host_key:
                    continue
                host = HOSTS[host_key]
                try:
                    info = inventory(host)
                except Exception as error:
                    self.host_inventories[host_key] = {"inventory_error": repr(error),
                        "checkout_compatible": False, "ledger_current": False,
                        "worker_current": False, "root_exists": False, "gpus": []}
                    self.last_cycle.setdefault("warnings", []).append(
                        {"host": host_key, "inventory_error": repr(error)})
                    continue
                # schedule() refreshes raw telemetry after preflight. Keep the
                # ledger receipt only across an unchanged checkout and worker;
                # otherwise the later launch-time refresh cannot verify the
                # selected row and every candidate is blocked with KeyError.
                previous = self.host_inventories.get(host_key, {})
                if not carry_forward_ledger_validation(info, previous):
                    self.last_cycle.setdefault("blocked", []).append({
                        "host": host_key,
                        "job_id": candidates[0]["job_id"],
                        "reason": "host identity changed or ledger validation is unavailable",
                    })
                    continue
                self.host_inventories[host_key] = info
                available = []
                live_campaign_pids = active_campaign_pids(self.db, host_key)
                for gpu in info.get("gpus", []):
                    if (host_key, int(gpu["index"])) in DISABLED_EXECUTION_DEVICES:
                        continue
                    if retry_target is not None and int(gpu["index"]) != retry_target[1]:
                        continue
                    live_peak_bytes = active_campaign_vram_high_water_bytes(
                        self.db, host_key, gpu, live_campaign_pids)
                    bar, bar_evidence = measured_device_admission_bar(
                        host, gpu, candidates[0], live_campaign_pids, live_peak_bytes)
                    bar_evidence["campaign_pids"] = sorted(live_campaign_pids)
                    gpu["admission_bar"] = bar_evidence
                    if gpu["free_mib"] * 1024**2 > bar:
                        available.append(gpu)
                if not available:
                    for gpu in info.get("gpus", []):
                        if retry_target is not None and int(gpu["index"]) != retry_target[1]:
                            continue
                        live_peak_bytes = active_campaign_vram_high_water_bytes(
                            self.db, host_key, gpu, live_campaign_pids)
                        bar, bar_evidence = measured_device_admission_bar(
                            host, gpu, candidates[0], live_campaign_pids, live_peak_bytes)
                        bar_evidence["campaign_pids"] = sorted(live_campaign_pids)
                        self.last_cycle.setdefault("blocked", []).append({"host": host_key,
                            "gpu_uuid": gpu["uuid"], "reason": "current free-VRAM floor not met",
                            "free_mib": gpu["free_mib"],
                            "floor_bytes": bar, "admission_evidence": bar_evidence})
                    continue
                if host_key == "h100" and len(available) > 1:
                    gpu = next((item for item in available if item["index"] == last_h100_index),
                               available[0])
                else:
                    gpu = available[0]
                if self.launch(host_key, candidates[0], gpu):
                    if host_key == "h100":
                        last_h100_index = 1 - gpu["index"]
                    launched_any = True
                    break

            if launched_any:
                # Return to the full fleet reconciliation before launching the
                # next retry/job. The durable spacing still enforces one minute
                # between launches, while this keeps failures and stalls from
                # sitting unobserved during a long multi-job dispatch burst.
                return

            # CPU-only preparation is allowed only after no eligible GPU has
            # above-floor train work. It still follows the same host priority
            # and fleet-wide launch-spacing rule.
            for offset in range(len(priority)):
                host_key = priority[(next_cpu_host + offset) % len(priority)]
                if not self.host_is_dispatchable(host_key):
                    continue
                cpu_ready = [row for row in self.ready_for(host_key)
                             if row["kind"] in ("generate", "validate", "analysis")]
                cpu_ready = recovery_dispatch_candidates(cpu_ready, host_key in blocked_hosts)
                for row in cpu_ready:
                    good, _ = self.reserve_disk_ram_ok(host_key, row)
                    if good and self.launch(host_key, row, None):
                        next_cpu_host = (priority.index(host_key) + 1) % len(priority)
                        launched_any = True
                        break
                if launched_any:
                    break
            if launched_any:
                # CPU-only analysis launches obey the same global cooldown as
                # GPU jobs. Return to the full fleet cycle after each launch
                # so active GPU workers are reconciled while the queue drains.
                return
            if not launched_any:
                retry_hosts = {host_key for host_key, rows in ready_by_host.items()
                               if any(row["state"] == "RETRY_READY" for row in rows)}
                if blocked_hosts or retry_hosts:
                    self.last_cycle.setdefault("recovery_barrier", {
                        "reason": "recovery work remains on the listed hosts; unrelated hosts remain dispatchable",
                        "blocked_hosts": sorted(blocked_hosts),
                        "retry_hosts_waiting_for_capacity": sorted(retry_hosts),
                        "fresh_pending_dispatch_paused": False,
                    })
                break

    def ready_for(self, host_key: str) -> list[dict[str, Any]]:
        conn = sqlite3.connect(self.db)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE state IN ('PENDING','READY','RETRY_READY') "
                "AND (execution_status IN ('released','offline_only') OR gate_decision='released') "
                "ORDER BY CASE WHEN state='RETRY_READY' THEN 0 ELSE 1 END,global_order").fetchall()
            result = []
            for row in rows:
                if not suite_host_authorized(conn, row["suite"], host_key):
                    continue
                retry_target = authorized_retry_device(dict(row))
                if retry_target == ("", -1):
                    continue
                if retry_target is not None and retry_target[0] != host_key:
                    continue
                if conn.execute("SELECT 1 FROM attempts WHERE job_id=? AND state IN "
                                "('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED','AWAITING_VERIFICATION')",
                                (row["job_id"],)).fetchone():
                    continue
                deps = json.loads(row["dependencies_json"])
                if any(conn.execute("SELECT state FROM jobs WHERE job_id=?", (dep,)).fetchone()[0]
                       != "VERIFIED_COMPLETE" for dep in deps):
                    continue
                spec = json.loads(row["job_json"])
                assigned = conn.execute("SELECT value FROM campaign_meta WHERE key=?",
                                        (f"suite_host:{row['suite']}",)).fetchone()
                if assigned is not None and assigned[0] != host_key:
                    dependency_specs = []
                    for dep_id in deps:
                        dep_row = conn.execute("SELECT job_json FROM jobs WHERE job_id=?",
                                               (dep_id,)).fetchone()
                        if dep_row is None:
                            dependency_specs = []
                            break
                        dependency_specs.append(json.loads(dep_row[0]))
                    if references_dependency_outputs(HOSTS[host_key], spec, dependency_specs):
                        continue
                result.append({**dict(row), "config": json.loads(row["config_json"]),
                               "dependencies": deps, "job": spec})
            return result
        finally:
            conn.close()

    def record_gate_reviews(self) -> None:
        conn = sqlite3.connect(self.db)
        try:
            incomplete = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE execution_status='released' AND state!='VERIFIED_COMPLETE'").fetchone()[0]
        finally:
            conn.close()
        if incomplete:
            return
        for suite, ledger_name in LEDGERS.items():
            conn = sqlite3.connect(self.db)
            try:
                undecided = conn.execute(
                    "SELECT COUNT(*) FROM jobs WHERE suite=? AND execution_status='held_for_review' "
                    "AND gate_decision IS NULL", (suite,)).fetchone()[0]
            finally:
                conn.close()
            if not undecided:
                continue
            host_key = self.suite_hosts[suite]
            host = HOSTS[host_key]
            ledger = suite_ledger_path(host, suite)
            gate_command = [host.python, "scripts/run_campaign.py", "--ledger", ledger,
                            "--pilot-review", "--pilot-review-only"]
            remote = "cd " + shlex.quote(host.root) + " && " + shlex.join(gate_command)
            ssh(host, remote, timeout=900)
            review_path = str(Path(ledger).with_suffix(".pilot-review.jsonl"))
            raw = ssh(host, "cat " + shlex.quote(review_path), timeout=120)
            rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
            if not rows or "counts" not in rows[0] or "pilots" not in rows[0]:
                raise RuntimeError(f"{suite} gate-review receipt is malformed")
            review = rows[0]
            decisions = {row["id"]: row["status"] for row in rows[1:]}
            conn = sqlite3.connect(self.db)
            conn.row_factory = sqlite3.Row
            try:
                held = conn.execute("SELECT job_id,job_json FROM jobs WHERE suite=? "
                                    "AND execution_status='held_for_review' AND gate_decision IS NULL",
                                    (suite,)).fetchall()
            finally:
                conn.close()
            for item in held:
                jid = item["job_id"]
                decision = decisions.get(jid)
                if decision not in ("released", "held_failed_gate", "held_missing_evidence", "runtime_blocked"):
                    decision = "held_missing_evidence"
                job = json.loads(item["job_json"])
                gate = job["config"].get("pilot_gate", {})
                source_ids = [*gate.get("pilots", []), *gate.get("diagnostics", [])]
                endpoint = gate.get("endpoint")
                evidence_keys = [source if gate.get("version") == 1 else f"{source}/{endpoint}"
                                 for source in source_ids]
                evidence = {key: review["pilots"].get(key) for key in evidence_keys}
                release_gate(self.db, jid, decision,
                             evidence={"review_counts": review["counts"],
                                       "source_evidence": evidence,
                                       "source_commit": self.source_commit})

    def cycle(self) -> dict[str, Any]:
        self.last_cycle = {"timestamp": utc_now(), "launched": [], "completed": [],
                           "blocked": [], "failures": [], "audit": [],
                           "suspected_stalls": [], "progress": [], "warnings": []}
        self.verify_database()
        self.refresh_fleet()
        self.last_cycle["control_hosts"] = {
            key: {"hostname": info.get("host"), "commit": info.get("commit"),
                  "control_only": True, "campaign_processes": info.get("campaign_processes", []),
                  "sessions": info.get("sessions", []), "gpus": info.get("gpus", []),
                  "ram_available_bytes": info.get("ram_available_bytes", 0),
                  "disk_available_bytes": info.get("disk_available_bytes", 0),
                  "inventory_error": info.get("inventory_error")}
            for key, info in self.control_inventories.items()}
        self.assign_suites()
        self.reconcile()
        self.record_gate_reviews()
        self.schedule()
        self.last_cycle["ledger_status"] = status(self.db)
        persist_local_campaign_state(self.db, self.last_cycle)
        return self.last_cycle

    def run(self) -> int:
        lock_path = self.db.with_name("coordinator.lock")
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        lock_stream = lock_path.open("a+")
        try:
            fcntl.flock(lock_stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError(f"another fleet coordinator holds {lock_path}") from error
        if self.execute:
            self.verify_database()
            report = self.preflight_report()
            problems = [name for name, host in report["hosts"].items()
                        if not host["checkout_compatible"] or not host["ledger_current"]
                        or not host["worker_current"]
                        or not host["tmux"] or not host["gpus"]]
            if problems:
                print(json.dumps({"preflight_blocked_hosts": problems,
                                  "action": "continue on independently eligible hosts"},
                                 sort_keys=True), flush=True)
        while True:
            cycle_started = time.monotonic()
            result = self.cycle()
            print(json.dumps(result, sort_keys=True), flush=True)
            if self.once:
                return 0
            # Active launch, repair, or newly released work is reconciled
            # promptly. Stable polling is five minutes start-to-start across
            # the fleet, not five minutes plus the time spent polling hosts.
            cycle_seconds = time.monotonic() - cycle_started
            time.sleep(next_poll_delay(cycle_seconds, result))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DB)
    parser.add_argument("--once", action="store_true", help="reconcile and dispatch one pass, then exit")
    parser.add_argument("--execute", action="store_true", help="enable remote job dispatch; otherwise inventory only")
    parser.add_argument("--import-current", action="store_true",
                        help="import the current generated local suite and priority ledgers")
    args = parser.parse_args()
    initialize(args.db)
    if args.import_current:
        import_campaign(args.db, [ROOT / path for path in LEDGERS.values()],
                        ROOT / "experiments/incremental_campaign_global_priority.jsonl")
    coordinator = Coordinator(args.db, execute=args.execute, once=args.once)
    if not args.execute:
        print(json.dumps(coordinator.preflight_report(), indent=2, sort_keys=True))
        return 0
    return coordinator.run()


if __name__ == "__main__":
    raise SystemExit(main())
