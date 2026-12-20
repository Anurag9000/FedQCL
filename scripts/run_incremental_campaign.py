#!/usr/bin/env python3
"""Preflight or execute one released stage of a Class/Domain-IL ledger."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from build_incremental_campaign import LEDGER_NAMES,SETTING_FILES,build,implementation_hash
from incremental_streams import PROTOCOLS
from campaign_participation import AUTOMATIC_STAGES, validate_participation
from jsonl_io import read_jsonl


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--protocol",choices=PROTOCOLS,required=True)
    p.add_argument("--ledger",type=Path)
    p.add_argument("--stage",default="offline-only")
    p.add_argument("--execute",action="store_true")
    p.add_argument("--device",choices=("cpu","cuda"),default="cuda")
    p.add_argument("--gpu-ids",default="0")
    p.add_argument("--workers",type=int,default=1)
    p.add_argument("--retry-failed",action="store_true")
    a=p.parse_args()
    if a.execute and a.stage not in AUTOMATIC_STAGES:
        p.error(f"{a.stage!r} is outside the automatic stages")
    source_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    current_impl=implementation_hash()
    setting_path=ROOT/"configs/sync/settings"/SETTING_FILES[a.protocol]
    setting=json.loads(setting_path.read_text())
    setting_hash=hashlib.sha256(setting_path.read_bytes()).hexdigest()
    ledger=(a.ledger or ROOT/"research_results"/"incremental-campaign-ledgers"/
            f"{source_commit[:12]}-{current_impl[:12]}-{setting_hash[:12]}"/
            LEDGER_NAMES[a.protocol]).resolve()
    if a.ledger is None and not ledger.exists():
        build(a.protocol,ledger)
    jobs=read_jsonl(ledger)
    stale_commit=any(j.get("source_commit")!=source_commit for j in jobs)
    stale_impl=any(j.get("implementation_sha256")!=current_impl for j in jobs)
    clients,ks=setting["clients"],setting["selection_ks"]
    candidates,controls=validate_participation(jobs,clients,ks)
    counts={m:sum(j["config"].get("mechanism")==m for j in candidates) for m in ("M1","M2","M3")}
    if any(j["setting_sha256"]!=setting_hash for j in jobs):
        raise SystemExit("ledger setting is stale; rebuild it")
    missing=sorted({j["config"].get("runtime_block_reason") for j in candidates if not j["config"].get("runtime_compatible")})
    stage_jobs=[j for j in jobs if j["stage"]==a.stage]
    blocked=[j for j in stage_jobs if j["kind"] in ("train","analysis") and not j["config"].get("runtime_compatible")]
    report={"protocol":a.protocol,"ledger":str(ledger),"candidate_jobs":len(candidates),
        "jobs_by_mechanism":counts,"selection_ks":ks,"controls":len(controls),"unique_candidate_ids":len({j["config"]["experiment_id"] for j in candidates}),
        "ledger_rows":len(jobs),"stage":a.stage,"stage_jobs":len(stage_jobs),
        "stage_runtime_blocked":len(blocked),"all_matrix_runtime_blocked":sum(not j["config"].get("runtime_compatible") for j in candidates),
        "block_reasons":missing,"source_commit_current":not stale_commit,
        "implementation_hash_current":not stale_impl,"execution_requested":a.execute}
    print(json.dumps(report,indent=2))
    if stale_commit or stale_impl: raise SystemExit("ledger provenance is stale; rebuild it")
    if blocked: raise SystemExit(f"stage {a.stage!r} has missing signal/operator runtime dispatches")
    if not a.execute: return 0
    if a.workers<1: raise SystemExit("--workers must be positive")
    cmd=[sys.executable,str(ROOT/"scripts/run_campaign.py"),"--ledger",str(ledger),
         "--stage",a.stage,"--resume","--device",a.device,"--gpu-ids",a.gpu_ids,
         "--workers",str(a.workers)]
    if a.retry_failed: cmd.append("--retry-failed")
    result=subprocess.call(cmd,cwd=ROOT)
    if result or a.stage!="offline-only":
        return result
    stage=cmd.index("--stage")
    del cmd[stage:stage+2]
    return subprocess.call([*cmd,"--pilot-review"],cwd=ROOT)


if __name__=="__main__":raise SystemExit(main())
