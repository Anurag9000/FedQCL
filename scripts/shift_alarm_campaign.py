"""Real trajectory-level alarm calibration panel, distinct from policy fitting."""
import json
from pathlib import Path
import numpy as np
from shift_evidence import path_threshold,alpha_spending,alarm_metrics
from final_research_analysis import detection_survival
ROOT=Path(__file__).resolve().parents[1]
from campaign_matrix import canonical_selector
SELECTORS=tuple(canonical_selector(x) for x in ("R11-A103-M1","D20-A164-M1","D28-A103-M1","R26-A187-M1","R27-A187-M1"))
SETTINGS=("IS00","IS01","IS09")
CAL_SEEDS=tuple(range(100,120))
TEST_SEEDS=tuple(range(200,220))
SEEDS=CAL_SEEDS+TEST_SEEDS

def groups():
    return [("IS00",s) for s in SEEDS]+[(sid,s) for sid in SETTINGS[1:] for s in TEST_SEEDS]
def catalog():
    rows=[]
    for sid in SETTINGS:
        path="configs/sync/settings/"+sid+".json";spec=json.loads((ROOT/path).read_text())
        rows.append({"id":sid,"name":spec["setting_name"],"kind":spec["setting"],"path":path})
    return rows
def cases():
    from research_methodologies import resolve_selector
    for ident in SELECTORS:
        x=resolve_selector(ident)
        if x is None:raise ValueError("unknown alarm selector")
        yield x["id"],x["signal"],x["method"],x["policy"],x["flags"]
def ids():
    from campaign_matrix import experiment_id
    return {experiment_id(s,seed,3,x) for s,seed in groups() for x in SELECTORS}

def read(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]

def trace(decisions):
    if len(decisions)!=50 or [x["round"] for x in decisions]!=list(range(50)):raise ValueError("incomplete trace")
    # Aggregate max across all clients in a trajectory. Missing evidence
    # is not an alarm and availability is reported, not silently imputed.
    out=[];available=[]
    for d in decisions:
        vals=[float(v) for v in d["scores"].values() if v is not None]
        if any(not 0<=v<=1 for v in vals):raise ValueError("invalid score")
        out.append(max(vals,default=-1.));available.append(len(vals)/len(d["available"]))
    return out,available

def analyze(ledger,out):
    from run_campaign import valid
    jobs=read(ledger);train=[j for j in jobs if j["kind"]=="train"]
    if len(train)!=len(ids()) or {j["semantic_id"] for j in train}!=ids():raise ValueError("incomplete alarm panel")
    table={}
    for job in train:
        if not valid(job):raise ValueError("unverified alarm source")
        cfg=job["config"];root=Path(job["artifacts"][0]).parent
        x,a=trace(read(root/"decisions.jsonl"))
        table[cfg["selector_id"],cfg["setting_id"],cfg["partition_seed"]]=(x,a)
    results=[]
    for selector in SELECTORS:
        cal=np.asarray([table[selector,"IS00",seed][0] for seed in CAL_SEEDS])
        threshold=path_threshold(cal)
        if threshold is None:raise ValueError("insufficient independent calibration paths")
        for sid in SETTINGS:
            x=np.asarray([table[selector,sid,seed][0] for seed in TEST_SEEDS])
            hit=x>threshold;alarm=alarm_metrics(hit,None if sid=="IS00" else 5)
            # Repeated per-task shifts are descriptive event summaries, not
            # independent observations or new confidence interval units.
            events=[]
            if sid!="IS00":
                for t in range(5):
                    start=10*t+5;end=10*(t+1)
                    h=hit[:,start:end];yes=h.any(1)
                    events.append({"task":t,"event_detection_fraction":float(yes.mean()),
                                   "delay_among_detected":float(h.argmax(1)[yes].mean()) if yes.any() else None,
                                   "detection_survival":detection_survival(h),"pre_onset_alarm_fraction":float(hit[:,10*t:start].any(1).mean())})
            a=alpha_spending(cal,x)
            results.append({"selector":selector,"setting":sid,"threshold":threshold,"alarm":alarm,"task_events":events,
                            "mean_score_availability":float(np.mean([table[selector,sid,seed][1] for seed in TEST_SEEDS])),
                            "alpha_spending_eligible":a["eligible"],"min_attainable_p":a["min_attainable_p"],
                            "per_look_alpha":a["per_look_alpha"]})
    result={"schema":1,"training_runs":len(train),"ids":sorted(ids()),"calibration_seeds":list(CAL_SEEDS),"evaluation_seeds":list(TEST_SEEDS),
            "results":results,"semantics":"Offline path-max calibration on independent clean trajectories with same fixed selector. Guarantee needs exchangeability of whole clean paths; no adaptive alarm-triggered policy guarantee. Three settings and multiple selectors are separate declared tests; do not select a winner on this panel."}
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    (out/"alarm_panel.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    return result
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--ledger",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    analyze(a.ledger,a.output)
