"""Local causal reference policies. States contain reports only, not raw data.
The same transition is called by online controller and offline decision audit.
Composite references use explicit source IDs. No current observation enters
its own reference. Missing/gap observations do not masquerade as zero drift.
"""
from .policies import distance,pooled
from dataclasses import replace
import math
MODES=("last_sync","fixed","rolling","dual","ew_reference","gated","regime_bank","age_aware","multiscale")

def update(state,cur,r,mode,threshold=.1,*,compare_fixed=True):
    if mode not in MODES[1:]:raise ValueError(mode)
    if not compare_fixed and mode!="fixed":raise ValueError("scalar-free update requires fixed reference")
    if cur is None or not cur.valid():return None,None
    if state.get("task")!=cur.task:
        state.clear();state.update(task=cur.task,history=[],fixed=None,gated=None,regimes=[],ew=None)
    history=state["history"]
    fixed=state["fixed"];prev=history[-1] if history and history[-1].round==r-1 else None
    def compare(ref):return distance(cur,ref)
    def record(ref):return ref.id if ref is not None else None
    def mean_reference(rows):
        rows=[v for v in rows if compare(v) is not None]
        return pooled(rows,cur,weighted=True) if rows else None
    if mode=="fixed":score,refs=(compare(fixed) if compare_fixed else None),record(fixed)
    elif mode=="rolling":score,refs=compare(prev),record(prev)
    elif mode=="dual":
        a,b=compare(fixed),compare(prev);vs=[v for v in (a,b) if v is not None]
        score=max(vs) if vs else None;refs={"fixed":record(fixed),"rolling":record(prev)}
    elif mode=="ew_reference":
        ew=state["ew"];score=compare(ew);refs={"exponential":record(ew),"source_rounds":[v.round for v in history]}
        if ew is None or score is None:state["ew"]=cur
        else:
            # Blend compatible native descriptor blocks by support, not
            # arbitrary concatenated report coordinates. For TV, pooling
            # rounds to counts is not appropriate for this experiment.
            from .tier_a_reports import blocks
            if cur.metric!="tier_a":raise ValueError("EW reference requires typed report")
            counts=[]
            for a,b in zip(blocks(ew),blocks(cur)):
                sa,sb=.75*a[-2],.25*b[-2];n=sa+sb
                counts.extend([n,*([(sa*x+sb*y)/n for x,y in zip(a[-1],b[-1])] if n else [0.]*a[2])])
            state["ew"]=replace(cur,counts=tuple(counts),window="ew_reference")
    elif mode=="gated":
        ref=state["gated"];score=compare(ref);refs=record(ref)
        # Admit reference refresh only under a prespecified practical distance.
        if ref is None or (score is not None and score<=threshold):state["gated"]=cur
    elif mode=="regime_bank":
        candidates=[(v,compare(v)) for v in state["regimes"]]
        candidates=[(v,d) for v,d in candidates if d is not None]
        ref,score=min(candidates,key=lambda v:(v[1],v[0].round)) if candidates else (None,None)
        refs=record(ref)
        # Insert a new regime prototype only on observed practical novelty.
        if score is None or score>threshold:
            state["regimes"]=[*state["regimes"],cur][-4:]
    elif mode=="age_aware":
        score=compare(fixed);refs={"fixed":record(fixed),"age":r-fixed.round if fixed else None}
        if score is not None:score=score/(1+.1*(r-fixed.round))
    elif mode=="multiscale":
        # 2- and 5-window trailing centroids, both strictly past.
        a=mean_reference(history[-2:]);b=mean_reference(history[-5:])
        vs=[v for v in (compare(a),compare(b)) if v is not None];score=max(vs) if vs else None
        refs={"short":[v.id for v in history[-2:]],"long":[v.id for v in history[-5:]]}
    else:raise ValueError(mode)
    if fixed is None:state["fixed"]=cur
    state["history"]=[*history,cur][-5:]
    return score,refs
