#!/usr/bin/env python3
"""Dependency-aware campaign execution with exclusive device slots and artifact checks."""
import argparse,concurrent.futures as futures,hashlib,json,os,shlex,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from jsonl_io import read_jsonl, write_jsonl_atomic

# The campaign source pins scientific behavior. Later commits may change the
# coordinator, receipts, validators, or documentation without changing that
# behavior. Keep this allowlist aligned with incremental_fleet_worker.
ORCHESTRATION_ONLY_FILES = {
    "docs/CONTINUOUS_MULTI_HOST_CAMPAIGN_GOAL.md",
    "docs/FEDQCL_GPU_CAMPAIGN_RUNBOOK.md",
    "docs/MULTI_HOST_INCREMENTAL_CAMPAIGN_GOAL_LEDGER.md",
    # Machine-generated transfer and checkpoint receipts are provenance, not
    # scientific implementation inputs. Their addition must not invalidate
    # fingerprints recorded by the active campaign's earlier runtime commits.
    "docs/h100-checkpoint-resume-evidence-20261224.json",
    "docs/h100-gpu1-verified-transfer-manifest-20261224.json",
    "docs/h100-gpu1-verified-transfer-receipt-20261224.json",
    "docs/h100-verified-non-gpu1-transfer-manifest-20261224.json",
    "docs/l40-interrupted-rerun-transfer-manifest-20261224.json",
    "docs/mtech-verified-transfer-manifest-20261224.json",
    "docs/v100-verified-transfer-manifest-20261224.json",
    "scripts/incremental_fleet_coordinator.py",
    "scripts/incremental_fleet_ledger.py",
    "scripts/incremental_fleet_worker.py",
    "scripts/run_campaign.py",
    "scripts/build_signal_operator_tick_campaign.py",
    "scripts/build_incremental_campaign.py",
    "scripts/run_all_incremental_campaigns.py",
    "tests/test_incremental_fleet_coordinator.py",
    "tests/test_incremental_fleet_ledger.py",
    "tests/test_incremental_fleet_worker.py",
    "tests/test_comparison_axis.py",
    "tests/test_task_il.py",
    "tests/test_task_il_joint.py",
    "tests/test_research_expansion.py",
    "experiments/incremental_campaign_global_priority.jsonl",
    "experiments/incremental_campaign_released.jsonl",
    "experiments/signal_operator_tick_2938_m123.jsonl.gz",
    "experiments/class_incremental_signal_operator_2938_m123.jsonl.gz",
    "experiments/domain_permuted_cifar100_signal_operator_2938_m123.jsonl.gz",
    "experiments/domain_permuted_cifar100_signal_operator_2938_m123.summary.json",
    "experiments/domain_rotated_cifar100_signal_operator_2938_m123.jsonl.gz",
    "experiments/domain_rotated_cifar100_signal_operator_2938_m123.summary.json",
    "experiments/class_incremental_signal_operator_2938_m123.summary.json",
    "experiments/signal_operator_tick_2938_m123.summary.json",
}


def runtime_relevant_changes(changed_paths):
    """Keep generated artifacts out of the source-compatibility decision.

    Campaign rows, dataset manifests, and result artifacts are validated by
    their own signatures and receipts. Later commits that only record those
    artifacts must not make an otherwise compatible runtime appear to change
    scientific code. Source and environment configuration files remain gated.
    """
    root_configs = {
        "pyproject.toml", "setup.py", "setup.cfg", "requirements.txt",
        "environment.yml", "environment.yaml", "Pipfile", "Pipfile.lock",
    }
    relevant = set()
    for raw_path in changed_paths:
        path = str(raw_path).replace("\\", "/")
        name = Path(path).name
        if (path.startswith(("scripts/", "system/", "config/", "configs/"))
                or path.endswith((".py", ".sh"))
                or name in root_configs
                or (name.startswith("requirements") and name.endswith(".txt"))):
            relevant.add(path)
    return relevant


def campaign_runtime_compatible(source_commit, runtime_commit):
    """Allow newer orchestration commits while keeping scientific code pinned."""
    if (not isinstance(source_commit, str) or len(source_commit) != 40
            or any(character not in "0123456789abcdef" for character in source_commit)
            or not isinstance(runtime_commit, str) or len(runtime_commit) != 40
            or any(character not in "0123456789abcdef" for character in runtime_commit)):
        return False
    if source_commit == runtime_commit:
        return True
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", source_commit, runtime_commit],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if ancestor.returncode != 0:
        return False
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", source_commit, runtime_commit],
        cwd=ROOT, text=True,
    ).splitlines()
    return not (runtime_relevant_changes(changed) - ORCHESTRATION_ONLY_FILES)

def sha_file(path):
    digest=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):digest.update(chunk)
    return digest.hexdigest()

def artifact_digests(job):
    return {p:sha_file(p) for p in job["artifacts"]}

def verify_controlled_source(root,config):
    """Validate the entire immutable source, including shard bytes, on reuse."""
    root=Path(root)
    manifest=json.loads((root/"manifest.json").read_text())
    payload={k:v for k,v in manifest.items() if k!="manifest_id"}
    if hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()!=manifest["manifest_id"]:return False
    if manifest.get("controlled_stream_sha256")!=config["stream_spec_sha256"]:return False
    if (manifest.get("dataset"),manifest.get("seed"),manifest.get("clients"))!=(config["dataset"],config["partition_seed"],config["clients"]):return False
    spec=manifest["controlled_stream"]
    expected={f"task_{t}/{split}/{i}.npz" for t in range(spec["tasks"]) for split in ("train","validation","test") for i in range(spec["clients"])}
    if manifest.get("public_probe_per_class",0):expected.update(f"task_{t}/public_probe/0.npz" for t in range(spec["tasks"]))
    if set(manifest["shards"])!=expected:return False
    return all(sha_file(root/name)==h for name,h in manifest["shards"].items())

def valid(job):
    if not all(Path(x).is_file() for x in job["artifacts"]):return False
    try:
        if job["kind"]=="calibration":
            from compact_calibration import prefix_valid
            return prefix_valid(job)
        if job["kind"]=="analysis" and job["config"].get("scope")=="compact_calibration":
            from compact_calibration import calibration_valid
            return calibration_valid(job)
        if job["kind"]=="generate" and job["config"].get("controlled_stream"):
            return verify_controlled_source(Path(job["artifacts"][0]).parent,job["config"])
        if job["kind"]=="validate":
            receipt=json.loads(Path(job["artifacts"][0]).read_text())
            root=Path(job["artifacts"][0]).parent
            manifest=json.loads((root/"manifest.json").read_text())
            if job.get("config",{}).get("plan_id") is not None:
                # A matching receipt and manifest ID do not prove that the
                # shard files still match the manifest. Revalidate every shard
                # before reusing a private Task-IL dataset dependency.
                from task_il_data import validate as validate_task_il
                checked=validate_task_il(root,manifest["plan"])
                return (checked==receipt and checked["valid"]
                        and checked["plan_id"]==job["config"]["plan_id"])
            if job["config"].get("controlled_stream"):
                if not receipt.get("source_verified") or receipt.get("verified_source_examples")!=60000:return False
                from build_ground_truth import verify_bundle
                import hashlib
                if hashlib.sha256(json.dumps({k:v for k,v in manifest.items() if k!="manifest_id"},sort_keys=True).encode()).hexdigest()!=manifest["manifest_id"]:return False
                if not verify_controlled_source(root,job["config"]) or not verify_bundle(root,receipt):return False
            return receipt["valid"] and receipt["manifest_id"]==manifest["manifest_id"]
        if job["kind"]=="analysis" and job["config"].get("campaign")=="task_il_joint":
            receipt=json.loads(Path(job["artifacts"][0]).read_text())
            return receipt["completed"]==receipt["expected"]==job["config"]["expected_training"] and receipt["incomplete"]==0
        if job["kind"]=="analysis" and job["config"].get("scope")=="shift_alarm_analysis":
            from shift_alarm_campaign import ids,SELECTORS,SETTINGS,CAL_SEEDS,TEST_SEEDS
            r=json.loads(Path(job["artifacts"][0]).read_text())
            return r["schema"]==1 and set(r["ids"])==ids()==set(job["config"]["expected_ids"]) and r["training_runs"]==len(ids())==job["config"]["expected_training"] and r["calibration_seeds"]==list(CAL_SEEDS) and r["evaluation_seeds"]==list(TEST_SEEDS) and len(r["results"])==len(SELECTORS)*len(SETTINGS)
        if job["kind"]=="analysis" and job["config"].get("scope") in ("shift_domain_analysis","shift_intervention_analysis","shift_budget_analysis"):
            if job["config"]["scope"]=="shift_budget_analysis":
                from shift_budget_campaign import ids,SETTINGS,SEEDS
            elif job["config"]["scope"]=="shift_intervention_analysis":
                from intervention_campaign import ids,SETTINGS,SEEDS
            else:
                from shift_domain_campaign import ids,SETTINGS,SEEDS
            if job["config"]["scope"]=="shift_intervention_analysis":
                harm=[json.loads(l) for l in Path(job["artifacts"][4]).read_text().splitlines()]
                expected={(eid,10*t+w) for eid in ids() for t in range(5) for w in (3,6)}
                if len(harm)!=len(expected) or {(v["experiment"],v["round"]) for v in harm}!=expected:return False
                if any(v["post_onset"]!=(v["round"]%10>=5) for v in harm):return False
                extra=json.loads(Path(job["artifacts"][5]).read_text())
                if extra["schema"]!=1 or extra["training_runs"]!=len(ids()) or set(extra["ids"])!=ids():return False
                if not extra["functional_pca"] or not extra["variance"] or not extra["forward_transfer"] or not extra["complementarity"] or not extra["intervention_support_audit"]:return False
            r=json.loads(Path(job["artifacts"][1]).read_text())
            return r["schema"]==1 and set(r["ids"])==ids()==set(job["config"]["expected_ids"]) and r["training_runs"]==len(r["results"])==len(ids())==job["config"]["expected_training"] and {v["experiment_id"] for v in r["results"]}==ids() and r["matched_groups"]==len(SETTINGS)*len(SEEDS)
        if job["kind"]=="analysis" and job["config"].get("scope")=="final_research_validation":
            from final_research_analysis import synthetic
            return json.loads(Path(job["artifacts"][0]).read_text())==synthetic(job["config"]["seed"])
        if job["kind"]=="analysis" and job["config"].get("scope")=="reparameterization_control":
            from reparameterization_control import evaluate
            return json.loads(Path(job["artifacts"][0]).read_text())==evaluate(job["config"]["checkpoint"],job["config"]["data_root"])
        if job["kind"]=="analysis" and job["config"].get("scope")=="shift_synthetic_benchmark":
            from shift_benchmark import benchmark
            return json.loads(Path(job["artifacts"][0]).read_text())==benchmark(job["config"]["seed"])
        if job["kind"]=="analysis" and job["config"].get("scope")=="research_synthetic_validation":
            from research_validation import synthetic
            return json.loads(Path(job["artifacts"][0]).read_text())==synthetic(job["config"]["seed"])
        if job["kind"]=="analysis" and job["config"].get("scope")=="utility_archive":
            from archive_utility_audit import valid as archive_valid
            return archive_valid(job)
        if job["kind"]=="analysis" and job["config"].get("scope")=="utility_calibration":
            if str(ROOT/"system") not in sys.path:sys.path.insert(0,str(ROOT/"system"))
            from flcore.sync.utility_calibration import load_model
            from fit_utility import fit_jobs
            model=load_model(job["artifacts"][0])
            return model==fit_jobs(job["config"]["source_jobs"],job["config"].get("model_kind","ridge"))
        if job["kind"]=="analysis" and job["config"].get("scope")=="utility_analysis":
            from utility_campaign import cases
            result=json.loads(Path(job["artifacts"][0]).read_text())
            from utility_campaign import training_id
            return result["training_runs"]==len(result["results"])==len(cases())==job["config"]["expected_training"] and {x["experiment_id"] for x in result["results"]}=={training_id(x) for x in cases()}
        if job["kind"]=="analysis" and job["config"].get("scope")=="compact_shortlist":
            from compact_campaign import shortlist_valid
            return shortlist_valid(job)
        if job["kind"]=="analysis" and job["config"].get("scope")=="controlled_compact":
            from campaign_matrix import CATALOG
            from compact_campaign import compact_ids
            cfg=job["config"];result=json.loads(Path(job["artifacts"][1]).read_text());rows=result["results"]
            receipt=json.loads(Path(cfg["shortlist"]).read_text())
            return (sha_file(CATALOG)==cfg["catalog_sha256"] and len(rows)==result["training_runs"]==cfg["expected_training"] and {x["experiment_id"] for x in rows}==compact_ids(receipt["finalists"],include_scale=True)==set(cfg["expected_ids"]) and result["matched_groups"]==7 and result["dataset_groups"]==25)
        if job["kind"]=="analysis" and job["config"].get("scope")=="controlled_comprehensive":
            from campaign_matrix import expected_ids,CATALOG
            result=json.loads(Path(job["artifacts"][1]).read_text());rows=result["results"]
            return (sha_file(CATALOG)==job["config"]["catalog_sha256"] and len(rows)==result["training_runs"]==job["config"]["expected_training"] and {x["experiment_id"] for x in rows}==expected_ids(job["config"].get("comparison_axis",False),job["config"].get("comparison_screen",False),job["config"].get("comparison_shard")) and result["matched_groups"]==(1 if job["config"].get("comparison_screen") or job["config"].get("comparison_shard") else 72))
        if job["kind"]=="analysis" and job["config"].get("scope")=="signal_matrix":
            from core_suite import read_core_signal_entries,CORE_SIGNAL_COUNT
            result=json.loads(Path(job["artifacts"][1]).read_text())
            expected={x["id"]:(x["signal"],x["method"]) for x in read_core_signal_entries()}
            rows=result["results"]
            return len({x.get("ground_truth_hash") for x in rows})==1 and all(x.get("ground_truth_hash") for x in rows) and result["training_runs"]==len(rows)==CORE_SIGNAL_COUNT and {x.get("legacy_selector_id",x["selector_id"]):(x["signal"],x["mechanism"]) for x in rows}==expected
        if job["kind"]=="analysis" and job["config"].get("scope")=="incremental_offline_replay":
            config=job["config"]
            result=json.loads(Path(job["artifacts"][0]).read_text())
            rows=result["rounds"]
            return (result["schema"]==1 and result["scope"]=="frozen_random_control"
                    and result["signal"]==config["legacy_signal_family_id"]
                    and result["operator"]==config["comparison_operator"]
                    and result["policy"]==config["policy"] and result["k"]==config["k"]
                    and [row["round"] for row in rows]==list(range(config["rounds"]))
                    and any(row["reports"]>0 for row in rows))
        if job["kind"]!="train":return True
        out=Path(job["artifacts"][0]).parent
        summary=json.loads((out/"final_summary.json").read_text())
        status=json.loads((out/"status.json").read_text())
        events=[json.loads(l) for l in (out/"communication_events.jsonl").read_text().splitlines()]
        metrics=[json.loads(l) for l in (out/"server_metrics.jsonl").read_text().splitlines()]
        rounds=[json.loads(l) for l in (out/"rounds.jsonl").read_text().splitlines()]
        provenance=json.loads((out/"provenance.json").read_text())
        from sys import path as import_path
        system_path=str(ROOT/"system")
        if system_path not in import_path:import_path.insert(0,system_path)
        from flcore.sync.backbone import BACKBONE
        if summary.get("backbone")!=BACKBONE or provenance.get("backbone")!=BACKBONE:return False
        resolved_config=json.loads((out/"config.json").read_text())
        if resolved_config.get("backbone")!=BACKBONE:return False
        if "--sync-offline-probes" in job["command"]:
            from flcore.sync.offline_probes import PROBE_VIEWS
            if not resolved_config.get("sync_offline_probes") or not all(
                set(row.get("offline_reports", {}))=={str(client) for client in row["available"]}
                and all(set(value)==PROBE_VIEWS.keys() for value in row["offline_reports"].values())
                for row in rounds
            ):return False
        incremental=job.get("config",{}).get("incremental_protocol")
        if incremental:
            # Class-IL and Domain-IL share the research engine but have a
            # different label/head contract from the Task-IL campaign below.
            # Validate their own provenance and terminal metrics before
            # falling through to Task-IL-specific selector checks.
            if status.get("status")!="completed":return False
            if resolved_config.get("sync_incremental_protocol")!=incremental:return False
            if resolved_config.get("dataset_manifest_id") is None:return False
            if len(rounds)!=50 or [r.get("round") for r in rounds]!=list(range(50)):return False
            if not incremental_metrics_use_validation(metrics,summary,resolved_config):return False
            incremental_metrics=json.loads((out/"incremental_metrics.json").read_text())
            if incremental=="class_il":
                # Class-IL has no valid held-out test result until its test
                # image/label alignment is independently repaired and
                # regenerated. Its reportable metrics come from validation.
                if (out/"heldout_test_metrics.json").exists():return False
                if any(key.startswith("test_") for key in summary):return False
                if summary.get("evaluation_split")!="validation":return False
                if resolved_config.get("sync_eval_split")!="validation":return False
            else:
                held=json.loads((out/"heldout_test_metrics.json").read_text())
                if held.get("evaluation_split")!="test" or len(held.get("rows",[]))!=5:return False
                if sum(row.get("count",0) for row in held["rows"])!=50000:return False
                if any(row.get("count")!=10000 for row in held["rows"]):return False
                if any(len(row.get("class_counts",[]))!=100 or len(row.get("class_correct",[]))!=100
                       for row in held["rows"]):return False
            for key in ("average_accuracy","first_task_average_accuracy","average_forgetting",
                        "first_task_forgetting","lowest_class_accuracy"):
                if key not in incremental_metrics or key not in summary:return False
                if summary[key]!=incremental_metrics[key]:return False
            if (provenance.get("dataset_manifest_id") is not None and
                    resolved_config.get("dataset_manifest_id")!=provenance.get("dataset_manifest_id")):
                return False
            return True
        if job["config"].get("campaign")=="utility":
            from utility_campaign import verify as verify_utility
            if not verify_utility(job,out,resolved_config,summary,rounds,metrics,events):return False
        if job["config"].get("mechanism"):
            cfg=job["config"]
            from core_suite import read_core_signal_entries,CORE_RUNTIME_FLAGS
            selector=cfg.get("legacy_selector_id",cfg.get("selector_id",cfg["experiment_id"]))
            baseline=cfg["mechanism"]=="baseline"
            from research_methodologies import resolve_selector
            entry=resolve_selector(selector) if not baseline else None
            if baseline:
                from campaign_matrix import BASELINES
                matched=cfg.get("selection_mode") in ("matched_count","matched_bytes")
                if matched:
                    if cfg["policy"]!="random" or not selector.startswith(("B-COUNT-","B-BYTES-")) or cfg["signal"]!="none":return False
                elif selector not in BASELINES or cfg["policy"]!=BASELINES[selector] or cfg["signal"]!="none":return False
                entry={"policy":cfg["policy"],"flags":[],"method":"baseline","signal":"none"}
            if entry is None:return False
            if (cfg["signal"],cfg["mechanism"],cfg["policy"])!=(entry["signal"],entry["method"],entry["policy"]):return False
            flags=entry["flags"];expected={"sync_policy":entry["policy"],"sync_mode":"fixed" if cfg.get("selection_mode") in ("matched_count","matched_bytes") else cfg.get("selection_mode","fixed"),"sync_threshold":cfg.get("threshold",.1),"sync_k":cfg["k"],"sync_max_skip":cfg.get("max_skip",4),"seed":cfg["training_seed"],
                "num_clients":cfg["clients"],"tasks":5,"num_classes":20,"global_rounds":49,"local_epochs":5,"batch_size":13,
                "memory_size":cfg["memory"],"memory_batch_size":13,"local_learning_rate":cfg.get("learning_rate",.005),"sync_eval_split":"validation"}
            for pos,flag in enumerate(flags):
                if flag=="--sync-native-space":expected["sync_native_space"]=True
                elif flag in ("--sync-observation-size","--sync-min-observation","--sync-sketch-dim","--sync-research-quantiles","--sync-label-delay"):expected[flag[2:].replace("-","_")]=int(flags[pos+1])
                elif flag.startswith("--"):expected[flag[2:].replace("-","_")]=flags[pos+1]
            expected.update({flag[2:].replace("-","_"):True for flag in CORE_RUNTIME_FLAGS})
            if cfg.get("all_subsets"):expected["sync_all_subsets"]=True
            if cfg.get("forward_transfer_audit"):expected["sync_forward_transfer_audit"]=True
            if cfg.get("complementarity_audit"):expected["sync_complementarity_audit"]=True
            if entry["method"]=="M3" and not resolved_config.get("sync_m3_protocol"):
                expected["sync_peer_transport"]="direct"  # historical source-bound runs
            if any(resolved_config.get(k)!=v for k,v in expected.items()):return False
            if cfg.get("forward_transfer_audit"):
                from flcore.sync.research_control_receipts import verify_forward
                verify_forward(rounds,cfg["tasks"],cfg["rounds"]//cfg["tasks"])
            if cfg.get("complementarity_audit"):
                from flcore.sync.research_control_receipts import verify_complementarity
                verify_complementarity(rounds,cfg["counterfactual_rounds"],cfg["clients"])
            from flcore.sync.bandwidth import verify_artifacts
            verify_artifacts(out,events,rounds,cfg["clients"],summary,cfg["policy"])
            from flcore.sync.matched_budget import verify_match,verify_source_plan
            if cfg.get("selection_mode") in ("matched_count","matched_bytes"):
                verify_match(cfg["source_output"],out,cfg["selection_mode"],cfg["training_seed"],cfg.get("max_skip",4),cfg["clients"])
            elif not baseline and not resolved_config.get("sync_fresh_start"):verify_source_plan(out,cfg["training_seed"],cfg.get("max_skip",4),cfg["clients"])
            held=json.loads((out/"heldout_test_metrics.json").read_text());test=held["rows"]
            if held["evaluation_split"]!="test" or held["ground_truth_hash"]!=summary["ground_truth_hash"] or [x["task"] for x in test]!=list(range(cfg["tasks"])) or sum(x["count"] for x in test)!=10000:return False
            if any(x["round"]!=cfg["rounds"]-1 or x["version"]!=rounds[-1]["version"] or x["count"]!=sum(x["class_counts"]) or x["accuracy"]!=sum(x["class_correct"])/x["count"] for x in test):return False
            if summary["test_final_accuracy"]!=sum(x["accuracy"] for x in test)/len(test) or summary["test_worst_task_accuracy"]!=min(x["accuracy"] for x in test) or summary["test_worst_class_accuracy"]!=min(c/n for x in test for c,n in zip(x["class_correct"],x["class_counts"]) if n):return False
            from flcore.sync.ground_truth import verify
            truth=out/"ground_truth";receipt=json.loads((truth/"validation_receipt.json").read_text());verify(truth,receipt)
            manifest=json.loads((truth/"dataset_manifest.json").read_text())
            if manifest["controlled_stream"].get("intervention",{}).get("kind")=="concept_cycle":
                import math
                if any(not 0<=x["changed_rule_correct"]<=x["count"] or x["changed_rule_accuracy"]!=x["changed_rule_correct"]/x["count"] or not math.isfinite(x["changed_rule_loss"]) or x["changed_rule_loss"]<0 for x in test):return False
                if summary["test_changed_rule_accuracy"]!=sum(x["changed_rule_accuracy"] for x in test)/len(test) or summary["test_changed_rule_loss"]!=sum(x["changed_rule_loss"] for x in test)/len(test):return False
            audit=json.loads((out/"analysis"/"ground_truth_comparison.json").read_text())
            source=Path(job["config"]["data_root"])
            source_receipt=json.loads((source/"validation_receipt.json").read_text())
            if not receipt.get("source_verified") or receipt.get("verified_source_examples")!=60000:return False
            if receipt!=source_receipt or manifest["manifest_id"]!=receipt["manifest_id"] or manifest!=json.loads((source/"manifest.json").read_text()):return False
            if not receipt["valid"] or resolved_config["dataset_manifest_id"]!=manifest["manifest_id"] or manifest["controlled_stream_sha256"]!=job["config"]["stream_spec_sha256"]:return False
            if not (receipt["ground_truth_hash"]==summary["ground_truth_hash"]==resolved_config["ground_truth_hash"]==audit["ground_truth_hash"]==provenance["ground_truth_hash"]):return False
            if manifest["controlled_stream"].get("intervention"):
                oracle=json.loads((truth/"specification.json").read_text())["intervention_records"]
                expected_interventions={(v["task"],v["client"],v["window"]):v for v in oracle}
                for row in rounds:
                    expected={str(i):expected_interventions[row["task"],i,row["observation_window"]] for i in row["available"]}
                    if row.get("window_interventions")!=expected:return False
            if len(audit["rounds"])!=job["config"]["rounds"] or set(x["round"] for x in audit["counterfactuals"])!=set(job["config"]["counterfactual_rounds"]):return False
            if summary["counterfactual_checkpoints"]!=len(job["config"]["counterfactual_rounds"]):return False
            if cfg.get("all_subsets"):
                from itertools import combinations
                subsets={s for k in range(cfg["clients"]+1) for s in combinations(range(cfg["clients"]),k)}
                cf=[json.loads(l) for l in (out/"counterfactuals.jsonl").read_text().splitlines()]
                for r in cfg["counterfactual_rounds"]:
                    items=[tuple(x["subset"]) for x in cf if x["round"]==r]
                    if len(items)!=len(subsets) or set(items)!=subsets:return False
                if len(cf)!=len(subsets)*len(cfg["counterfactual_rounds"]):return False
            if cfg.get("setting_id") and (manifest["controlled_stream"].get("setting_id")!=cfg["setting_id"] or manifest["seed"]!=cfg["partition_seed"]):return False
            if any((len(x["selected"])!=(cfg["clients"] if i==0 else cfg["k"]) if cfg.get("selection_mode","fixed")=="fixed" else (i==0 and len(x["selected"])!=cfg["clients"])) or x["selected"]!=x["accepted"] or x["accepted"]!=x["downloaded"] for i,x in enumerate(rounds)):return False
            from flcore.sync.decision_audit import verify_decisions
            decisions=[json.loads(l) for l in (out/"decisions.jsonl").read_text().splitlines()]
            verify_decisions(resolved_config,rounds,decisions,events)
            if entry["method"] in ("M2","M12") and not any(e["kind"]=="BANK_AGGREGATE" for e in events):return False
            if baseline:
                if any(report is not None for row in rounds for report in row["sampled_reports"].values()):return False
                if any(e["kind"] in ("STAT_REPORT","BANK_AGGREGATE","PEER_STAT_REPORT","M3_STAT_REPORT","M3_UTILITY_REPORT") for e in events):return False
            elif not any(report is not None for row in rounds[1:] for report in row["sampled_reports"].values()):return False
            if entry["signal"]=="model_update_similarity":
                for row in rounds:
                    for i,report in row["sampled_reports"].items():
                        if report is None:continue
                        src=row["probe_cost"][i]["cached_update_source_round"]
                        if not 0<=src<row["round"] or not report["window"].startswith("cached_update:") or int(report["window"].split(":")[1])!=src:return False
                        if i not in [str(c) for c in rounds[src]["trained"]] or rounds[src]["task"]!=row["task"]:return False
            if entry["signal"] in ("completed_update_allocation","completed_update_turning","completed_update_function"):
                for row in rounds:
                    for i,rep in row["sampled_reports"].items():
                        if rep is None:continue
                        src=row["probe_cost"][i]["cached_update_source_round"]
                        if not 0<=src<row["round"] or rep["window"]!=f"research_update:{src}":return False
                        if i not in [str(c) for c in rounds[src]["trained"]] or rounds[src]["task"]!=row["task"]:return False
            if entry["signal"] in ("historical_update_influence","last_download_interpolation"):
                for row in rounds:
                    for i,report in row["sampled_reports"].items():
                        if report is None:continue
                        cost=row["probe_cost"][i]
                        if entry["signal"]=="historical_update_influence":
                            sources=cost["influence_source_rounds"]
                            if not sources or sources!=sorted(set(sources)) or any(not 0<=r<row["round"] or int(i) not in rounds[r]["trained"] for r in sources):return False
                        else:
                            src=cost["last_download_round"]
                            if not 0<=src<row["round"] or int(i) not in rounds[src]["downloaded"] or cost["last_download_version"]!=rounds[src]["version"] or cost["cached_reference_bytes"]<=0:return False
            if resolved_config.get("sync_peer_objective") in ("centroid_match","ensemble_balanced","ensemble_retention"):
                for row in rounds:
                    for i,report in row["sampled_reports"].items():
                        if report is not None and report["aggregation_weight"]!=row["supplied_samples"][i]:return False
            if not baseline and any("replay_loss_by_task" not in cost for row in rounds for cost in row["probe_cost"].values()):return False
        n=job["config"].get("rounds",50);tasks=job["config"].get("tasks",5)
        if job["config"].get("campaign") in ("task_il_48","task_il_joint"):
            from hashlib import sha256
            schedule=json.loads(Path(job["config"]["schedule"]).read_text())
            fingerprint=sha256(json.dumps(schedule,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            if fingerprint!=job["config"]["schedule_sha256"] or json.loads((out/"schedule.json").read_text())!=schedule:
                return False
            resolved=json.loads((out/"config.json").read_text())
            if sha256(json.dumps(resolved,sort_keys=True,separators=(",",":")).encode()).hexdigest()!=job["config"]["resolved_config_sha256"]:
                return False
            manifest=json.loads((Path(job["config"]["data_root"])/"manifest.json").read_text())
            if manifest["manifest_id"]!=provenance["manifest_id"] or manifest["plan_id"]!=job["config"]["manifest_plan_id"]:
                return False
            expected={tuple(x) for x in schedule["expected"]}
            if summary["evaluation_split"]!=job["config"]["evaluation_split"] or summary["terminal_flush"]:
                return False
            if len(rounds)!=n or any(x["round"]!=i or x["selected"]!=schedule["selected"][i] or
                       x["trained"]!=sorted(map(int,schedule["active"][i])) for i,x in enumerate(rounds)):
                return False
            expected_uploads={(i,c) for i,ids in enumerate(schedule["selected"]) for c in ids}
            uploads=[(e["round"],e["sender"]) for e in events if e["kind"]=="MODEL_UPLOAD"]
            downloads=[(e["round"],e["receiver"]) for e in events if e["kind"]=="MODEL_DOWNLOAD"]
            initial=[e["receiver"] for e in events if e["kind"]=="MODEL_INITIAL" and e["round"]==-1]
            if set(uploads)!=expected_uploads or len(uploads)!=len(expected_uploads) or set(downloads)!=expected_uploads or len(downloads)!=len(expected_uploads) or sorted(initial)!=list(range(job["config"]["clients"])):
                return False
            if any(e["kind"] not in ("MODEL_UPLOAD","MODEL_DOWNLOAD","MODEL_INITIAL","SYNC_REQUEST") for e in events):
                return False
            if any(x.get("evaluation_split")!=summary["evaluation_split"] for x in metrics):
                return False
            if summary["uploads"]!=len(uploads) or summary["downloads"]!=len(downloads) or summary["initial_downloads"]!=len(initial):
                return False
            for r,x in enumerate(rounds):
                if len(x["outcomes"])!=len(x["trained"]) or sorted(o["client"] for o in x["outcomes"])!=x["trained"]:
                    return False
                if any(o["samples"]!=o["shard_size"]*resolved["epochs"] or o["private_memory_count"]>resolved["memory"] for o in x["outcomes"]):
                    return False
                if any(o["replay_samples"]>o["optimizer_steps"]*resolved["replay_batch"] for o in x["outcomes"]):return False
                if x["uploads"]!=len(schedule["selected"][r]) or x["downloads"]!=x["uploads"]:
                    return False
            if summary["processed_samples"]!=rounds[-1]["cumulative_samples"] or summary["optimizer_steps"]!=rounds[-1]["cumulative_optimizer_steps"] or summary["replay_samples"]!=rounds[-1]["cumulative_replay_samples"] or summary["total_bytes"]!=rounds[-1]["cumulative_bytes"]:
                return False
        else:
            expected={(r,t) for r in range(n) for t in range(r//(n//tasks)+1)}
            if any(sum(v.values())>job["config"]["memory"] for x in rounds for v in x["memory_sizes"].values()):return False
            if any(o["replay_samples"]>o["optimizer_steps"]*job["config"]["replay_batch"] for x in rounds for o in x["outcomes"]):return False
        return (campaign_runtime_compatible(job["source_commit"], provenance["commit"])
                and status["status"]=="completed"
                and summary["rounds"]==n and len(metrics)==len(expected)
                and {(x["round"],x["task"]) for x in metrics}==expected
                and len(rounds)==n and [x["round"] for x in rounds]==list(range(n))
                and sum(x["serialized_bytes"] for x in events)==summary["total_bytes"])
    except (OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError):return False


def incremental_metrics_use_validation(metrics,summary,resolved_config):
    """Check the split recorded by the incremental engine's config/summary.

    Per-round server_metrics rows contain measurements but do not repeat the
    evaluation split. Requiring that field on each row rejects complete runs;
    the resolved configuration and final summary are the authoritative record.
    """
    return (len(metrics)>=50
            and resolved_config.get("sync_eval_split")=="validation"
            and summary.get("evaluation_split")=="validation")

def dependency_order(jobs):
    seen=set()
    for j in jobs:
        if j["id"] in seen or not set(j["dependencies"])<=seen:raise ValueError("invalid dependency order")
        seen.add(j["id"])
    return {j["id"]:j for j in jobs}

def select_jobs(jobs,stages,job_id,settings=None,seeds=None,budgets=None,selectors=None,modes=None,thresholds=None,
                released_ids=None):
    by_id=dependency_order(jobs)
    wanted={j["id"] for j in jobs if (not stages or j["stage"] in stages) and (not job_id or j["id"]==job_id)}
    if released_ids is not None:
        wanted &= released_ids
    if settings or seeds or budgets or selectors or modes or thresholds:
        wanted={key for key in wanted if by_id[key]["kind"]!="analysis" and (not settings or by_id[key]["config"].get("setting_id") in settings) and (not seeds or by_id[key]["config"].get("partition_seed") in seeds) and (not budgets or (by_id[key]["config"].get("source_selection_mode",by_id[key]["config"].get("selection_mode","fixed"))=="fixed" and by_id[key]["config"].get("k") in budgets)) and (not selectors or by_id[key]["config"].get("selector_id") in selectors or by_id[key]["config"].get("legacy_selector_id") in selectors or by_id[key]["config"].get("source_selector_id") in selectors or by_id[key]["config"].get("source_canonical_selector_id") in selectors or by_id[key]["config"].get("canonical_selector_name") in selectors or by_id[key]["config"].get("experiment_id") in selectors) and (not modes or by_id[key]["config"].get("selection_mode","fixed") in modes) and (not thresholds or (by_id[key]["config"].get("source_selection_mode",by_id[key]["config"].get("selection_mode"))=="threshold" and by_id[key]["config"].get("threshold") in thresholds))}
    if not wanted:raise ValueError("no matching jobs")
    stack=list(wanted)
    while stack:
        for dep in by_id[stack.pop()]["dependencies"]:
            if dep not in wanted:wanted.add(dep);stack.append(dep)
    return [j for j in jobs if j["id"] in wanted]

def estimate(jobs):
    training=[j for j in jobs if j["kind"]=="train"]
    # Architecture-scale approximations, not measured memory or wall time.
    adaptive=[j for j in training if j["config"].get("selection_mode") in ("threshold","matched_count","matched_bytes")]
    fixed=[j for j in training if j["config"].get("selection_mode") not in ("threshold","matched_count","matched_bytes")]
    draws=sum(j["config"].get("selected_draws",j["config"]["clients"]+(j["config"]["rounds"]-1)*j["config"]["k"]) for j in fixed)
    adaptive_max=sum(j["config"]["clients"]*j["config"]["rounds"] for j in adaptive)
    initial=sum(j["config"]["clients"] for j in training if j["config"].get("campaign") in ("task_il_48","task_il_joint") or "--sync-bandwidth-audit" in j.get("command",[]))
    cf_rounds=sum(len(j["config"].get("counterfactual_rounds",[])) for j in training)
    cf_candidates=sum(len(j["config"].get("counterfactual_rounds",[]))*j["config"]["clients"] for j in training)
    from math import comb
    cf_aggregates=sum(len(j["config"].get("counterfactual_rounds",[]))*(comb(j["config"]["clients"],j["config"]["k"])+int(j["config"]["k"]!=j["config"]["clients"])) for j in fixed)
    cf_max=cf_aggregates+sum(len(j["config"]["counterfactual_rounds"])*(comb(j["config"]["clients"],j["config"]["clients"]//2)+1) for j in adaptive)
    for j in training:
        c=j["config"]
        if c.get("all_subsets"):
            n=c["clients"];m=len(c["counterfactual_rounds"]);exact=m*2**n
            old=m*(comb(n,n//2)+1) if j in adaptive else m*(comb(n,c["k"])+int(c["k"]!=n))
            cf_max+=exact-old
            cf_aggregates+=exact-(0 if j in adaptive else old)
    calibration=[j for j in jobs if j["kind"]=="calibration"]
    return {"jobs":len(jobs),"training_jobs":len(training),"calibration_prefixes":len(calibration),"calibration_rounds":sum(j["config"]["prefix_rounds"] for j in calibration),"threshold_jobs":sum(j["config"].get("selection_mode")=="threshold" for j in adaptive),"matched_control_jobs":sum(j["config"].get("selection_mode") in ("matched_count","matched_bytes") for j in adaptive),"nominal_client_draws":draws,"threshold_draw_upper_bound":adaptive_max,"counterfactual_aggregate_upper_bound":cf_max,"counterfactual_checkpoints":cf_rounds,"counterfactual_candidate_local_trainings":cf_candidates,"counterfactual_aggregate_evaluations":cf_aggregates,
            "nominal_model_transfer_upper_bound_at_45MB":45000000*(2*(draws+adaptive_max)+initial),
            "initial_downloads":initial,"initial_task_il_downloads":sum(j["config"]["clients"] for j in training if j["config"].get("campaign") in ("task_il_48","task_il_joint")),
            "task_il_local_training_rounds":sum(j["config"].get("local_training_rounds",0) for j in training),
            "note":"Adaptive, threshold, failures, duplicate draws and counterfactual continuation alter actual costs. No runtime or peak memory guarantee."}

def execute(job,command,logs):
    cwd=ROOT/"system" if job["kind"] in ("train","calibration") else ROOT
    with (logs/f'{job["id"]}.log').open("a") as log:
        log.write("\nCOMMAND: "+shlex.join(command)+"\n");log.flush()
        return subprocess.run(command,cwd=cwd,stdout=log,stderr=subprocess.STDOUT).returncode

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ledger",type=Path,default=ROOT/"experiments"/"job_ledger.jsonl")
    p.add_argument("--stage",action="append");p.add_argument("--job-id")
    p.add_argument("--setting",action="append");p.add_argument("--seed",type=int,action="append");p.add_argument("--budget",type=int,action="append");p.add_argument("--selector",action="append")
    p.add_argument("--selection-mode",choices=["fixed","threshold","matched_count","matched_bytes"],action="append");p.add_argument("--threshold",type=float,action="append")
    p.add_argument("--dry-run",action="store_true");p.add_argument("--estimate-only",action="store_true")
    p.add_argument("--resume",action="store_true");p.add_argument("--retry-failed",action="store_true")
    p.add_argument("--device",choices=["cpu","cuda"],default="cuda");p.add_argument("--gpu-id",default="0")
    p.add_argument("--gpu-ids",help="Comma-separated exclusive GPU slots")
    p.add_argument("--workers",type=int,default=1)
    p.add_argument("--pilot-review", action="store_true")
    p.add_argument("--pilot-review-only", action="store_true",
                   help="write the gate decision ledger without launching released jobs")
    p.add_argument("--release-file", type=Path,
                   help="execute only held IDs marked released by a validated pilot-review ledger")
    p.add_argument("--review-source", type=Path, action="append", default=[])
    p.add_argument("--review-order", type=Path)
    a=p.parse_args()
    if a.workers<1:raise ValueError("positive worker count required")
    if a.pilot_review and any((a.stage,a.job_id,a.setting,a.seed,a.budget,a.selector,a.selection_mode,
                               a.threshold,a.dry_run,a.estimate_only)):
        p.error("--pilot-review evaluates the whole held cohort from verified execution results")
    if (a.review_source or a.review_order) and not a.pilot_review:
        p.error("review source and order require --pilot-review")
    if a.pilot_review_only and not a.pilot_review:
        p.error("--pilot-review-only requires --pilot-review")
    if a.release_file and a.pilot_review:
        p.error("--release-file cannot be combined with --pilot-review")
    a.ledger=a.ledger.resolve()
    jobs=([job for source in a.review_source for job in read_jsonl(source)]
          if a.review_source else read_jsonl(a.ledger))
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    source_commits={job.get("source_commit") for job in jobs}
    if len(source_commits)!=1 or None in source_commits:
        raise ValueError("ledger has missing or mixed campaign source revisions")
    campaign_source_commit=next(iter(source_commits))
    if not campaign_runtime_compatible(campaign_source_commit,commit):
        raise ValueError("runtime revision is not orchestration-compatible with the campaign source")
    release_ids=None
    if a.release_file:
        release_rows=read_jsonl(a.release_file.resolve())
        if not release_rows or release_rows[0].get("source_commit")!=commit:
            raise ValueError("release ledger is missing or has stale source provenance")
        release_ids={row["id"] for row in release_rows[1:] if row.get("status")=="released"}
        known={job["id"] for job in jobs}
        if not release_ids<=known:raise ValueError("release ledger refers to jobs absent from source ledger")
        if not release_ids:
            print(json.dumps({"released_jobs":0,"stage":a.stage or "all"}),flush=True)
            return 0
    unfiltered=not any((a.stage,a.job_id,a.setting,a.seed,a.budget,a.selector,a.selection_mode,a.threshold))
    compact_pending=any(j["config"].get("scope")=="compact_calibration" for j in jobs) and not any(j["config"].get("scope")=="controlled_compact" for j in jobs)
    if not a.pilot_review:
        jobs=select_jobs(jobs,a.stage,a.job_id,a.setting,a.seed,a.budget,a.selector,a.selection_mode,a.threshold,
                         released_ids=release_ids)
    if a.estimate_only:
        result=estimate(jobs)
        if compact_pending and unfiltered:result.update(planned_training_jobs=382,primary_training_jobs=360,scale_training_jobs=22,planned_jobs=438,calibration_prefixes=3,note="Staged ledger expands after verified LR calibration and screening. Estimates above describe materialized jobs.")
        print(json.dumps(result,indent=2));return 0
    if a.dry_run:
        if compact_pending and unfiltered:print("# Staged ledger: remaining IDs require verified calibration and shortlist. Planned: 360 primary + 22 scale training runs, 438 jobs.")
        for job in jobs:
            command=job["command"]+(["-dev",a.device,"-did",a.gpu_id] if job["kind"] in ("train","calibration") else [])
            print(job["id"],job["stage"],shlex.join(command))
        return 0
    from campaign_participation import AUTOMATIC_STAGES
    held = [j for j in jobs if j["config"].get("campaign") in ("signal_operator_tick_2938","incremental_fcl")
            and j["stage"] not in AUTOMATIC_STAGES]
    if held and not (a.pilot_review or release_ids is not None):
        raise ValueError("held incremental campaign jobs require a release decision")
    if held and release_ids is not None and any(job["id"] not in release_ids for job in held):
        raise ValueError("release ledger did not approve every selected held job")
    devices=(a.gpu_ids or a.gpu_id).split(",") if a.device=="cuda" else [str(i) for i in range(a.workers)]
    if any(not x.strip() for x in devices) or len(set(devices))!=len(devices):raise ValueError("invalid GPU slots")
    # Linux/bash execution is the documented environment. Prevent two runners
    # from overwriting the same status file or assigning the same jobs.
    import fcntl
    lock=a.ledger.with_suffix(".lock")
    with lock.open("w") as guard:
        try:fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError("another runner owns this ledger")
        if a.pilot_review:
            from collections import Counter
            from incremental_pilot_gate import screen
            state_path=a.ledger.with_suffix(".status.json")
            state=json.loads(state_path.read_text()) if state_path.exists() else {}
            decisions,evidence=screen(jobs,state,valid,artifact_digests)
            counts=dict(Counter(decisions.values()))
            write_jsonl_atomic(a.ledger.with_suffix(".pilot-review.jsonl"),
                               [{"schema":1,"source_commit":commit,"counts":counts,"pilots":evidence},
                                *({"id":key,"status":status} for key,status in decisions.items())])
            print(json.dumps({"pilot_review":counts}),flush=True)
            if a.pilot_review_only:return 0
            approved={key for key,status in decisions.items() if status=="released"}
            if not approved:return 0
            jobs=select_jobs(jobs,None,None,released_ids=approved)
            if a.review_order:
                order={row["id"]:row["global_order"] for row in read_jsonl(a.review_order)}
                jobs.sort(key=lambda row:order[row["id"]])
        rc=run_jobs(a,jobs,devices)
        while rc==0 and compact_pending and unfiltered:
            from campaign_matrix import build
            previous=len(jobs);jobs=build(a.ledger,compact=True)
            if len(jobs)<=previous:raise RuntimeError("staged ledger did not expand")
            compact_pending=not any(j["config"].get("scope")=="controlled_compact" for j in jobs)
            rc=run_jobs(a,jobs,devices)
        return rc

def run_jobs(a,jobs,devices):
    state_path=a.ledger.with_suffix(".status.json")
    state=json.loads(state_path.read_text()) if state_path.exists() else {}
    logs=a.ledger.parent/"logs";logs.mkdir(parents=True,exist_ok=True)
    def save():
        tmp=state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state,indent=2,sort_keys=True));os.replace(tmp,state_path)
    remaining={j["id"]:j for j in jobs};done=set();failed=set();running={};busy=set()
    def deps_digest(job):
        return {d:state[d].get("artifact_sha256",{}) for d in job["dependencies"]}
    def mark_completed(job,rc=0):
        state[job["id"]]={"status":"completed","exit_code":rc,"artifact_sha256":artifact_digests(job),
                          "dependency_artifacts":deps_digest(job)}
        done.add(job["id"]);save()
    with futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        while remaining or running:
            changed=False
            for key,job in list(remaining.items()):
                deps=set(job["dependencies"])
                if deps&failed:
                    state[key]={"status":"blocked","reason":"dependency failed"};failed.add(key);del remaining[key];save();changed=True;continue
                if not deps<=done:continue
                old=state.get(key,{})
                reusable=(old.get("status")=="completed" and valid(job)
                          and old.get("dependency_artifacts")==deps_digest(job)
                          and old.get("artifact_sha256")==artifact_digests(job))
                if reusable:
                    done.add(key);del remaining[key];changed=True;continue
                if job["kind"]=="generate" and valid(job) and old.get("status")!="completed":
                    mark_completed(job);del remaining[key];changed=True;continue
                if old.get("status") in ("failed","running") and not (a.retry_failed or a.resume):
                    failed.add(key);del remaining[key];changed=True;continue
                if len(running)>=a.workers:continue
                train=job["kind"] in ("train","calibration")
                # Dataset generation/validation and other CPU tasks are serialized
                # to avoid simultaneous downloads and high concurrent I/O.
                preferred=old.get("device_slot")
                slot=(preferred if a.resume and preferred in devices and preferred not in busy else
                      next((x for x in devices if x not in busy),None)) if train else "cpu-control"
                if slot is None or slot in busy:continue
                command=list(job["command"])
                if train:
                    command+=["-dev",a.device,"-did",slot]
                    out=Path(job["artifacts"][0]).parent
                    if (out/"status.json").exists():
                        if job["kind"]=="train" and a.resume and not valid(job) and (out/"checkpoint.pt").exists() and old.get("dependency_artifacts")==deps_digest(job) and old.get("device_slot")==slot and old.get("device")==a.device:
                            command.append("--sync-resume")
                        else:out.rename(out.with_name(out.name+".archived-"+str(time.time_ns())))
                elif job["kind"]=="generate" and Path(job["artifacts"][0]).exists():
                    folder=Path(job["artifacts"][0]).parent
                    folder.rename(folder.with_name(folder.name+".archived-"+str(time.time_ns())))
                state[key]={"status":"running","command":command,"dependency_artifacts":deps_digest(job),"device_slot":slot,"device":a.device};save()
                future=pool.submit(execute,job,command,logs)
                running[future]=(job,slot);busy.add(slot);del remaining[key];changed=True
            if running:
                ready,_=futures.wait(running,timeout=0 if changed else None,return_when=futures.FIRST_COMPLETED)
                for future in ready:
                    job,slot=running.pop(future);busy.remove(slot);key=job["id"]
                    try:
                        rc=future.result()
                        if rc==0 and valid(job):mark_completed(job,rc)
                        else:state[key].update(status="failed",exit_code=rc);failed.add(key);save()
                    except Exception as error:
                        state[key].update(status="failed",error=repr(error));failed.add(key);save()
                    changed=True
            if not changed and remaining and not running:raise RuntimeError("dependency scheduler stalled")
    return int(bool(failed))
if __name__=="__main__":sys.exit(main())
