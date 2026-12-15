"""Causal descriptive novelty filters, not calibrated significance tests."""
import math

MODES=("instant","ewma","cusum","velocity")

def update_scores(state,scores,refs,r,task,policy,mode,alpha=.35,baseline=.1,allowance=.05):
    """Update using only observed pre-decision scores.

    A new task, gap, missing observation or (M1) new reference resets history.
    M2 monitors scores against the causally changing delivered bank. Unknown
    scores stay unknown; no missing value is converted to zero. State is
    checkpointable and offline audit uses the exact same transition.
    """
    if mode not in MODES:raise ValueError(mode)
    if mode=="instant":return dict(scores)
    out={}
    for i,s in sorted(scores.items()):
        if s is None:
            state.pop(i,None);out[i]=None;continue
        s=float(s)
        if not math.isfinite(s) or not 0<=s<=1:raise ValueError("invalid bounded novelty")
        ref=refs.get(i) if policy=="own" else None
        prev=state.get(i)
        valid=prev is not None and (prev["round"],prev["task"],prev["ref"])==(r-1,task,ref)
        if mode=="ewma":
            z=alpha*s+(1-alpha)*prev["value"] if valid else s
            val=z
        elif mode=="cusum":
            z=max(0.,(prev["value"] if valid else 0.)+s-baseline-allowance)
            val=z/(1+z)
        else:
            z=s
            # First observation cannot establish a rate of change.
            val=max(0.,s-prev["value"]) if valid else None
        state[i]={"round":r,"task":task,"ref":ref,"value":z}
        out[i]=val
    return out
