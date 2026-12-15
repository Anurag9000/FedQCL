"""Causal descriptive novelty filters, not calibrated significance tests."""
import math

MODES=("instant","ewma","cusum","velocity","bocpd","eprocess")

def bocpd_step(previous, event, hazard=.1):
    """Exact finite-history Beta-Bernoulli run-length filtering.

    A change occurs BEFORE the new observation. The reset likelihood uses
    the prior predictive, not the old segment likelihood. Entries correspond
    to segment lengths 1..n, with posterior Beta sufficient statistics.
    """
    if not 0<hazard<1 or event not in (0,1):raise ValueError("BOCPD inputs")
    if not previous:return [(1.,1+event,2-event)]
    grown=[]
    for weight,a,b in previous:
        likelihood=(a if event else b)/(a+b)
        grown.append((weight*(1-hazard)*likelihood,a+event,b+1-event))
    reset=(hazard*.5,1+event,2-event)
    total=reset[0]+sum(v[0] for v in grown)
    return [(w/total,a,b) for w,a,b in (reset,*grown)]

def betting_step(previous,score,mu):
    """Log wealth of a fixed positive betting mixture for bounded scores.

    Conditional mean null E[score | past] <= mu; each factor is nonnegative
    and has conditional mean <=1 under that null. No independence assumption.
    """
    if not 0<mu<1 or not 0<=score<=1:raise ValueError("betting inputs")
    bets=(.1,.25,.5,.75)
    old=previous if previous is not None else [0.]*len(bets)
    logs=[v+math.log1p(b*(score-mu)/mu) for v,b in zip(old,bets)]
    peak=max(logs)
    log_e=peak+math.log(sum(math.exp(v-peak) for v in logs)/len(logs))
    return logs,log_e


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
        elif mode=="bocpd":
            z=bocpd_step(prev["value"] if valid else None,int(s>min(1.,baseline+allowance)))
            # Probability of a recent segment of length <=2; avoid the
            # identically-one early-history score.
            val=sum(v[0] for v in z[:2]) if len(z)>=4 else None
        elif mode=="eprocess":
            z,log_e=betting_step(prev["value"] if valid else None,s,baseline+allowance)
            # Monotone bounded transform for fixed-budget ranking, NOT a p-value.
            val=1/(1+math.exp(-max(-700.,min(700.,log_e))))
        else:
            z=s
            # First observation cannot establish a rate of change.
            val=max(0.,s-prev["value"]) if valid else None
        state[i]={"round":r,"task":task,"ref":ref,"value":z}
        out[i]=val
    return out
