"""Path-level calibration and exchangeable-score evidence.

Thresholds are computed before evaluation on independent calibration
trajectories. Real FedCL alarm analysis is OFFLINE; thresholds are not used
to change the selection policy that generated those trajectories.
"""
import math
import numpy as np
from scipy.special import logsumexp
from research_validation import binomial_interval

def path_threshold(cal,alpha=.05):
    cal=np.asarray(cal,float)
    if cal.ndim!=2 or not len(cal) or not np.isfinite(cal).all() or not 0<alpha<1:raise ValueError("invalid calibration panel")
    rank=math.ceil((len(cal)+1)*(1-alpha))
    return float(np.sort(cal.max(1))[rank-1]) if rank<=len(cal) else None

def alpha_spending(cal,test,alpha=.05):
    """Finite horizon union bound with exchangeable path-level replicates.

    Per-look conservative conformal p-values; dependence across looks and
    clients within a path is permitted. Each row is one independent path.
    """
    cal=np.asarray(cal,float);test=np.asarray(test,float)
    if cal.ndim!=2 or test.ndim!=2 or cal.shape[1]!=test.shape[1] or not np.isfinite(cal).all() or not np.isfinite(test).all() or not len(cal) or not len(test):raise ValueError("invalid panel")
    p=(1+(cal[:,None,:]>=test[None,:,:]).sum(0))/(len(cal)+1)
    level=alpha/cal.shape[1]
    return {"per_look_alpha":level,"min_attainable_p":1/(len(cal)+1),
            "eligible":bool(1/(len(cal)+1)<=level),"alarms":p<=level,"p":p}

def conformal_martingale(paths,seed=2027):
    """Power-betting mixture on randomized insertion ranks.

    Exact e-process under exchangeability of the entire scalar score
    sequence (predefined scoring, iid independent randomizers). Not
    generally applicable to adaptively trained or selected FedCL scores.
    """
    x=np.asarray(paths,float)
    if x.ndim!=2 or not np.isfinite(x).all():raise ValueError("invalid conformal input")
    rng=np.random.default_rng(seed);tie=rng.random(x.shape);jitter=rng.random(x.shape)
    p=np.empty(x.shape)
    for r in range(x.shape[1]):
        greater=(x[:,:r]>x[:,r:r+1])|((x[:,:r]==x[:,r:r+1])&(tie[:,:r]>tie[:,r:r+1]))
        p[:,r]=(greater.sum(1)+jitter[:,r])/(r+1)
    p=np.maximum(p,np.finfo(float).tiny)
    eps=np.array([.25,.5,.75])
    logs=np.cumsum(np.log(eps)+(eps-1)*np.log(p[:,:,None]),axis=1)
    return logsumexp(logs,axis=2)-math.log(len(eps))

def alarm_metrics(hit,onset=None):
    hit=np.asarray(hit,bool);n,H=hit.shape
    if n==0 or H==0:raise ValueError("empty alarm matrix")
    alarm=hit.any(1);first=hit.argmax(1);k=int(alarm.sum())
    out={"paths":n,"alarm_fraction":k/n,"ci95":binomial_interval(k,n),
         "restricted_run_length":float(np.where(alarm,first+1,H+1).mean())}
    if onset is not None:
        pre=alarm&(first<onset);detected=alarm&(first>=onset)
        out.update(prechange_alarm_fraction=float(pre.mean()),postchange_first_alarm_fraction=float(detected.mean()),
                   missed_fraction=float((~alarm).mean()),delay_mean=float((first[detected]-onset).mean()) if detected.any() else None)
    return out

def synthetic(seed=5871):
    rng=np.random.default_rng(seed);H=20;m=1024;n=1024;onset=10
    cal=rng.normal(size=(m,H));null=rng.normal(size=(n,H));shift=rng.normal(size=(n,H));shift[:,onset:]+=1.5
    tau=path_threshold(cal)
    # Dependent stable paths must be calibrated against the SAME law.
    def ar(count):
        x=rng.normal(size=(count,H))
        for r in range(1,H):x[:,r]=.8*x[:,r-1]+.6*x[:,r]
        return x
    arcal,artest=ar(m),ar(n);tau_ar=path_threshold(arcal)
    tied=rng.integers(0,4,size=(n,H));tied_shift=tied.copy();tied_shift[:,onset:]+=2
    methods={}
    for name,xx,when in (("iid_null",null,None),("mean_shift",shift,onset)):
        a=alpha_spending(cal,xx)
        methods[name]={"whole_path_max":alarm_metrics(xx>tau,when),"alpha_spending":alarm_metrics(a["alarms"],when),
                       "conformal_power_mixture":alarm_metrics(conformal_martingale(xx,seed+1)>=math.log(20),when)}
    methods["dependent_null"]={"matched_path_max":alarm_metrics(artest>tau_ar),"matched_alpha_spending":alarm_metrics(alpha_spending(arcal,artest)["alarms"]),
                               "exchangeability_violation_stress":alarm_metrics(conformal_martingale(artest,seed+2)>=math.log(20))}
    methods["tied_null"]={"conformal_power_mixture":alarm_metrics(conformal_martingale(tied,seed+3)>=math.log(20))}
    methods["tied_shift"]={"conformal_power_mixture":alarm_metrics(conformal_martingale(tied_shift,seed+3)>=math.log(20),onset)}
    return {"schema":1,"seed":seed,"alpha":.05,"horizon":H,"calibration_paths":m,"evaluation_paths":n,
            "threshold":tau,"matched_dependent_threshold":tau_ar,"methods":methods,
            "semantics":"Whole-path exchangeability for max calibration and per-look alpha spending; score exchangeability for insertion-rank martingale. Dependent stress result is not guaranteed."}

def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=5871);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    a.output.parent.mkdir(parents=True,exist_ok=True);tmp=a.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(synthetic(a.seed),sort_keys=True,indent=2,allow_nan=False)+"\n");tmp.replace(a.output)
if __name__=="__main__":main()
