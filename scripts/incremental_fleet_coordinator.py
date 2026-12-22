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
    update_attempt,
)
from incremental_fleet_worker import ORCHESTRATION_ONLY_FILES  # noqa: E402
from build_incremental_campaign import implementation_hash  # noqa: E402
from jsonl_io import read_jsonl  # noqa: E402
from run_campaign import campaign_runtime_compatible  # noqa: E402

DB = Path.home() / ".local/state/fedqcl/incremental-fcl/fleet.sqlite3"
GB = 1_000_000_000
GIB = 1024 ** 3
MIN_DISK_HEADROOM = 10 * GIB
MIN_RAM_HEADROOM = 8 * GIB
HEALTH_POLL_SECONDS = 300
ACTIVE_POLL_SECONDS = 20
STALE_HEARTBEAT_SECONDS = 600
STALE_PROGRESS_SECONDS = 1800
MIN_LAUNCH_SPACING_SECONDS = 60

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
                 (15 * GB, 15 * GB)),
}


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
    if host.key in {"h100", "l40"}:
        helper = Path("/dev/shm/fedqcl-ssh-askpass")
        if not helper.is_file() or not os.access(helper, os.X_OK):
            raise RuntimeError(f"approved {host.key} askpass helper is unavailable")
        env.update({"DISPLAY": ":0", "SSH_ASKPASS": str(helper),
                    "SSH_ASKPASS_REQUIRE": "force",
                    "FEDQCL_AUTH_HOST": "H100" if host.key == "h100" else "L40"})
    return env


def ssh(host: Host, remote: str, *, timeout: float = 60, check: bool = True) -> str:
    if host.key in {"h100", "l40"}:
        options = ["-o", "PreferredAuthentications=password,keyboard-interactive",
                   "-o", "PubkeyAuthentication=no", "-o", "NumberOfPasswordPrompts=1"]
    else:
        options = ["-o", "BatchMode=yes"]
    command = ["ssh", *options, "-o", "ConnectTimeout=12", *host.ssh_argv, remote]
    result = subprocess.run(command, text=True, capture_output=True, timeout=timeout,
                            env=ssh_environment(host))
    if check and result.returncode:
        raise RuntimeError(f"{host.key} SSH command failed ({result.returncode}): {result.stderr[-1200:]}")
    if result.returncode and not check:
        return ""
    return result.stdout


REMOTE_INVENTORY = r'''python3 - "$@" <<'PY'
import csv, hashlib, json, os, shutil, subprocess
from pathlib import Path
root=Path(__import__('sys').argv[1])
py=Path(__import__('sys').argv[2])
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
raw=run(['nvidia-smi','--query-gpu=uuid,name,memory.free','--format=csv,noheader,nounits'])
if raw:
    for i,row in enumerate(csv_rows(raw)):
        if len(row)>=3:
            gpus.append({'index':i,'uuid':row[0].strip(),'name':row[1].strip(),
                         'free_mib':int(row[2])})
mem={}
for line in Path('/proc/meminfo').read_text().splitlines():
    k,v=line.split(':',1); mem[k]=int(v.split()[0])*1024
sv=os.statvfs(root)
sessions=run(['tmux','list-sessions','-F','#{session_name}']) or ''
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
    if any(Path(arg).name=='incremental_fleet_worker.py' for arg in args):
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
    raw = ssh(host, remote_python(REMOTE_INVENTORY, [host.root, host.python]), timeout=90)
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
            "expected_rounds": expected_rounds, "expected_tasks": expected_tasks}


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
import json,sys
from pathlib import Path
payload=json.loads(sys.argv[1]); ids=payload['attempt_ids']; progress_specs=payload['progress_specs']; root=Path(sys.argv[2]); result={}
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
            'artifact_count':0,'artifact_bytes':0,'artifact_latest_mtime_ns':None,
            'round_records':0,'last_round':None,'last_task':None,'round_file_bytes':0,
            'round_file_mtime_ns':None,'round_seconds':None,'log_bytes':None,
            'child_pid':None,'child_rss_bytes':None,
            'read_error':spec.get('error')}
  try:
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
     # zero-based record per round. Read backward to the prior newline instead
     # of rescanning multi-gigabyte histories on every fleet heartbeat.
     with rounds.open('rb') as stream:
      stream.seek(0,2); end=stream.tell(); cursor=end; step=1024*1024; tail=b''
      last_raw=None
      while cursor>0:
       start=max(0,cursor-step); stream.seek(start)
       tail=stream.read(cursor-start)+tail
       trimmed=tail.rstrip(b'\r\n')
       boundary=trimmed.rfind(b'\n')
       if boundary>=0:
        last_raw=trimmed[boundary+1:]; break
       if start==0:
        last_raw=trimmed; break
       cursor=start; step*=2
     if last_raw:
      last_row=json.loads(last_raw)
      last_round=last_row.get('round')
      if not isinstance(last_round,int) or isinstance(last_round,bool) or last_round<0:
       raise ValueError('last round record has no valid zero-based round index')
      record_count=last_round+1
     else:
      last_row=None; record_count=0
     st=rounds.stat()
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
        if batch and batch_bytes + len(encoded) > 48_000:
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
    """Hold fresh pending work until failed jobs and suspected stalls recover."""
    return (any(state in {"FAILED", "INTERRUPTED", "NEEDS_AUDIT"} for state in job_states)
            or any(state == "STALLED_SUSPECTED" for state in attempt_states))


def next_h100_device_index(last_index: int | None) -> int:
    """Resume H100 round-robin after a coordinator cycle or restart."""
    return 1 - last_index if last_index in (0, 1) else 0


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
                             peer_round_seconds: list[float] | tuple[float, ...] = ()) -> float:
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
    return max(float(STALE_PROGRESS_SECONDS), 2.0 * reference)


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
                """SELECT j.state,a.artifacts_json FROM jobs AS j
                   JOIN attempts AS a ON a.job_id=j.job_id
                   WHERE j.job_id=? AND a.state='VERIFIED_COMPLETE'
                   ORDER BY a.attempt_no DESC LIMIT 1""",
                (job_id,),
            ).fetchone()
            if row is None or row[0] != "VERIFIED_COMPLETE" or not row[1]:
                return False
            artifacts = json.loads(row[1])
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
                  runtime_commit: str, expected_job_sha256: str) -> tuple[str, int | None]:
    ledger = suite_ledger_path(host, suite)
    session = "fcl_" + attempt_id.replace("-", "")[:24]
    launch_log = str(Path(host.root) / "research_results/.incremental_fleet/launches" /
                     f"{attempt_id}.log")
    command = [host.python, "scripts/incremental_fleet_worker.py", "--ledger", ledger,
               "--job-id", job_id, "--attempt-id", attempt_id,
               "--campaign-source-commit", campaign_source_commit,
               "--runtime-commit", runtime_commit,
               "--expected-job-sha256", expected_job_sha256]
    if gpu_index is not None:
        command += ["--gpu-id", str(gpu_index)]
    # Preserve Python/bootstrap failures too. The worker creates its own
    # attempt directory only after validating the row, revision, and
    # dependencies, so redirecting solely to worker.log loses precisely the
    # failures that happen before those checks complete.
    wrapper = "exec " + shlex.join(command) + " >> " + shlex.quote(launch_log) + " 2>&1"
    remote = (f"mkdir -p {shlex.quote(str(Path(launch_log).parent))} && "
              f"cd {shlex.quote(host.root)} && tmux new-session -d -s {shlex.quote(session)} -- "
              + "bash -lc " + shlex.quote(wrapper))
    ssh(host, remote, timeout=30)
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
        for key, host in HOSTS.items():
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
            floors = [device_floor(host, gpu["index"]) for gpu in info.get("gpus", [])]
            info["device_floors_bytes"] = floors
            for gpu in info.get("gpus", []):
                i = gpu["index"]
                record_gpu_snapshot(self.db, host=key, gpu_uuid=gpu["uuid"], device_index=i,
                                    name=gpu["name"], total_bytes=0,
                                    used_bytes=0,
                                    free_bytes=gpu["free_mib"] * 1024**2,
                                    reservations_bytes=0,
                                    context=json.dumps({
                                        "source_commit": info.get("commit"),
                                        "floor_bytes": device_floor(host, i),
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
                    {**gpu, "floor_bytes": device_floor(host, gpu["index"]),
                     "floor_met_now": gpu["free_mib"] * 1024**2 >= device_floor(host, gpu["index"])}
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
        # Use L40 for the rotated domain suite only if its user floor is met
        # before that suite has started; otherwise its paired H100 can host it.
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
        l40 = self.host_inventories["l40"]
        l40_ready = bool(l40.get("gpus") and
                         l40["gpus"][0]["free_mib"] * 1024**2 >= HOSTS["l40"].floors[0])
        placement = {"task_il": "mtech", "class_il": "v100",
                     "domain_permuted": "h100",
                     "domain_rotated": "l40" if l40_ready else "h100"}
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
            rows = conn.execute("SELECT environment_json FROM attempts WHERE host=? AND state IN "
                                "('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED','AWAITING_VERIFICATION')",
                                (key,)).fetchall()
            ram = disk = 0
            for (raw,) in rows:
                env = json.loads(raw)
                ram += int(env.get("reserved_ram_bytes", 0))
                disk += int(env.get("reserved_disk_bytes", 0))
            return ram, disk
        finally:
            conn.close()

    @staticmethod
    def resource_estimate(job: dict[str, Any]) -> tuple[int, int]:
        disk = GIB if job["kind"] in ("analysis", "validate") else 2 * GIB
        ram = 2 * GIB if job["kind"] in ("generate", "validate", "analysis") else 4 * GIB
        return ram, disk

    def reserve_disk_ram_ok(self, key: str, job: dict[str, Any]) -> tuple[bool, str]:
        info = self.host_inventories[key]
        ram_estimate, disk_estimate = self.resource_estimate(job)
        ram_reserved, disk_reserved = self.active_host_reservations(key)
        if info["disk_available_bytes"] - disk_reserved < MIN_DISK_HEADROOM + disk_estimate:
            return False, "disk headroom below mandatory reserve plus attempt estimate"
        if info["ram_available_bytes"] - ram_reserved < MIN_RAM_HEADROOM + ram_estimate:
            return False, "available RAM below mandatory reserve plus attempt estimate"
        return True, "host RAM and disk headroom pass"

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

    def launch(self, host_key: str, job: dict[str, Any], gpu: dict[str, Any] | None) -> None:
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
            floor = device_floor(host, gpu["index"])
            free_now = int(gpu["free_mib"]) * 1024**2
            if free_now <= floor:
                self.last_cycle.setdefault("blocked", []).append({
                    "job_id": job["job_id"], "host": host_key, "gpu_uuid": gpu["uuid"],
                    "reason": "current free-VRAM floor not met",
                    "free_bytes": free_now, "floor_bytes": floor})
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
        floor = device_floor(host, gpu_index) if gpu else 0
        free = gpu["free_mib"] * 1024**2 if gpu else None
        ram_reservation, disk_reservation = self.resource_estimate(job)
        attempt_id = str(uuid.uuid4())
        command = [host.python, "scripts/incremental_fleet_worker.py", "--ledger",
                   suite_ledger_path(host, job["suite"]), "--job-id", job["job_id"],
                   "--attempt-id", attempt_id]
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
                             "host_capacity_rationale": resource_reason, "v100_cpu_sample": cpu,
                             "gpu_admission_mode": "current_free_floor" if gpu else None,
                             "free_vram_at_launch_bytes": free,
                             "vram_floor_bytes": floor,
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
                                         expected_job_sha256)
            launched_at = utc_now()
            update_attempt(self.db, attempt, "STARTING", pid=pid, session_id=session,
                           process_start=launched_at)
            self.last_launch_at = launched_at
            self.last_cycle.setdefault("launched", []).append({"job_id": job["job_id"],
                "attempt_id": attempt, "host": host_key, "gpu_uuid": gpu_uuid,
                "device_index": gpu_index, "session": session,
                "current_free_vram_bytes": free, "vram_floor_bytes": floor,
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
        for candidate in rows:
            candidate_progress = (snapshots.get(candidate["attempt_id"], {}).get("progress") or {})
            round_seconds = candidate_progress.get("round_seconds")
            if not (isinstance(round_seconds, (int, float))
                    and not isinstance(round_seconds, bool) and round_seconds > 0):
                continue
            try:
                candidate_job = json.loads(candidate["job_json"])
                signal = candidate_job.get("config", {}).get("signal")
            except (TypeError, ValueError):
                signal = None
            if isinstance(signal, str) and signal:
                key = (candidate["suite"], signal)
                round_profiles.setdefault(key, []).append(float(round_seconds))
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
                observed = {key: progress.get(key) for key in (
                    "round_records", "last_round", "last_task", "log_bytes",
                    "artifact_count", "artifact_bytes", "artifact_latest_mtime_ns",
                    "round_file_bytes", "round_file_mtime_ns", "round_seconds",
                    "child_pid", "child_rss_bytes")}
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
                    progress or {}, round_profiles.get(signal_key, ()))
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
            host_rows = [row for row in rows if row["host"] == host_key]
            if host_rows:
                try:
                    self.reconcile_host(host_key, host_rows)
                except Exception as error:
                    self.last_cycle.setdefault("warnings", []).append(
                        {"host": host_key, "reconcile_error": repr(error),
                         "attempt_ids": [row["attempt_id"] for row in host_rows]})

    def schedule(self) -> None:
        self.assign_suites()
        priority = ("h100", "mtech", "v100", "l40")
        conn = sqlite3.connect(self.db)
        try:
            row = conn.execute(
                "SELECT device_index FROM attempts WHERE host='h100' AND device_index IN (0,1) "
                "ORDER BY claimed_at DESC LIMIT 1").fetchone()
            last_h100_index = next_h100_device_index(row[0] if row else None)
        finally:
            conn.close()
        next_cpu_host = 0

        def recovery_gate() -> bool:
            conn = sqlite3.connect(self.db)
            try:
                job_states = [row[0] for row in conn.execute(
                    "SELECT state FROM jobs WHERE state IN ('FAILED','INTERRUPTED','NEEDS_AUDIT')")]
                attempt_states = [row[0] for row in conn.execute(
                    "SELECT state FROM attempts WHERE state='STALLED_SUSPECTED'")]
            finally:
                conn.close()
            return recovery_barrier_required(job_states, attempt_states)

        while True:
            launched_any = False
            recoveries_pending = recovery_gate()
            # Fill both H100 devices first, alternating devices while they are
            # above their independent floors. Only then move to Mtech, V100,
            # and L40, in that order.
            for host_key in priority:
                if not self.host_is_dispatchable(host_key):
                    continue
                candidates = [row for row in self.ready_for(host_key) if row["kind"] == "train"]
                if recoveries_pending:
                    candidates = [row for row in candidates if row["state"] == "RETRY_READY"]
                if not candidates:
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
                available = [gpu for gpu in info.get("gpus", [])
                             if gpu["free_mib"] * 1024**2 > device_floor(host, gpu["index"])]
                if not available:
                    for gpu in info.get("gpus", []):
                        self.last_cycle.setdefault("blocked", []).append({"host": host_key,
                            "gpu_uuid": gpu["uuid"], "reason": "current free-VRAM floor not met",
                            "free_mib": gpu["free_mib"],
                            "floor_bytes": device_floor(host, gpu["index"])})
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
                for row in self.ready_for(host_key):
                    if recoveries_pending and row["state"] != "RETRY_READY":
                        continue
                    if row["kind"] not in ("generate", "validate", "analysis"):
                        continue
                    good, _ = self.reserve_disk_ram_ok(host_key, row)
                    if good and self.launch(host_key, row, None):
                        next_cpu_host = (priority.index(host_key) + 1) % len(priority)
                        launched_any = True
                        break
                if launched_any:
                    break
            if not launched_any:
                if recoveries_pending:
                    self.last_cycle.setdefault("recovery_barrier", {
                        "reason": "failed, interrupted, needs-audit, or suspected-stalled work remains",
                        "fresh_pending_dispatch_paused": True,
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
                assigned = conn.execute("SELECT value FROM campaign_meta WHERE key=?",
                                        (f"suite_host:{row['suite']}",)).fetchone()
                if not assigned or assigned[0] != host_key:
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
