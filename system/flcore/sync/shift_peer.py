"""Historical novelty and contemporary coverage on delivered central M3 reports."""
import numpy as np
from .policies import distance,pooled,novelty_admit
from .advanced import joint_peer_select
from .shift_references import update
from .tier_a_reports import blocks
MODES=("relative","absolute","absolute_relative","global_weighted")
SUPPORTED_IDS=(6,103,164,1,2,10,11,12,14,21,74,159,181,200,251,)

def observe(state,ids,reports,r,threshold):
    scores={};refs={};matched=[]
    for i in ids:
        cur=reports.get(i);local=state.setdefault(i,{})
        old=local.get("fixed")
        a,b=update(local,cur,r,"fixed",threshold)
        scores[i]=a;refs[i]=b
        if a is not None:matched.append((cur,old))
    diagnostics={"matched_clients":len(matched),"global_centroid_distance":None,
                 "common_component_rms":None,"relative_component_rms":None}
    if len(matched)==len(ids) and matched:
        cur,old=zip(*matched)
        # Descriptor centroids, not aggregate network predictions.
        diagnostics["global_centroid_distance"]=distance(pooled(cur,cur[0],True),pooled(old,old[0],True))
        # Exact arithmetic common/client-specific decomposition in
        # comparable blocks with complete support, excluding count fields.
        deltas=[]
        for a,b in matched:
            row=[]
            for u,v in zip(blocks(a),blocks(b)):
                if u[-2]>0 and v[-2]>0:row.append((u[0],np.asarray(u[-1])-np.asarray(v[-1])))
            deltas.append(dict(row))
        keys=sorted(set.intersection(*(set(d) for d in deltas)))
        if keys:
            d=np.stack([np.concatenate([a[k] for k in keys]) for a in deltas])
            m=d.mean(0);res=d-m
            diagnostics.update(common_component_rms=float(np.sqrt(np.mean(m*m))),
                               relative_component_rms=float(np.sqrt(np.mean(res*res))))
    return scores,refs,diagnostics

def choose(ids,last,due,reports,scores,diagnostics,threshold,k,mode):
    if mode=="absolute":return novelty_admit(ids,last,due,scores,threshold,k)
    if mode=="absolute_relative":weight=1.
    elif mode=="global_weighted":
        d=diagnostics["global_centroid_distance"];weight=1.+4*float(d) if d is not None else 1.
    else:raise ValueError(mode)
    return joint_peer_select(ids,last,due,reports,scores,threshold,k,novelty_weight=weight)
