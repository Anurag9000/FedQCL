#!/usr/bin/env python3
"""Build matched 2,938-pair x M1/M2/M3 Class-IL and Domain-IL ledgers."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"system")]
from campaign_participation import control_plan, wire_diagnostics, wire_offline, wire_review
from audit_task_only_tick_campaign import TICK_AUDIT, campaign_ticks, classify, signal_groups, PRIMARY, CONTROL, STAGES
from build_signal_operator_tick_campaign import METHODS
from incremental_streams import PROTOCOLS
from jsonl_io import read_jsonl, write_jsonl_atomic
from campaign_ledger_identity import preserve_logical_ids

SETTING_FILES={
    "class_il":"CLASS_INCREMENTAL.json",
    "domain_permuted":"DOMAIN_PERMUTED_CIFAR100.json",
    "domain_rotated":"DOMAIN_ROTATED_CIFAR100.json",
}
LEDGER_NAMES={
    "class_il":"class_incremental_signal_operator_2938_m123.jsonl.gz",
    "domain_permuted":"domain_permuted_cifar100_signal_operator_2938_m123.jsonl.gz",
    "domain_rotated":"domain_rotated_cifar100_signal_operator_2938_m123.jsonl.gz",
}
PILOT_PAIRS={(i,op) for i,(op,_) in PRIMARY.items()}
PILOT_PAIRS|={(i,op) for i,(op,_) in CONTROL.items()}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(value) -> str:
    return sha(json.dumps(value,sort_keys=True,separators=(",",":"),default=str).encode())


def implementation_hash() -> str:
    paths=("scripts/campaign_participation.py","scripts/dirichlet_partition.py","scripts/incremental_streams.py","scripts/jsonl_io.py","scripts/build_incremental_campaign.py",
           "scripts/run_incremental_campaign.py","scripts/run_campaign.py","scripts/analyze_incremental_offline.py",
           "scripts/campaign_ledger_identity.py",
           "scripts/incremental_pilot_gate.py",
           "scripts/audit_task_only_tick_campaign.py","scripts/build_signal_operator_tick_campaign.py",
           "scripts/core_suite.py","scripts/selector_naming.py",
           "system/flcore/sync/engine.py","system/flcore/sync/offline_probes.py",
           "system/flcore/sync/incremental_metrics.py","system/flcore/sync/protocol.py",
           "system/flcore/sync/signals.py","system/flcore/sync/tier_a_signals.py","system/flcore/sync/config.py",
           "system/flcore/sync/comparison_registry.py","system/flcore/sync/expanded_registry.py",
           "system/flcore/sync/research_registry.py","system/flcore/sync/backbone.py",
           "system/flcore/sync/bandwidth.py","system/flcore/sync/matched_budget.py",
           "system/flcore/trainmodel/resnet.py")
    return digest({p:sha((ROOT/p).read_bytes()) for p in paths if (ROOT/p).is_file()})


def build(protocol: str, output: Path, source_commit_override: str | None = None):
    if protocol not in PROTOCOLS: raise ValueError(protocol)
    setting_path=ROOT/"configs/sync/settings"/SETTING_FILES[protocol]
    setting=json.loads(setting_path.read_text());setting_hash=sha(setting_path.read_bytes())
    clients, selection_ks = setting["clients"], setting["selection_ks"]
    tasks, windows = setting["tasks"], setting["windows_per_task"]
    rounds, classes = tasks * windows, setting["num_classes"]
    ticks=campaign_ticks()
    audit_hash=sha(TICK_AUDIT.read_bytes())
    source_commit=source_commit_override or subprocess.check_output(
        ["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    if len(source_commit)!=40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("source commit must be a full lowercase Git SHA-1")
    impl_hash=implementation_hash()
    data_root=ROOT/"research_data"/f"{setting['setting_id'].lower()}-seed42-{setting_hash[:12]}"
    result_root=ROOT/"research_results"/f"{setting['setting_id'].lower()}-signal-operator-2938-{source_commit[:12]}-{setting_hash[:10]}"
    jobs=[];audit_rows=[];all_candidate=[]

    def add(stage,kind,semantic,config,command,deps,artifacts):
        jid=digest([protocol,kind,semantic,source_commit,impl_hash,setting_hash])[:16]
        row={"id":jid,"semantic_id":semantic,"stage":stage,"kind":kind,"config":config,
             "command":command,"dependencies":deps,"artifacts":[str(x) for x in artifacts],
             "source_commit":source_commit,"implementation_sha256":impl_hash,
             "setting_sha256":setting_hash,"schema":1}
        jobs.append(row);return jid

    def training_artifact_names():
        names=["final_summary.json","incremental_metrics.json","status.json",
               "communication_events.jsonl","server_metrics.jsonl","server.pt",
               "provenance.json","rounds.jsonl","config.json","decisions.jsonl",
               "report_arrivals.jsonl",*COMM_ARTIFACTS]
        if protocol!="class_il":
            names.append("heldout_test_metrics.json")
        return names

    common_stream={"campaign":setting["setting_id"],"setting_id":setting["setting_id"],
        "protocol":protocol,"seed":42,"clients":clients,"tasks":tasks,"windows":windows,
        "dataset":"cifar100","dataset_root":str(data_root),"stream_spec_sha256":setting_hash}
    gen=add("data","generate",f"{setting['setting_id']}-seed42-generate",common_stream,
        [sys.executable,"scripts/incremental_streams.py","generate","--protocol",protocol,
         "--seed","42","--output",str(data_root),"--download"],[],[data_root/"manifest.json"])
    val=add("data","validate",f"{setting['setting_id']}-seed42-validate",common_stream,
        [sys.executable,"scripts/incremental_streams.py","validate","--protocol",protocol,
         "--seed","42","--output",str(data_root),"--verify-source"],[gen],
         [data_root/"validation_receipt.json"])

    from core_suite import read_core_signal_entries,CORE_RUNTIME_FLAGS
    from selector_naming import canonical_selector_name,selector_dimensions
    from flcore.sync.comparison_registry import native_operators
    from flcore.sync.backbone import BACKBONE
    from flcore.sync.bandwidth import ARTIFACTS as COMM_ARTIFACTS
    by_signal={}
    for entry in read_core_signal_entries(include_research=True):
        by_signal.setdefault(entry["id"].split("-")[0],entry)
    groups=signal_groups()
    protocol_flags=["--sync-incremental-protocol",protocol,"--sync-windowed"]
    run_flags=["--sync-fresh-start","--sync-sketch-dim","2048"]
    train_ids=[]
    for tick in ticks:
        sid=tick["signal_id"];num=int(sid[1:]);op=tick["operator"]
        entry=by_signal.get(sid)
        if entry is None or entry["signal"]!=tick["signal"]:
            raise ValueError(f"signal mapping mismatch: {sid}")
        is_native=op in native_operators(num)
        verdict,reason,condition=classify(num,op,groups[num])
        stage=STAGES[verdict]
        for method,(policy,method_flags) in METHODS.items():
            selector=f"{sid}-{method}~{op}"
            entry_flags=[x for x in entry["flags"] if x not in
              ("--sync-local-reference","last_sync","--sync-bank-reference","aggregate",
               "--sync-peer-transport","central")]
            flags=[*entry_flags,"--sync-comparison",op,"--sync-comparison-view","native",
                   *method_flags,*CORE_RUNTIME_FLAGS]
            dims=selector_dimensions(selector,tick["signal"],method,policy,flags)
            canonical=canonical_selector_name(selector,tick["signal"],method,policy,flags)
            for selection_k in selection_ks:
                semantic=f"{setting['setting_id'].lower()}-seed42-k{selection_k}-signal-{sid}-operator-{op}-{method}"
                out=result_root/semantic
                train_flags=["--sync-incremental-protocol",protocol,"--sync-windowed",
                             *entry_flags,"--sync-comparison",op,"--sync-comparison-view","native",
                             *method_flags,*run_flags]
                cfg={**common_stream,"campaign":"incremental_fcl","incremental_protocol":protocol,
                    "experiment_id":semantic,"legacy_selector_id":selector,
                    "canonical_selector_name":canonical,**dims,"selector_id":canonical,
                    "signal":tick["signal"],"signal_id":sid,"operator":op,
                    "comparison_operator":op,"mechanism":method,"policy":policy,"k":selection_k,
                    "selection_mode":"fixed","threshold":.1,"max_skip":4,"backbone":BACKBONE,
                    "memory":500,"memory_per_client":500,"replay_batch":13,"training_seed":42,
                    "learning_rate":.01,"fresh_start":True,"sketch_dim":2048,"evaluation_split":"validation","rounds":rounds,
                    "flags":train_flags,"selection_timing":"pretrain",
                    "audit_source_sha256":audit_hash,"runtime_compatible":is_native,
                    "runtime_block_reason":None if is_native else "missing native signal/operator dispatch",
                    "audit_verdict":"TICK","audit_reason_code":tick["reason_code"],
                    "scientific_disposition":stage.upper(),"setting_id":setting["setting_id"]}
                command=[sys.executable,"main.py","-data",str(data_root),"-m","resnet18",
                    "-algo","FedAvg","-tasks",str(tasks),"-nb",str(classes),"-nc",str(clients),"-gr",str(rounds-1),
                    "-lbs","13","-lr","0.01","-ls","5","-memory_size","500",
                    "-memory_batch_size","13","-seed","42","--sync-er","--sync-memory-profile",
                    "uniform","--sync-aggregation","complete","--sync-weighting","current",
                    "--sync-local-capture","--sync-policy",policy,"--sync-k",str(selection_k),"--sync-mode",
                    "fixed","--sync-threshold","0.1","--sync-max-skip","4","--sync-checkpoint",
                    "--sync-bandwidth-audit","--sync-charge-control","--sync-audit-references","--sync-wire-format","binary","--sync-eval-split","validation","--sync-output",str(out),
                    *train_flags]
                jid=add(stage,"train",semantic,cfg,command,[val],
                    [out/name for name in training_artifact_names()])
                train_ids.append(jid);all_candidate.append((num,op,method))
                audit_rows.append({"protocol":protocol,"signal_id":sid,"signal":tick["signal"],
                    "operator":op,"mechanism":method,"k":selection_k,"stage":stage,"reason":reason,
                    "condition":condition,"runtime_compatible":is_native})

    controls={}
    for policy,k in control_plan(selection_ks, clients):
        semantic=f"{setting['setting_id'].lower()}-seed42-k{k}-baseline-{policy}"
        out=result_root/semantic
        selector=f"B-{policy.upper()}"
        cfg={**common_stream,"campaign":"incremental_fcl","incremental_protocol":protocol,
             "experiment_id":semantic,"selector_id":selector,"signal":"none","operator":"none",
             "mechanism":"baseline","policy":policy,"k":k,"training_seed":42,
             "memory":500,"evaluation_split":"validation","rounds":rounds,"runtime_compatible":True,
             "learning_rate":.01,"fresh_start":True,"sketch_dim":2048}
        command=[sys.executable,"main.py","-data",str(data_root),"-m","resnet18","-algo","FedAvg",
            "-tasks",str(tasks),"-nb",str(classes),"-nc",str(clients),"-gr",str(rounds-1),"-lbs","13","-lr","0.01",
            "-ls","5","-memory_size","500","-memory_batch_size","13","-seed","42",
            "--sync-er","--sync-memory-profile","uniform","--sync-aggregation","complete",
            "--sync-weighting","current","--sync-local-capture","--sync-incremental-protocol",protocol,
            "--sync-windowed","--sync-policy",policy,"--sync-k",str(k),"--sync-mode","fixed",
            "--sync-threshold","0.1","--sync-max-skip","4","--sync-checkpoint",
            "--sync-bandwidth-audit","--sync-charge-control","--sync-audit-references","--sync-wire-format","binary","--sync-eval-split","validation","--sync-output",str(out),*run_flags]
        if policy=="random":
            command.append("--sync-offline-probes")
            cfg["offline_probes"]=True
        controls[policy, k]=add("controls","train",semantic,cfg,command,[val],[out/name for name in training_artifact_names()])
    for job in jobs:
        if job["stage"]=="pilot":
            k=job["config"]["k"]
            job["dependencies"]=[controls["random",k],controls["oldest",k],controls["full",clients]]
    wire_diagnostics(jobs)
    wire_offline(jobs)
    wire_review(jobs)
    stage_order={"data":0,"controls":1,"pilot":2,"diagnostic":3,"follow-up":4,
                 "offline-only":5,"defer-operator":6,"defer-signal":7}
    jobs.sort(key=lambda j:(stage_order.get(j["stage"],99),j["kind"]!="generate",
                            j.get("config",{}).get("signal_id",""),
                            j.get("config",{}).get("operator",""),
                            j.get("config",{}).get("mechanism","")))
    for order,job in enumerate(jobs,1):job["suite_order"]=order
    output=output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    previous=read_jsonl(output) if output.is_file() else []
    jobs=preserve_logical_ids(jobs,previous)
    write_jsonl_atomic(output, jobs)
    ledger_stem=output.name.removesuffix(".jsonl.gz").removesuffix(".jsonl")
    audit_out=output.with_name(ledger_stem+".audit.csv")
    with audit_out.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(audit_rows[0]), lineterminator="\n");w.writeheader();w.writerows(audit_rows)
    counts=Counter(j["stage"] for j in jobs)
    summary={"protocol":protocol,"setting_id":setting["setting_id"],"ledger":str(output),
        "source_commit":source_commit,"implementation_sha256":impl_hash,"setting_sha256":setting_hash,
        "audit_sha256":audit_hash,"unique_pairs":len(ticks),"selection_ks":selection_ks,"mechanisms":dict(Counter(method for _,_,method in all_candidate)),
        "candidate_training_jobs":len(train_ids)-counts["offline-only"],
        "offline_analysis_jobs":counts["offline-only"],"runtime_enabled_jobs":sum(r["runtime_compatible"] for r in audit_rows),
        "runtime_blocked_jobs":sum(not r["runtime_compatible"] for r in audit_rows),
        "controls":len(controls),"data_jobs":2,"stage_counts":dict(counts),
        "total_ledger_rows":len(jobs),"data_root":str(data_root),"result_root":str(result_root),
        "candidate_audit":str(audit_out)}
    summary_path=output.with_name(ledger_stem+".summary.json")
    summary_path.write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,sort_keys=True,indent=2));return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--protocol",choices=PROTOCOLS,required=True)
    p.add_argument("--output",type=Path)
    p.add_argument("--source-commit",help="pin scientific source provenance independently of this builder checkout")
    a=p.parse_args()
    output=a.output or ROOT/"experiments"/LEDGER_NAMES[a.protocol]
    build(a.protocol,output,a.source_commit)


if __name__=="__main__":main()
