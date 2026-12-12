#!/usr/bin/env python3
"""VRAM-admitted persistent dispatcher for one host's assigned Task-IL runs."""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import fcntl
import json
import math
import os
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from run_campaign import artifact_digests, valid


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    os.replace(tmp, path)


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def gpu_rows(indices):
    cmd = ["nvidia-smi", f"--id={','.join(indices)}", "--query-gpu=index,uuid,memory.total,memory.used,memory.free",
           "--format=csv,noheader,nounits"]
    out = subprocess.check_output(cmd, text=True)
    rows = {}
    for line in out.splitlines():
        idx, uuid, total, used, free = [x.strip() for x in line.split(",")]
        rows[idx] = dict(uuid=uuid, total=int(total), used=int(used), free=int(free))
    return rows


def compute_apps():
    out = subprocess.check_output(["nvidia-smi", "--query-compute-apps=pid,gpu_uuid,used_memory",
                                   "--format=csv,noheader,nounits"], text=True)
    rows = []
    for line in out.splitlines():
        try:
            pid, uuid, mib = [x.strip() for x in line.split(",")]
            rows.append((int(pid), uuid, int(mib)))
        except (ValueError, TypeError):
            continue
    return rows


def process_info(pid):
    base = Path("/proc") / str(pid)
    try:
        cmd = (base / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
        status = (base / "status").read_text()
        rss = next(int(line.split()[1]) // 1024 for line in status.splitlines() if line.startswith("VmRSS:"))
        return cmd, rss
    except (OSError, StopIteration, ValueError):
        return "", 0


def process_start_ticks(pid):
    """Linux process start identity, used to avoid adopting a recycled PID."""
    raw = (Path("/proc") / str(pid) / "stat").read_text()
    fields = raw[raw.rfind(")") + 2 :].split()  # fields begin with proc stat field 3
    return int(fields[19])  # field 22: starttime


def process_matches_job(pid, start_ticks, job_id):
    try:
        if process_start_ticks(pid) != start_ticks:
            return False
        cmd, _ = process_info(pid)
        return "run_campaign.py" in cmd and f"--job-id {job_id}" in cmd
    except (OSError, ValueError, IndexError):
        return False


class ExistingProcess:
    """Wait for a run_campaign process adopted after dispatcher restart."""
    def __init__(self, pid, start_ticks, job):
        self.pid = int(pid)
        self.start_ticks = int(start_ticks)
        self.job = job
        self.returncode = None

    def wait(self):
        while process_matches_job(self.pid, self.start_ticks, self.job["id"]):
            time.sleep(2)
        self.returncode = 0 if valid(self.job) else 1
        return self.returncode


def active_memory(active, apps):
    result = {}
    for jid, item in active.items():
        out = str(Path(item["job"]["artifacts"][0]).parent)
        gpu_mib = 0
        rss_mib = 0
        for pid, uuid, used in apps:
            cmd, rss = process_info(pid)
            if out in cmd:
                gpu_mib += used
                rss_mib += rss
        result[jid] = (gpu_mib, rss_mib)
    return result


def available_ram_mib():
    line = next(x for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:"))
    return int(line.split()[1]) // 1024


def vram_fits(free_mib, active_current_mib, active_peak_mib, candidate_peak_mib, margin_mib):
    """Conservative VRAM admission using observed free memory and reservations.

    Active allocations already reflected in ``free_mib`` are not counted twice;
    only each active job's unobserved growth to its measured peak is reserved.
    """
    growth = sum(max(0, peak - current) for current, peak in zip(active_current_mib, active_peak_mib))
    return free_mib >= growth + candidate_peak_mib + margin_mib


def dependency_closure(job, by_id):
    keep = {job["id"]}
    todo = [job["id"]]
    while todo:
        for dep in by_id[todo.pop()]["dependencies"]:
            if dep not in keep:
                keep.add(dep)
                todo.append(dep)
    return [row for row in by_id.values() if row["id"] in keep]


def seed_dependency_status(rows, target, status_path, verified_cache=None):
    state = {}
    for row in rows:
        if row["id"] == target["id"]:
            break
        cached = (verified_cache or {}).get(row["id"], {})
        if cached.get("state") == "VERIFIED_COMPLETE" and cached.get("artifact_sha256"):
            digest = cached["artifact_sha256"]
        else:
            if not valid(row):
                raise RuntimeError("dependency failed production validation: " + row["id"])
            digest = artifact_digests(row)
        state[row["id"]] = {
            "status": "completed", "exit_code": 0, "artifact_sha256": digest,
            "dependency_artifacts": {dep: state[dep]["artifact_sha256"] for dep in row["dependencies"]},
        }
    atomic_json(status_path, state)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--attempt-root", type=Path, required=True)
    p.add_argument("--python", required=True)
    p.add_argument("--gpus", required=True, help="GPU indices, comma-separated")
    p.add_argument("--profile-seconds", type=int, default=300)
    p.add_argument("--initial-peak-mib", type=int, default=2048)
    p.add_argument("--vram-margin-mib", type=int, default=1024)
    p.add_argument("--initial-host-peak-mib", type=int, default=4096)
    p.add_argument("--host-margin-mib", type=int, default=4096)
    a = p.parse_args()
    lock_path = a.state.with_suffix(a.state.suffix + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_handle = lock_path.open("w")
    try:
        fcntl.flock(lock_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        raise RuntimeError(f"another dispatcher owns this host state: {lock_path}") from exc
    gpus = [x.strip() for x in a.gpus.split(",") if x.strip()]
    rows = read_rows(a.ledger)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if any(row["source_commit"] != commit for row in rows):
        raise ValueError(f"ledger source {rows[0]['source_commit']} does not match checkout {commit}")
    by_id = {row["id"]: row for row in rows}
    trains = [row for row in rows if row["kind"] == "train"]
    deps = [row for row in rows if row["kind"] != "train"]
    state = json.loads(a.state.read_text()) if a.state.exists() else {}
    state.update({"host": os.uname().nodename, "mode": "ACTIVE_ADMISSION", "ledger": str(a.ledger), "updated_at": now()})
    state.setdefault("jobs", {})
    for row in rows:
        state["jobs"].setdefault(row["id"], {"kind": row["kind"], "state": "PENDING", "attempt": 0,
                                                "host": os.uname().nodename, "gpu_index": row.get("gpu_index")})
    atomic_json(a.state, state)

    # Dataset plans are independent. Prepare every plan concurrently, with each
    # generation followed by its own complete inventory validation.
    generate_jobs = [row for row in deps if row["kind"] == "generate"]
    validators = {row["dependencies"][0]: row for row in deps if row["kind"] == "validate"}

    def prepare(gen):
        val = validators[gen["id"]]
        for job in (gen, val):
            if valid(job):
                continue
            log = a.attempt_root / "dependency_logs" / (job["id"] + ".log")
            log.parent.mkdir(parents=True, exist_ok=True)
            command = list(job["command"])
            command[0] = a.python
            with log.open("a") as handle:
                handle.write(f"\nSTART {now()} {shlex.join(command)}\n")
                handle.flush()
                rc = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT).returncode
            if rc or not valid(job):
                raise RuntimeError(f"dependency {job['id']} failed validation (exit {rc}); inspect {log}")
        return gen, val

    def dependency_was_verified(job):
        """Reuse a prior verified dependency after an interruption.

        Dataset preparation is read-only after it completes. A prior state row
        includes the artifact digests, so restarting the dispatcher need not
        re-read every CIFAR shard merely to rediscover the same receipt.
        """
        cached = state["jobs"].get(job["id"], {})
        return cached.get("state") == "VERIFIED_COMPLETE" and bool(cached.get("artifact_sha256"))

    state["dependency_total"] = len(deps)
    state["training_total"] = len(trains)
    state["preparation_started_at"] = now()
    atomic_json(a.state, state)
    with futures.ThreadPoolExecutor(max_workers=max(1, len(generate_jobs))) as pool:
        prep_futures = {
            pool.submit(prepare, gen): gen
            for gen in generate_jobs
            if not (dependency_was_verified(gen) and dependency_was_verified(validators[gen["id"]]))
        }
        for future in futures.as_completed(prep_futures):
            gen = prep_futures[future]
            try:
                generated, validated = future.result()
                for job in (generated, validated):
                    state["jobs"][job["id"]].update(state="VERIFIED_COMPLETE", exit_code=0, verified_at=now(),
                                                       artifact_sha256=artifact_digests(job))
                atomic_json(a.state, state)
            except Exception as exc:
                state["jobs"][gen["id"]].update(state="FAILED", error=repr(exc), finished_at=now())
                atomic_json(a.state, state)
                raise
    for dep in deps:
        if dependency_was_verified(dep):
            continue
        if not valid(dep):
            raise RuntimeError("unverified dataset dependency after preparation: " + dep["id"])
        state["jobs"][dep["id"]].update(state="VERIFIED_COMPLETE", verified_at=now(), artifact_sha256=artifact_digests(dep))
    state["preparation_finished_at"] = now()
    atomic_json(a.state, state)

    ordered_trains = sorted(trains, key=lambda x: (x["config"]["family"], x["config"]["experiment_id"], x["config"]["seed"]))
    pending = {}
    active = {}
    gpu_peak = {gpu: a.initial_peak_mib for gpu in gpus}
    host_peak = a.initial_host_peak_mib
    profiled = {gpu: False for gpu in gpus}
    first_started = {}
    process_pool = futures.ThreadPoolExecutor(max_workers=max(1, len(trains)))
    # A dispatcher restart must not duplicate work already training in its
    # persistent child process. Re-adopt live run_campaign PIDs from the state
    # ledger and monitor them until their terminal artifacts can be validated.
    for job in ordered_trains:
        jid = job["id"]
        old = state["jobs"][jid]
        if old.get("state") == "RUNNING":
            pid = old.get("process_id")
            try:
                live_ticks = process_start_ticks(pid)
                saved_ticks = old.get("process_start_ticks", live_ticks)
            except (OSError, TypeError, ValueError, IndexError):
                live_ticks = saved_ticks = None
            if (pid is not None and live_ticks is not None and live_ticks == saved_ticks
                    and process_matches_job(pid, live_ticks, jid)):
                proc = ExistingProcess(pid, live_ticks, job)
                started = datetime.fromisoformat(old["launched_at"]).timestamp()
                gpu = str(old["gpu_index"])
                active[jid] = {"job": job, "proc": proc,
                               "future": process_pool.submit(proc.wait), "gpu": gpu,
                               "attempt_id": old.get("attempt_id", f"{jid}-adopted"),
                               "started_at": started, "log": old["log"],
                               "ledger": old["ledger"]}
                first_started.setdefault(gpu, started)
                continue
            if valid(job):
                old.update(state="VERIFIED_COMPLETE", exit_code=0, verified_at=now(),
                           artifact_sha256=artifact_digests(job))
            else:
                old.update(state="NEEDS_AUDIT", failure_class="ORPHANED_OR_UNMATCHED_PROCESS",
                           failure_evidence={"process_id": pid, "process_start_ticks": saved_ticks})
            atomic_json(a.state, state)
            continue
        if old.get("state") == "VERIFIED_COMPLETE":
            if valid(job):
                continue
            old.update(state="NEEDS_AUDIT", failure_class="COMPLETION_ARTIFACTS_INVALID")
            atomic_json(a.state, state)
            continue
        if old.get("state") in ("FAILED", "NEEDS_AUDIT"):
            continue
        pending[jid] = job

    state["training_started_at"] = now()
    atomic_json(a.state, state)

    def launch(job, gpu):
        jid = job["id"]
        attempt = state["jobs"][jid].get("attempt", 0) + 1
        attempt_id = f"{jid}-a{attempt:02d}"
        work = a.attempt_root / "attempts" / attempt_id
        work.mkdir(parents=True, exist_ok=True)
        ledger = work / "job_ledger.jsonl"
        closure = dependency_closure(job, by_id)
        ledger.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in closure))
        status_path = ledger.with_suffix(".status.json")
        seed_dependency_status(closure, job, status_path, state["jobs"])
        log = work / "runner.log"
        command = [a.python, str(ROOT / "scripts" / "run_campaign.py"), "--ledger", str(ledger),
                   "--job-id", jid, "--resume", "--workers", "1", "--gpu-id", gpu, "--device", "cuda"]
        with log.open("a") as handle:
            handle.write(f"\nSTART {now()} {shlex.join(command)}\n")
            handle.flush()
            proc = subprocess.Popen(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True)
        future = process_pool.submit(proc.wait)
        active[jid] = {"job": job, "proc": proc, "future": future, "gpu": gpu,
                       "attempt_id": attempt_id, "started_at": time.time(), "log": str(log), "ledger": str(ledger)}
        try:
            start_ticks = process_start_ticks(proc.pid)
        except (OSError, ValueError, IndexError):
            start_ticks = 0
        state["jobs"][jid].update(state="RUNNING", attempt=attempt, attempt_id=attempt_id,
                                   process_id=proc.pid, process_start_ticks=start_ticks,
                                   gpu_index=gpu, launched_at=now(), log=str(log), ledger=str(ledger))
        first_started.setdefault(gpu, time.time())
        atomic_json(a.state, state)

    while pending or active:
        completed = [jid for jid, item in active.items() if item["future"].done()]
        for jid in completed:
            item = active.pop(jid)
            rc = item["proc"].returncode
            job = item["job"]
            if rc == 0 and valid(job):
                state["jobs"][jid].update(state="VERIFIED_COMPLETE", exit_code=0, finished_at=now(),
                                           verified_at=now(), artifact_sha256=artifact_digests(job))
                profiled[item["gpu"]] = True
            else:
                logtext = Path(item["log"]).read_text(errors="replace")[-12000:]
                oom = "out of memory" in logtext.lower() or "cuda oom" in logtext.lower()
                state["jobs"][jid].update(state="RETRY_READY" if oom else "FAILED", exit_code=rc,
                                           finished_at=now(), failure_evidence=item["log"], failure_class="CUDA_OOM" if oom else "NON_OOM")
                if oom:
                    gpu_peak[item["gpu"]] = max(gpu_peak[item["gpu"]] * 2, 4096)
                    pending = {jid: job, **pending}
                else:
                    state["jobs"][jid]["error_tail"] = logtext[-2000:]
            atomic_json(a.state, state)

        gpus_now = gpu_rows(gpus)
        apps = compute_apps()
        current_by_job = active_memory(active, apps)
        for gpu in gpus:
            rows_on_gpu = [(jid, item) for jid, item in active.items() if item["gpu"] == gpu]
            for jid, item in rows_on_gpu:
                gpu_now, host_now = current_by_job.get(jid, (0, 0))
                if gpu_now:
                    gpu_peak[gpu] = max(gpu_peak[gpu], int(math.ceil(gpu_now * 1.20)))
                if host_now:
                    host_peak = max(host_peak, int(math.ceil(host_now * 1.20)))
                out = Path(item["job"]["artifacts"][0]).parent
                progress = out / "rounds.jsonl"
                if time.time() - item["started_at"] >= a.profile_seconds and progress.exists() and progress.stat().st_size:
                    profiled[gpu] = True

        launched_any = False
        for jid, job in list(pending.items()):
            out = Path(job["artifacts"][0]).parent
            if valid(job):
                state["jobs"][jid].update(state="VERIFIED_COMPLETE", verified_at=now(), artifact_sha256=artifact_digests(job))
                pending.pop(jid)
                atomic_json(a.state, state)
                continue
            eligible = True
            for dep in job["dependencies"]:
                if not dependency_was_verified(by_id[dep]) and not valid(by_id[dep]):
                    eligible = False
                    break
            if not eligible:
                continue
            # A newly observed run profiles each GPU for five minutes before
            # increasing same-device concurrency.
            gpu_choice = None
            candidates = sorted(gpus, key=lambda g: gpus_now[g]["free"], reverse=True)
            for gpu in candidates:
                on_gpu = [(k, v) for k, v in active.items() if v["gpu"] == gpu]
                if not profiled[gpu] and on_gpu:
                    continue
                mem = gpus_now[gpu]
                if not vram_fits(
                    mem["free"],
                    [current_by_job.get(k, (0, 0))[0] for k, _ in on_gpu],
                    [gpu_peak[gpu]] * len(on_gpu),
                    gpu_peak[gpu],
                    a.vram_margin_mib,
                ):
                    continue
                ram_avail = available_ram_mib()
                ram_growth = sum(max(0, host_peak - current_by_job.get(k, (0, 0))[1]) for k in active)
                if ram_avail < ram_growth + host_peak + a.host_margin_mib:
                    continue
                gpu_choice = gpu
                break
            if gpu_choice is None:
                continue
            launch(job, gpu_choice)
            pending.pop(jid)
            launched_any = True
            # Refresh capacity before considering the next launch.
            gpus_now = gpu_rows(gpus)
            apps = compute_apps()
            current_by_job = active_memory(active, apps)

        state["updated_at"] = now()
        state["active_count"] = len(active)
        state["pending_training"] = len(pending)
        state["profiled_gpus"] = sorted(g for g, yes in profiled.items() if yes)
        state["gpu_memory_mib"] = gpus_now
        state["peak_estimate_mib"] = gpu_peak
        state["host_available_mib"] = available_ram_mib()
        state["capacity_blocked"] = bool(pending) and not launched_any and all(profiled.values())
        state["mode"] = "ACTIVE_ADMISSION" if launched_any or not state["capacity_blocked"] else "WAITING_FOR_CAPACITY"
        atomic_json(a.state, state)

        if active:
            # Sample memory frequently while profiling or filling devices. Once
            # all currently admissible work is launched, wait ten minutes or
            # until a process exits; that exit immediately reopens admission.
            timeout = (5 if not all(profiled.values()) else 20) if state["mode"] == "ACTIVE_ADMISSION" else 600
            futures.wait([item["future"] for item in active.values()], timeout=timeout,
                         return_when=futures.FIRST_COMPLETED)
        elif pending:
            # No training process is active. Recheck externally occupied VRAM
            # at the normal ten-minute interval; no worker is artificially capped.
            time.sleep(600)

    failed = [jid for jid in trains if state["jobs"][jid["id"]]["state"] not in ("VERIFIED_COMPLETE",)]
    terminal_status = "ALL_TRAINING_VERIFIED" if not failed else "ATTENTION_REQUIRED"
    state.update(status=terminal_status, finished_at=now(), mode="COMPLETE" if not failed else "ATTENTION_REQUIRED",
                 pending_training=0, active_count=0, unresolved_training=[j["id"] for j in failed])
    atomic_json(a.state, state)
    print(json.dumps({"status": state["status"], "training_verified": sum(state["jobs"][x["id"]]["state"] == "VERIFIED_COMPLETE" for x in trains),
                      "training_total": len(trains), "unresolved_training": state["unresolved_training"], "state": str(a.state)}))
    process_pool.shutdown(wait=True)


if __name__ == "__main__":
    main()
