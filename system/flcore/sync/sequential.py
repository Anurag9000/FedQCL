"""Causal descriptive novelty filters, not calibrated significance tests."""
import math

MODES=("instant","ewma","cusum","velocity","bocpd","eprocess","page_hinkley","mosum","adwin","kswin","shiryaev_roberts","glr","variance_scan","edetector","conformal_power")

EXTRA_MODES=MODES[6:-1]

# Prespecified ten-round screening contract. This is a necessary
# optimistic availability bound, not a guarantee of sufficient power.
PATH_OPERATORS=("functional","dtw","frechet","derivative_functional","sobolev_path")
LATE_REPORTS=(7,33,93,94,111,125,127,134,135,151,158,163,193,240)
LATER_REPORTS=(126,)
MIN_HISTORY={"ewma":2,"cusum":2,"velocity":2,"bocpd":4,"eprocess":2,
             "page_hinkley":2,"mosum":4,"kswin":4,"shiryaev_roberts":2,
             "glr":2,"variance_scan":6,"edetector":2,"conformal_power":2}
def screening_horizon_ok(i,op,mode,warmup=False,task_rounds=10):
    if mode=="adwin":return False
    delay=5 if op in PATH_OPERATORS else 2 if i in LATER_REPORTS else 1 if i in LATE_REPORTS else 0
    return task_rounds-1-delay-(3 if warmup else 0)>=MIN_HISTORY[mode]


def extra_step(mode,previous,score,baseline,allowance):
    """Causal bounded-score variants. Output is a ranking score, not a
    calibrated alarm; whole-history calibration is a separate experiment.
    ADWIN-like exhaustive bounded mean split uses a Hoeffding penalty;
    no claim of the original ADWIN implementation or guarantee.
    """
    import numpy as np
    from scipy.special import logsumexp
    state=dict(previous or {})
    history=[*state.get("history",[]),score][-32:]
    state["history"]=history
    n=len(history);x=np.asarray(history)
    mu=min(.99,max(.01,baseline+allowance))
    if mode=="page_hinkley":
        count=state.get("count",0)+1
        mean=state.get("mean",0.)+(score-state.get("mean",0.))/count
        total=state.get("total",0.)+score-mean-allowance
        low=min(state.get("low",0.),total)
        state.update(count=count,mean=mean,total=total,low=low)
        v=total-low
    elif mode=="mosum":
        if n<4:return state,None
        m=min(3,n//2);v=abs(x[-m:].mean()-x[-2*m:-m].mean())
    elif mode=="adwin":
        if n<4:return state,None
        candidates=[]
        for j in range(2,n-1):
            # Union-penalized split search, independent bounded-window
            # reference only. Not calibrated for adaptive FedCL scores.
            cut=math.sqrt(.5*(1/j+1/(n-j))*math.log(2*n/.05))
            candidates.append((abs(x[:j].mean()-x[j:].mean())-cut,j))
        v,j=max(candidates)
        if v>0:state["history"]=history[j:]
        v=max(0.,v)
    elif mode=="kswin":
        if n<4:return state,None
        m=min(4,n//2);a=x[-2*m:-m];b=x[-m:];u=np.sort(np.r_[a,b])
        v=float(np.max(np.abs(np.searchsorted(np.sort(a),u,side="right")/m-np.searchsorted(np.sort(b),u,side="right")/m)))
    elif mode in ("shiryaev_roberts","edetector"):
        # For SR use the specified Bernoulli alternative on a thresholded
        # event. For e-detector use a nonnegative predictable betting factor.
        # ARL theorem requires conditional validity of the factor under null.
        if mode=="shiryaev_roberts":
            event=score>mu
            p0=.15;p1=.6
            factor=p1/p0 if event else (1-p1)/(1-p0)
        else:factor=1+.5*(score-mu)/mu
        z=math.log(factor)+float(np.logaddexp(0,state.get("log_sr",-math.inf)))
        state["log_sr"]=z
        return state,1/(1+math.exp(-max(-700.,min(700.,z))))
    elif mode=="glr":
        # Bernoulli one-sided unknown alternative, scan all suffixes >=2.
        bits=(x>mu).astype(float);p0=.15
        v=0.
        for j in range(n-1):
            p=max(p0,min(1-1e-9,float(bits[j:].mean())))
            v=max(v,(n-j)*(p*math.log(p/p0)+(1-p)*math.log((1-p)/(1-p0))))
    elif mode=="variance_scan":
        if n<6:return state,None
        m=min(4,n//2);a=x[-2*m:-m];b=x[-m:]
        v=abs(float(a.var()-b.var()))*4
    else:raise ValueError(mode)
    return state,float(max(0.,v)/(1+max(0.,v)))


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


def conformal_step(previous,score,tie,jitter):
    """Randomized insertion-rank power mixture; exchangeability is required
    for inferential validity, not assumed for adaptive training scores."""
    history=list((previous or {}).get("history",[]))
    prior=(score,tie)
    p=(sum(tuple(v)>prior for v in history)+jitter)/(len(history)+1)
    p=max(1e-300,min(1.,p))
    eps=(.25,.5,.75)
    logs=[v+math.log(e)+(e-1)*math.log(p) for v,e in zip((previous or {}).get("logs",[0.]*3),eps)]
    peak=max(logs);z=peak+math.log(sum(math.exp(v-peak) for v in logs)/len(logs))
    return {"history":[*history,list(prior)],"logs":logs},1/(1+math.exp(-max(-700.,min(700.,z))))

def update_scores(state,scores,refs,r,task,policy,mode,alpha=.35,baseline=.1,allowance=.05,random_seed=0,calibration="fixed",diagnostics=None):
    """Update using only observed pre-decision scores.

    A new task, gap, missing observation or (M1) new reference resets history.
    M2 monitors scores against the causally changing delivered bank. Unknown
    scores stay unknown; no missing value is converted to zero. State is
    checkpointable and offline audit uses the exact same transition.
    """
    if mode not in MODES:raise ValueError(mode)
    if calibration not in ("fixed","warmup"):raise ValueError(calibration)
    if mode=="instant":return dict(scores)
    out={}
    for i,s in sorted(scores.items()):
        if s is None:
            state.pop(i,None);out[i]=None
            if diagnostics is not None:diagnostics[i]={"observed":False,"informative":False,"effective_history":0,"warmup_count":0,"reset":"missing"}
            continue
        s=float(s)
        if not math.isfinite(s) or not 0<=s<=1:raise ValueError("invalid bounded novelty")
        ref=refs.get(i) if policy=="own" else None
        prev=state.get(i)
        valid=prev is not None and (prev["round"],prev["task"],prev["ref"])==(r-1,task,ref)
        streak=(prev.get("observed_streak",0)+1) if valid else 1
        reset=None if valid else "initial" if prev is None else "task" if prev["task"]!=task else "gap" if prev["round"]!=r-1 else "reference"
        warmup=None
        if calibration=="warmup":
            from statistics import median
            warmup=list(prev.get("warmup",[])) if valid else []
            if len(warmup)<3:
                state[i]={"round":r,"task":task,"ref":ref,"value":None,"warmup":[*warmup,s],"observed_streak":streak}
                out[i]=None
                if diagnostics is not None:diagnostics[i]={"observed":True,"informative":False,"effective_history":0,"warmup_count":len(warmup)+1,"reset":reset}
                continue
            center=median(warmup);scale=max(.05,1.4826*median([abs(v-center) for v in warmup]))
            s=1/(1+math.exp(-max(-50.,min(50.,(s-center)/scale))))
            baseline,allowance=.5,.1
            valid=valid and prev["value"] is not None
        if mode in EXTRA_MODES:
            z,val=extra_step(mode,prev["value"] if valid else None,s,baseline,allowance)
        elif mode=="conformal_power":
            import random
            rng=random.Random(f"{random_seed}:conformal:{i}:{task}:{r}")
            z,val=conformal_step(prev["value"] if valid else None,s,rng.random(),rng.random())
        elif mode=="ewma":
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
        state[i]={"round":r,"task":task,"ref":ref,"value":z,"observed_streak":streak}
        if warmup is not None:state[i]["warmup"]=warmup
        if diagnostics is not None:diagnostics[i]={"observed":True,"informative":val is not None,
            "effective_history":max(0,streak-(len(warmup) if warmup is not None else 0)),
            "warmup_count":len(warmup) if warmup is not None else 0,"reset":reset}
        out[i]=val
    return out
