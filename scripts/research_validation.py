#!/usr/bin/env python3
"""Reproducible synthetic estimator validation and independent paired inference.

Simulation is under declared distributions, not a calibration guarantee for
non-IID trained clients. Confirmatory inputs must be independent matched
trajectory pairs, never round/client-level pseudo-replicates.
"""
import argparse,json,math,sys
from pathlib import Path
import numpy as np
from scipy.stats import beta,t as student_t
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"system"))
from flcore.sync.sequential import bocpd_step,betting_step

def binomial_interval(k,n,alpha=.05):
    if not 0<=k<=n or n<=0:raise ValueError("binomial count")
    return [0. if k==0 else float(beta.ppf(alpha/2,k,n-k+1)),
            1. if k==n else float(beta.ppf(1-alpha/2,k+1,n-k))]

def alarm_summary(trace,threshold,onset=None):
    hit=trace>=threshold
    alarm=hit.any(1);first=hit.argmax(1)
    n=len(alarm);k=int(alarm.sum())
    result={"n":n,"alarms":k,"alarm_fraction":k/n,"binomial_ci95":binomial_interval(k,n)}
    if onset is not None:
        pre=alarm&(first<onset);detected=alarm&(first>=onset)
        result.update(prechange_alarm_fraction=float(pre.mean()),postchange_first_alarm_fraction=float(detected.mean()),
                      mean_delay=float((first[detected]-onset).mean()) if detected.any() else None)
    return result

def betting_trace(x,mu=.15):
    bets=np.array([.1,.25,.5,.75])
    logs=np.cumsum(np.log1p((x[:,:,None]-mu)*bets[None,None,:]/mu),axis=1)
    peak=logs.max(2)
    return peak+np.log(np.exp(logs-peak[:,:,None]).mean(2))

def bocpd_trace(x):
    # Exercise the exact online production recursion; finite histories only.
    out=np.zeros(x.shape)
    for i,values in enumerate(x):
        state=None
        for r,b in enumerate(values):
            state=bocpd_step(state,int(b>.15))
            out[i,r]=sum(v[0] for v in state[:2]) if len(state)>=4 else 0.
    return out

def quantile_reliability(rng,repetitions=256):
    result=[]
    # True W1 and W2 equal the absolute location shift for equal-scale normals.
    for n in (16,32,64,128):
        a=rng.normal(size=(repetitions,n))
        b=rng.normal(size=(repetitions,n))
        for shift in (0.,.5):
            for bins in (11,21,41):
                grid=np.linspace(0,1,bins)
                qa=np.quantile(a,grid,axis=1).T
                qb=np.quantile(b+shift,grid,axis=1).T
                diff=np.abs(qa-qb)
                for power in (1,2):
                    v=diff**power
                    estimates=((v[:,0]/2+v[:,-1]/2+v[:,1:-1].sum(1))/(bins-1))**(1/power)
                    result.append({"sample_size":n,"grid":bins,"power":power,"true_distance":shift,
                                   "mean":float(estimates.mean()),"bias":float(estimates.mean()-shift),
                                   "rmse":float(np.sqrt(np.mean((estimates-shift)**2))),
                                   "sd":float(estimates.std(ddof=1)),"repetitions":repetitions})
    return result

def synthetic(seed=90210):
    rng=np.random.default_rng(seed);n=4096;rounds=50;onset=25;mu=.15
    null=(rng.random((n,rounds))<mu).astype(float)
    # Dependent null with predictable conditional mean <= mu.
    dependent=np.zeros((n,rounds))
    for r in range(rounds):
        p=mu if r==0 else np.where(dependent[:,r-1]>0,mu/2,mu)
        dependent[:,r]=rng.random(n)<p
    shift=(rng.random((n,rounds))<np.where(np.arange(rounds)<onset,mu,.6)).astype(float)
    # Compare vectorized simulation to the exact production betting recursion.
    state=None;trace=betting_trace(null[:1])
    for r,v in enumerate(null[0]):
        state,log_e=betting_step(state,float(v),mu)
        if abs(log_e-trace[0,r])>1e-9:raise RuntimeError("production/simulation mismatch")
    eprocess={"threshold_e":20.,"conditional_null_mean_bound":mu,
              "iid_null":alarm_summary(betting_trace(null),math.log(20)),
              "dependent_null":alarm_summary(betting_trace(dependent),math.log(20)),
              "persistent_shift":alarm_summary(betting_trace(shift),math.log(20),onset)}
    # Independent calibration/evaluation paths; empirical threshold only.
    m=512
    cal=bocpd_trace((rng.random((m,rounds))<mu).astype(float))
    threshold=float(np.quantile(cal.max(1),.95,method="higher"))
    eval_null=bocpd_trace((rng.random((m,rounds))<mu).astype(float))
    eval_shift=bocpd_trace((rng.random((m,rounds))<np.where(np.arange(rounds)<onset,mu,.6)).astype(float))
    change={"threshold":threshold,"calibration_paths":m,"test_null":alarm_summary(eval_null,threshold),
            "test_shift":alarm_summary(eval_shift,threshold,onset),"semantics":"independent simulated calibration only"}
    return {"schema":1,"seed":seed,"rounds":rounds,"shift_onset_zero_based":onset,
            "eprocess":eprocess,"bocpd":change,"quantile_reliability":quantile_reliability(rng),
            "limitations":"Synthetic model-specific results; per-segment e-process guarantee assumes conditional null. Not observed FedCL false-alarm rates or confirmation results."}

def adjust(pvalues,method):
    p=np.asarray(pvalues,dtype=float);n=len(p)
    if p.ndim!=1 or not np.isfinite(p).all() or np.any((p<0)|(p>1)):raise ValueError("invalid p-values")
    if not n:return []
    order=np.argsort(p,kind="stable");q=p[order];r=np.arange(1,n+1)
    if method=="holm":adj=np.maximum.accumulate((n-r+1)*q)
    elif method in ("bh","by"):
        c=sum(1/i for i in r) if method=="by" else 1.
        adj=np.minimum.accumulate((c*n*q/r)[::-1])[::-1]
    else:raise ValueError(method)
    out=np.empty(n);out[order]=np.clip(adj,0,1)
    return out.tolist()

def paired_inference(differences,margin,seed=2718):
    """Positive values favor candidate; margin is predeclared positive.

    T intervals/TOST assume independent approximately normal paired
    differences. Percentile bootstrap is exploratory with modest n.
    """
    x=np.asarray(differences,dtype=float);n=len(x)
    if n<5 or not np.isfinite(x).all() or not math.isfinite(margin) or margin<=0:
        raise ValueError("require >=5 independent pairs and positive prespecified margin")
    mean=float(x.mean());sd=float(x.std(ddof=1));se=sd/math.sqrt(n)
    out={"pairs":n,"mean":mean,"sd":sd,"margin":margin,"assumption":"independent paired differences; t approximation"}
    # Zero variance is a degenerate sampling estimate, not proof of equivalence.
    if se<=1e-12:
        return {**out,"ci95":None,"bootstrap_ci95":None,"noninferiority_p":None,"equivalence_p":None}
    half=float(student_t.ppf(.975,n-1))*se
    rng=np.random.default_rng(seed)
    res=x[rng.integers(n,size=(4096,n))].mean(1)
    return {**out,"ci95":[mean-half,mean+half],"bootstrap_ci95":np.quantile(res,[.025,.975]).tolist(),
            "noninferiority_p":float(student_t.sf((mean+margin)/se,n-1)),
            "equivalence_p":max(float(student_t.sf((mean+margin)/se,n-1)),float(student_t.cdf((mean-margin)/se,n-1)))}

def confirm(spec):
    # A predeclared family of hypotheses, shared independent group labels.
    rows=[];seen=set()
    for h in spec["hypotheses"]:
        if h["id"] in seen:raise ValueError("duplicate hypothesis")
        seen.add(h["id"]);pairs=h["pairs"];groups=[x["group"] for x in pairs]
        if len(set(groups))!=len(groups):raise ValueError("duplicate independent pair group")
        rows.append({"id":h["id"],**paired_inference([p["candidate"]-p["reference"] for p in pairs],h["margin"])})
    # Keep the full declared family in multiplicity adjustment. Degenerate
    # outcomes receive conservative p=1 for correction, not a claimed result.
    for key in ("noninferiority_p","equivalence_p"):
        p=[r[key] if r[key] is not None else 1. for r in rows]
        for method in ("holm","bh","by"):
            for row,value in zip(rows,adjust(p,method)):
                row[key+"_"+method]=value if row[key] is not None else None
    return {"schema":1,"results":rows,"warning":"Caller must establish independent paired groups, predeclare margin and hypotheses, and avoid test-set tuning. BH requires appropriate dependence conditions."}

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True)
    p.add_argument("--seed",type=int,default=90210);p.add_argument("--paired-spec",type=Path)
    a=p.parse_args()
    result=confirm(json.loads(a.paired_spec.read_text())) if a.paired_spec else synthetic(a.seed)
    a.output.parent.mkdir(parents=True,exist_ok=True);tmp=a.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n");tmp.replace(a.output)
if __name__=="__main__":main()
