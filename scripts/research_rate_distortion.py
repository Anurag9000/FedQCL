"""Same-state rate-distortion for fine quantile M3 reports, offline only."""
from dataclasses import replace,asdict
from itertools import combinations
from pathlib import Path
import json
from flcore.sync.tier_a_reports import blocks
from flcore.sync.policies import distance,due_clients,central_peer_select,threshold_value
from flcore.sync.decision_audit import report
from flcore.sync.wire import pack

def coarsen(r,resolution):
    if r is None:return None
    if resolution not in (11,21,41):raise ValueError("unsupported resolution")
    layout=json.loads(r.space.split(":",1)[1])
    if layout.get("comparison") not in ("quantile_w1","quantile_w2"):raise ValueError("not quantile report")
    desc=[];values=[]
    for name,group,n,metric,support,v in blocks(r):
        if metric!="comparison_quantile_grid" or n!=41:raise ValueError("not fine quantile grid")
        step=40//(resolution-1)
        desc.append([name,group,resolution,metric]);values.extend([support,*v[::step]])
    layout["blocks"]=desc
    out=replace(r,labels=tuple(range(len(values))),counts=tuple(values),space="tier_a:"+json.dumps(layout,sort_keys=True,separators=(",",":")))
    if not out.valid():raise ValueError("invalid reduced report")
    return out

def replay_round(row,last,k,threshold,max_skip):
    r=row["round"];ids=tuple(row["available"]);due=due_clients(ids,last,r,max_skip)
    original={int(i):report(v) for i,v in row["sampled_reports"].items()}
    selected=central_peer_select(ids,last,due,original,threshold,k)
    if tuple(row["selected"])!=selected:raise ValueError("fine-grid logged selection does not replay")
    out=[]
    for size in (11,21,41):
        reduced={i:coarsen(v,size) for i,v in original.items()}
        errors=[]
        for i,j in combinations(ids,2):
            a=distance(original[i],original[j]);b=distance(reduced[i],reduced[j])
            if a is None or b is None:
                if a is not None or b is not None:raise ValueError("compression changed availability")
                continue
            errors.append(abs(float(a)-float(b)))
        chosen=central_peer_select(ids,last,due,reduced,threshold,k)
        # Payload only; actual transport and training costs are measured
        # independently in the live resolution campaigns.
        sizes=lambda view:sum(len(pack(asdict(v) if v else None)) for v in view.values())
        out.append({"round":r,"task":row["task"],"resolution":size,"payload_bytes":sizes(reduced),
                    "reference_payload_bytes":sizes(original),"pairwise_comparisons":len(errors),
                    "mean_abs_distance_error":sum(errors)/len(errors) if errors else None,
                    "max_abs_distance_error":max(errors) if errors else None,
                    "slot_replacement_fraction":1-len(set(chosen)&set(selected))/len(selected),
                    "selected":chosen,"reference_selected":selected})
    return out

def diagnostics(train,path):
    with Path(path).open("w") as handle:
        for job in train:
            cfg=job["config"];selector=cfg["selector_id"]
            if not (selector.startswith("R02-") and "-M3~quantile_w1" in selector):continue
            root=Path(job["artifacts"][0]).parent
            last=None
            for row in map(json.loads,(root/"rounds.jsonl").read_text().splitlines()):
                if last is not None:
                    for x in replay_round(row,last,cfg["k"],threshold_value(cfg["threshold"]),cfg["max_skip"]):
                        handle.write(json.dumps({"experiment_id":cfg["experiment_id"],**x},allow_nan=False)+"\n")
                last={int(i):v for i,v in row["last_complete_sync"].items()}
