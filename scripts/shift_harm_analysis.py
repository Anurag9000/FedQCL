"""Offline within-state harm diagnostics; never a selection input."""
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from math import isfinite

def summarize(rows,clients):
    actual=[x for x in rows if x["actual"]]
    full=[x for x in rows if x["subset"]==list(range(clients))]
    if len(actual)!=1 or len(full)!=1:raise ValueError("invalid actual/full branches")
    a,f=actual[0],full[0]
    matched=[x for x in rows if x["size"]==a["size"]]
    if not matched or len({tuple(x["subset"]) for x in matched})!=len(matched):raise ValueError("invalid matched subsets")
    out={"round":a["round"],"task":a["task"],"selected":a["subset"],"matched_subsets":len(matched)}
    for k in ("current_loss","past_loss"):
        if a[k] is None:
            if any(x[k] is not None for x in rows):raise ValueError("inconsistent missing task loss")
            out[k+"_vs_full"]=out[k+"_vs_random"]=out[k+"_regret"]=None
        else:
            vals=[x[k] for x in matched]
            if not all(isfinite(v) for v in [*vals,f[k]]):raise ValueError("nonfinite loss")
            out[k+"_vs_full"]=a[k]-f[k]
            out[k+"_vs_random"]=a[k]-mean(vals)
            out[k+"_regret"]=a[k]-min(vals)
    return out

def analyze(ledger,out):
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
    from intervention_campaign import ids
    jobs=[json.loads(l) for l in Path(ledger).read_text().splitlines()]
    train=[j for j in jobs if j["kind"]=="train"]
    if {j["semantic_id"] for j in train}!=ids() or len(train)!=len(ids()):raise ValueError("invalid intervention ledger")
    result=[]
    for job in train:
        c=job["config"];root=Path(job["artifacts"][0]).parent
        branches=defaultdict(list)
        for line in (root/"counterfactuals.jsonl").read_text().splitlines():
            x=json.loads(line);branches[x["round"]].append(x)
        if set(branches)!=set(c["counterfactual_rounds"]):raise ValueError("missing intervention checkpoints")
        manifest=json.loads((root/"ground_truth"/"dataset_manifest.json").read_text());spec=manifest["controlled_stream"]["intervention"]
        from flcore.sync.interventions import strength
        for r,rows in sorted(branches.items()):
            result.append({"experiment":job["semantic_id"],"setting":c["setting_id"],"seed":c["partition_seed"],"post_onset":r%10>=5,"intervention_kind":spec["kind"],"intervention_strength":strength(spec,r%10),**summarize(rows,c["clients"])})
    dest=Path(out)/"intervention_harm.jsonl"
    dest.write_text("".join(json.dumps(x,allow_nan=False)+"\n" for x in result))
    return result
