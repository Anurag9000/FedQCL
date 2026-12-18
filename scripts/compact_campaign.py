#!/usr/bin/env python3
"""Prespecified staged single-seed campaign. Selection uses validation only."""
import argparse,hashlib,json,math
from pathlib import Path
from itertools import product,combinations
from campaign_matrix import variants,experiment_id,threshold_id,read_catalog,CATALOG
from selector_naming import REFERENCE_MODES,canonical_selector_name
from core_suite import CORE_SIGNAL_COUNT,SCREEN_COUNT,COMPACT_PRIMARY_COUNT,COMPACT_TRAIN_COUNT

EXTRA_OUTPUTS=("all_subset_metrics.jsonl","distribution_subset_metrics.jsonl","decision_sensitivity.jsonl","shortlist.json","calibration.json","scale_comparisons.csv")
SCREEN="S14"
ANCHORS=("S01","S03","S04","S10","S13")
THRESHOLDS=(.05,.1,.2,.35)
def compact_cases(finalists):
    vs={x[0]:x for x in variants()}
    vs["B-FULL"]=("B-FULL","none","baseline","full",[])
    screen=[(SCREEN,"fixed",3,.1,x) for x in variants()]+[(SCREEN,"fixed",5,.1,vs["B-FULL"])]
    if finalists is None:return screen
    if set(finalists)!=set(REFERENCE_MODES[m] for m in ("M1","M2","M3")):
        raise ValueError("one valid finalist per mechanism required")
    chosen=[]
    for reference in (REFERENCE_MODES[m] for m in ("M1","M2","M3")):
        matches=[x for x in variants() if canonical_selector_name(*x)==finalists[reference]]
        if len(matches)!=1:raise ValueError("shortlist finalist must be a canonical selector name")
        chosen.append(matches[0])
    for sid in ANCHORS:
        screen.extend((sid,"fixed",3,.1,x) for x in [*chosen,vs["B-RANDOM"]])
        screen.append((sid,"fixed",5,.1,vs["B-FULL"]))
    screen.extend((SCREEN,"fixed",k,.1,x) for k,x in product((1,2,4),[*chosen,vs["B-RANDOM"]]))
    screen.extend((SCREEN,"threshold",5,tau,x) for tau,x in product(THRESHOLDS,chosen))
    assert len(screen)==SCREEN_COUNT+49
    return screen

def scale_cases(finalists):
    vs={canonical_selector_name(*x):x for x in variants()}
    chosen=[vs[finalists[REFERENCE_MODES[m]]] for m in ("M1","M2","M3")]
    full=("B-FULL","none","baseline","full",[])
    return [("S14N10","fixed",10,.1,full)]+[("S14N10","fixed",k,.1,x) for k,x in product((6,8,9),[*chosen,vs["B-RANDOM"]])]+[("S14N10","threshold",10,.2,x) for x in chosen]

def compact_ids(finalists,include_scale=False):
    result=set()
    for sid,mode,k,tau,x in [*compact_cases(finalists),*(scale_cases(finalists) if include_scale and finalists is not None else [])]:
        ident=experiment_id(sid,42,k,x) if mode=="fixed" else threshold_id(sid,42,tau,x)
        result.add(ident)
        if mode=="threshold":result.update((ident+"__selection-random__control-matched-count",ident+"__selection-random__control-matched-bytes"))
    if finalists is not None:assert len(result)==(COMPACT_TRAIN_COUNT if include_scale else COMPACT_PRIMARY_COUNT)
    return result

RANK_FIELDS=(("final_accuracy",-1),("forgetting",1),("total_bytes",1),("mean_joint_coverage_regret",1))
def rank(rows):
    # Competition ranks with exact ties; deterministic canonical-name tie-break.
    canonical={r["selector_id"] for r in rows}
    expected={r["canonical_selector_name"] for r in rows if r.get("legacy_selector_id") and r["legacy_selector_id"].startswith("A")}
    if len(rows)!=CORE_SIGNAL_COUNT or canonical!=expected:raise ValueError("screening selector inventory")
    for r in rows:
        if any(not isinstance(r[k],(int,float)) or not math.isfinite(r[k]) for k,_ in RANK_FIELDS):raise ValueError("missing/nonfinite screening evidence")
    scores=[];finalists={}
    for method in ("M1","M2","M3"):
        reference=REFERENCE_MODES[method]
        group=[r for r in rows if r.get("reference_mode")==reference]
        for r in group:
            ranks={k:1+sum(sign*x[k]<sign*r[k] for x in group) for k,sign in RANK_FIELDS}
            scores.append({**r,"ranks":ranks,"rank_sum":sum(ranks.values())})
        finalists[reference]=min((x for x in scores if x.get("reference_mode")==reference),key=lambda x:(x["rank_sum"],x["selector_id"]))["selector_id"]
    return finalists,sorted(scores,key=lambda x:x["selector_id"])

def choose(screen,verify=True):
    from run_campaign import valid,sha_file
    if len(screen)!=SCREEN_COUNT or {j["semantic_id"] for j in screen}!=compact_ids(None):raise ValueError("screening inventory")
    evidence=[];fingerprints={}
    for job in screen:
        if verify and not valid(job):raise ValueError("unverified screening job "+job["semantic_id"])
        root=Path(job["artifacts"][0]).parent
        summary=json.loads((root/"final_summary.json").read_text())
        audit=json.loads((root/"analysis/ground_truth_comparison.json").read_text())
        metrics=[json.loads(l) for l in (root/"server_metrics.jsonl").read_text().splitlines()]
        if summary["evaluation_split"]!="validation" or any(x.get("evaluation_split","validation")!="validation" for x in metrics):raise ValueError("screening requires validation metrics")
        final=[x for x in metrics if x["round"]==job["config"]["rounds"]-1]
        if len(final)!=job["config"]["tasks"]:raise ValueError("incomplete screening final tasks")
        accuracy=sum(x["accuracy"] for x in final)/len(final)
        old=[max(x["accuracy"] for x in metrics if x["task"]==v["task"])-v["accuracy"] for v in final if v["task"]<job["config"]["tasks"]-1]
        forgetting=sum(old)/len(old) if old else 0.
        if not math.isclose(summary["final_accuracy"],accuracy,abs_tol=1e-12) or not math.isclose(summary["forgetting"],forgetting,abs_tol=1e-12):raise ValueError("screening summary differs from validation")
        fingerprints[job["semantic_id"]]={str(p.relative_to(root)):sha_file(p) for p in (root/"server_metrics.jsonl",root/"analysis/ground_truth_comparison.json",root/"communication_summary.json")}
        selector=job["config"]["selector_id"]
        legacy=job["config"].get("legacy_selector_id","")
        if legacy.startswith("A"):
            evidence.append({"selector_id":selector,"canonical_selector_name":selector,"legacy_selector_id":legacy,"reference_mode":job["config"]["reference_mode"],"final_accuracy":accuracy,"forgetting":forgetting,"total_bytes":summary["total_bytes"],"mean_joint_coverage_regret":audit["summary"]["mean_joint_coverage_regret"]})
    finalists,scores=rank(evidence)
    from compact_calibration import calibrated_thresholds
    thresholds={};threshold_evidence={}
    for job in screen:
        selector=job["config"]["selector_id"]
        if selector in finalists.values():
            thresholds[selector],threshold_evidence[selector]=calibrated_thresholds(Path(job["artifacts"][0]).parent)
    return {"thresholds":thresholds,"threshold_evidence":threshold_evidence,"schema":2,"source_commit":screen[0]["source_commit"],"catalog_sha256":sha_file(CATALOG),"selection_rule":"within-mechanism equal rank sum of validation final accuracy, forgetting, total bytes, joint coverage regret; ties by selector ID; no held-out metrics","finalists":finalists,"scores":scores,"source_validation_hashes":fingerprints}

def shortlist_valid(job):
    try:
        actual=json.loads(Path(job["artifacts"][0]).read_text())
        return actual==choose(job["config"]["screening_jobs"])
    except (OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError):return False

def main():
    p=argparse.ArgumentParser();p.add_argument("--ledger",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    jobs=[json.loads(l) for l in a.ledger.read_text().splitlines()]
    receipt=choose([j for j in jobs if j["stage"]=="screening" and j["kind"]=="train"])
    a.output.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.output.with_suffix(".tmp");tmp.write_text(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False));tmp.replace(a.output)
    print(json.dumps(receipt["finalists"],sort_keys=True))
if __name__=="__main__":main()
