"""Descriptive matched-budget decision agreement and measured probe costs.

One screening trajectory per selector: no round-as-replicate inference.
Missing reports are counted, never converted to zero-valued statistics.
"""
import json,math
from pathlib import Path
from functools import lru_cache

def read_rounds(path):
    rows=[json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    if len({r["round"] for r in rows})!=len(rows):raise ValueError("duplicate round")
    return rows

def decision_overlap(rows,reference):
    a={r["round"]:r for r in rows if r["round"]>0}
    b={r["round"]:r for r in reference if r["round"]>0}
    if set(a)!=set(b):raise ValueError("unmatched round schedules")
    replacement=[];exact=[]
    for k in sorted(a):
        x,y=set(a[k]["selected"]),set(b[k]["selected"])
        if a[k]["task"]!=b[k]["task"] or len(x)!=len(y) or not x:
            raise ValueError("decision comparison requires matched tasks and nonempty equal budgets")
        replacement.append(1-len(x&y)/len(x));exact.append(x==y)
    n=len(exact)
    return {"matched_rounds":n,"exact_match_fraction":sum(exact)/n if n else None,
            "mean_slot_replacement_fraction":sum(replacement)/n if n else None}

def probe_totals(rows):
    reports=[v for r in rows for v in r["sampled_reports"].values()]
    costs=[v for r in rows for v in r["probe_cost"].values()]
    out={"report_opportunities":len(reports),"available_reports":sum(v is not None for v in reports)}
    for key in ("seconds","forward_examples","backward_examples","acquisition_pilot_examples","acquisition_expensive_examples","acquisition_expanded_tasks"):
        values=[float(v[key]) for v in costs if key in v]
        if any(not math.isfinite(v) or v<0 for v in values):raise ValueError("invalid probe cost")
        out["probe_"+key+"_sum"]=sum(values) if values else None
        out["probe_"+key+"_observations"]=len(values)
    return out

def diagnostics(train,path):
    by_selector={j["config"]["selector_id"]:j for j in train}
    if len(by_selector)!=len(train):raise ValueError("screen selector IDs must be unique")
    def rows(j):return read_rounds(Path(j["artifacts"][0]).parent/"rounds.jsonl")
    @lru_cache(maxsize=512)
    def decisions(selector):
        return [{k:r[k] for k in ("round","task","selected")} for r in rows(by_selector[selector])]
    with Path(path).open("w") as f:
        for selector,j in sorted(by_selector.items()):
            rr=rows(j);cfg=j["config"]
            base=selector.split("~")[0]
            if base.startswith(("D","U")):base=base.split("-",1)[1]
            elif selector.startswith("R"):base=selector.split("-",1)[1]
            result={"experiment_id":cfg["experiment_id"],"selector_id":selector,**probe_totals(rr),
                    "default_selector":base if base in by_selector else None,"vs_default":None,"vs_random":None,
                    "reference_probe_cost":probe_totals(rows(by_selector[base])) if base in by_selector and selector.startswith("R") else None}
            if base in by_selector:result["vs_default"]=decision_overlap(rr,decisions(base))
            if cfg["k"]==by_selector["B-RANDOM"]["config"]["k"]:
                result["vs_random"]=decision_overlap(rr,decisions("B-RANDOM"))
            f.write(json.dumps(result,allow_nan=False)+"\n")
