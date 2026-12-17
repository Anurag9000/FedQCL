#!/usr/bin/env python3
"""Controlled finite-horizon distribution-shift benchmark.

Synthetic feature laws are deliberately not CIFAR images or trained neural
observations. Stable fit, calibration and evaluation paths use independent
random seeds. The reference is reused within each path, never between splits.
Calibrate maxima of the ENTIRE sequential trace rather than each look.
"""
import argparse,json,math,sys
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.stats import rankdata
from scipy.special import expit
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"system"))
from flcore.sync.sequential import MODES,update_scores
from research_validation import binomial_interval

NULLS=("iid","heavy_tail","autocorrelated","seasonal")
ALTERNATIVES=("location","scale","variance","tail","mixture","sparse","dense","covariance",
              "nonlinear_dependence","parity","support_novelty","support_disappearance",
              "label_prior","conditional_feature","concept","temporal_dependence",
              "transient","periodic","gradual","recurring","mixed")
DETECTORS=("mean","scale","covariance","ks","joint_rff","loss","composition","conditional_loss",
           "lag_dependence","parity","reference_novelty")

def stream(rng,scenario,rounds=20,n=32,onset=10,severity=1.):
    if scenario not in (*NULLS,*ALTERNATIVES):raise ValueError(scenario)
    ref=rng.normal(size=(n,4));x=rng.normal(size=(rounds,n,4))
    if scenario=="heavy_tail":
        ref=rng.standard_t(5,size=ref.shape)*math.sqrt(3/5)
        x=rng.standard_t(5,size=x.shape)*math.sqrt(3/5)
    if scenario=="seasonal":
        x[:,:,0]+=.35*np.sin(2*np.pi*np.arange(rounds)/5)[:,None]
    if scenario=="autocorrelated":
        for r in range(1,rounds):x[r]=.65*x[r-1]+math.sqrt(1-.65**2)*x[r]
    # Parity: fair signs and independent magnitudes in BOTH regimes.
    # Support disappearance: symmetric separated reference and early windows.
    if scenario=="support_disappearance":
        ref[:,0]=np.sign(ref[:,0])*(1+abs(ref[:,0]))
        x[:,:,0]=np.sign(x[:,:,0])*(1+abs(x[:,:,0]))
    if scenario=="parity":
        pass
    # For every feature-distribution alternative, labels follow a fixed rule
    # after transformation, except explicit prior/concept/conditional cases.
    y=(x[:,:,0]+.3*x[:,:,1]>0).astype(int)
    yr=(ref[:,0]+.3*ref[:,1]>0).astype(int)
    for r in range(onset,rounds):
        z=x[r];a=severity
        if scenario in NULLS:continue
        if scenario=="transient" and r>=onset+2:continue
        if scenario=="recurring" and ((r-onset)//2)%2:continue
        if scenario=="periodic":a*=.5+.5*math.cos(2*math.pi*(r-onset)/4)
        if scenario=="gradual":a*=min(1.,(r-onset+1)/5)
        if scenario in ("location","transient","periodic","gradual","recurring"):z[:,0]+=.8*a
        elif scenario=="scale":z*=1+.5*a
        elif scenario=="variance":z[:,0]*=1+a
        elif scenario=="tail":z[rng.random(n)<.1*a,0]*=5
        elif scenario=="mixture":z[rng.random(n)<.4*a,0]+=2
        elif scenario=="sparse":z[:,3]+=.8*a
        elif scenario=="dense":z+=.25*a
        elif scenario=="covariance":rho=.8*a;z[:,1]=rho*z[:,0]+math.sqrt(1-rho*rho)*z[:,1]
        elif scenario=="nonlinear_dependence":
            # Marginals N(0,1), covariance zero by sign symmetry.
            z[:,1]=abs(z[:,0])*np.sign(z[:,1])
        elif scenario=="parity":z[:,2]=abs(z[:,2])*np.sign(z[:,0])*np.sign(z[:,1])
        elif scenario=="support_novelty":z[rng.random(n)<.2*a,3]+=6
        elif scenario=="support_disappearance":z[:,0]=abs(z[:,0])
        elif scenario=="label_prior":
            # Rejection sampling from a larger fresh pool: preserve X|Y.
            pool=rng.normal(size=(n*20,4));labels=pool[:,0]+.3*pool[:,1]>0
            nn=int(n*(.5+.35*a))
            z[:]=np.concatenate((pool[labels][:nn],pool[~labels][:n-nn]));rng.shuffle(z)
        elif scenario=="conditional_feature":
            z[:,3]+=a*(2*y[r]-1)
        elif scenario=="concept":pass
        elif scenario=="temporal_dependence":z[:]=.8*x[r-1]+.6*z
        elif scenario=="mixed":z[:,0]+=.4*a;z[:,1]*=1+.5*a;z[:,2]+=.4*a*z[:,3]
        y[r]=(z[:,0]+.3*z[:,1]>0).astype(int)
        if scenario=="concept":
            flip=rng.random(n)<a;y[r,flip]=1-y[r,flip]
    return ref,yr,x,y

def losses(z,y):
    score=2*(z[:,0]+.3*z[:,1]);return np.logaddexp(0,score)-y*score

def ks(a,b):
    u=np.sort(np.r_[a,b]);return float(np.max(np.abs(np.searchsorted(np.sort(a),u,side="right")/len(a)-np.searchsorted(np.sort(b),u,side="right")/len(b))))

def quantile_rank(z,ref):
    return (np.sum(ref[:,None]<z[None,:],axis=0)+.5*np.sum(ref[:,None]==z[None,:],axis=0))/len(ref)

def traces(ref,yr,x,y):
    # Fixed feature frequencies chosen independently of simulated evaluation.
    W=np.random.default_rng(2026).normal(size=(4,32))
    emb=lambda z:np.r_[np.cos(z@W).mean(0),np.sin(z@W).mean(0)]
    base=emb(ref);base_loss=losses(ref,yr)
    c0=np.cov(ref,rowvar=False);m0=ref.mean(0);s0=ref.std(0)
    ref_rad=cdist(ref,ref);np.fill_diagonal(ref_rad,np.inf);rad=np.quantile(ref_rad.min(1),.9)
    out=[]
    for r,z in enumerate(x):
        l=losses(z,y[r]);c=np.cov(z,rowvar=False)
        cond=[]
        for k in (0,1):
            if np.any(y[r]==k) and np.any(yr==k):cond.append(abs(l[y[r]==k].mean()-base_loss[yr==k].mean()))
        lag=float(np.mean(z*x[r-1])) if r else 0.
        row=[np.linalg.norm(z.mean(0)-m0),np.linalg.norm(z.std(0)-s0),np.linalg.norm(c-c0),
             max(ks(ref[:,j],z[:,j]) for j in range(4)),np.linalg.norm(emb(z)-base),
             abs(l.mean()-base_loss.mean()),abs(y[r].mean()-yr.mean()),np.mean(cond) if cond else 0.,
             abs(lag),abs(np.sign(z[:,:3]).prod(1).mean()-np.sign(ref[:,:3]).prod(1).mean()),
             np.mean(cdist(z,ref).min(1)>rad)]
        out.append(row)
    return np.asarray(out)

def get_paths(scenario,count,seed,**kwargs):
    return np.stack([traces(*stream(np.random.default_rng(np.random.SeedSequence([seed,i])),scenario,**kwargs)) for i in range(count)])

def scores(raw,fit,method):
    # Per-coordinate empirical null CDF from development paths only.
    ref=np.sort(fit.reshape(-1,fit.shape[-1]),axis=0)
    z=np.stack([np.searchsorted(ref[:,j],raw[:,:,j],side="right")/len(ref) for j in range(raw.shape[-1])],axis=-1)
    if method=="mean":return z.mean(-1)
    if method=="max":return z.max(-1)
    if method=="topk":return np.sort(z,axis=-1)[:,:,-3:].mean(-1)
    if method=="robust":
        med=np.median(fit,axis=(0,1));mad=np.median(abs(fit-med),axis=(0,1)).clip(1e-4,None)
        q=np.maximum(0,(raw-med)/(1.4826*mad)).mean(-1);return q/(1+q)
    if method=="whitened":
        base=fit.reshape(-1,fit.shape[-1]);mu=base.mean(0)
        C=np.cov(base,rowvar=False);C=.8*C+.2*np.diag(np.diag(C))+.001*np.eye(len(mu))
        d=raw-mu;q=np.sqrt(np.maximum(0,np.einsum("...i,ij,...j->...",d,np.linalg.inv(C),d)))
        return q/(1+q)
    raise ValueError(method)

def filter_paths(x,mode):
    out=np.full(x.shape,-1.)
    for i,path in enumerate(x):
        state={}
        for r,v in enumerate(path):
            score=update_scores(state,{0:float(v)},{0:"fixed"},r,0,"own",mode,
                                alpha=.35,baseline=.5,allowance=.05)[0]
            if score is not None:out[i,r]=score
    return out

def alarm_threshold(paths,alpha=.05):
    # Exchangeable independent whole null paths: split-conformal order
    # statistic. Strict > handles ties conservatively. No assumption about
    # independence BETWEEN rounds within a path.
    m=len(paths);rank=math.ceil((m+1)*(1-alpha))
    return float(np.sort(paths.max(1))[rank-1]) if rank<=m else None

def evaluate(paths,threshold,onset=None):
    hit=paths>threshold if threshold is not None else np.zeros_like(paths,dtype=bool)
    n=len(paths);alarm=hit.any(1);first=hit.argmax(1)
    k=int(alarm.sum());out={"paths":n,"alarm_rate":k/n,"ci95":binomial_interval(k,n),
                           "restricted_run_length":float(np.where(alarm,first+1,paths.shape[1]+1).mean())}
    if onset is not None:
        pre=alarm&(first<onset);det=alarm&(first>=onset)
        out.update(prechange_false_alarm=float(pre.mean()),postchange_detection=float(det.mean()),
                   miss_fraction=float((~alarm).mean()),delay_mean=float((first[det]-onset).mean()) if det.any() else None,
                   delay_median=float(np.median(first[det]-onset)) if det.any() else None,
                   detection_within_3=float(np.mean(det&(first-onset<=3))))
    return out

def statistic(name,a,b):
    if name=="welch":
        v=a.var(0,ddof=1)/len(a)+b.var(0,ddof=1)/len(b)
        return float(np.max(abs(a.mean(0)-b.mean(0))/np.sqrt(v+1e-8)))
    if name=="brown_forsythe":
        return statistic("welch",abs(a-np.median(a,axis=0)),abs(b-np.median(b,axis=0)))
    if name=="covariance":return float(np.linalg.norm(np.cov(a,rowvar=False)-np.cov(b,rowvar=False)))
    if name=="mmd_u":
        K=lambda x,y:np.exp(-cdist(x,y,"sqeuclidean")/4)
        aa=K(a,a);bb=K(b,b)
        return float((aa.sum()-len(a))/(len(a)*(len(a)-1))+(bb.sum()-len(b))/(len(b)*(len(b)-1))-2*K(a,b).mean())
    if name=="energy":return float(2*cdist(a,b).mean()-cdist(a,a).mean()-cdist(b,b).mean())
    if name in ("mst","knn"):
        z=np.r_[a,b];d=cdist(z,z);labels=np.arange(len(z))>=len(a)
        if name=="mst":
            # Positive epsilon permits genuine coincident points as edges.
            d+=1e-12;np.fill_diagonal(d,0.)
            i,j=minimum_spanning_tree(d).nonzero()
        else:
            np.fill_diagonal(d,np.inf);j=np.argsort(d,axis=1,kind="stable")[:,:3].flatten();i=np.repeat(np.arange(len(z)),3)
        return float(np.mean(labels[i]==labels[j]))
    if name=="classifier":
        n=min(len(a),len(b))//2
        x=np.r_[a[:n],b[:n]];y=np.r_[np.zeros(n),np.ones(n)]
        mu=x.mean(0);sd=x.std(0).clip(1e-4,None)
        design=lambda z:np.c_[np.ones(len(z)),(z-mu)/sd]
        X=design(x);w=np.zeros(X.shape[1])
        for _ in range(40):w-=.1*(X.T@(expit(X@w)-y)/len(X)+.05*w)
        p=design(a[n:2*n])@w;q=design(b[n:2*n])@w
        return float(np.mean((q[:,None]>p[None,:])+.5*(q[:,None]==p[None,:])))
    raise ValueError(name)

def permutation(name,a,b,rng,reps=99):
    # Valid only under exchangeable pooled iid rows; refit classifier and
    # re-estimate every data-dependent transform within each permutation.
    observed=statistic(name,a,b);pooled=np.r_[a,b];n=len(a);hits=0
    for _ in range(reps):
        ix=rng.permutation(len(pooled));hits+=statistic(name,pooled[ix[:n]],pooled[ix[n:]])>=observed
    return {"effect":observed,"p":(1+hits)/(reps+1),"permutations":reps}

def examples():
    # Eight report failure modes, exact population or deterministic identities.
    from math import log
    p=np.full(8,1/8);q=np.array([.25,0,0,.25,0,.25,.25,0])
    assert abs(.5*abs(p-q).sum()-.5)<1e-12
    assert abs(.8*math.sqrt(2)-math.sqrt(1.28))<1e-12
    assert max(0,-1)==max(0,-10) and abs(-1-(-10))==9
    assert .5*(0*1-1)**2==.5*(0*3-1)**2 and abs(-1-(-3))==2
    assert abs((.2*.1+.8*.5)-(.8*.1+.2*.5)-.24)<1e-12
    return {"gaussian_mean_w2":.5,"covariance_frobenius":math.sqrt(1.28),
            "parity_tv":.5,"parity_forward_kl":log(2),"parity_reverse_kl":"infinite",
            "hidden_relu_w1":9.,"stable_loss_gradient_w1":2.,"curvature_before_after":[1,9],
            "concept_accuracy_before_after":[1,0],"stationary_ar_marginal_variance":.36/(1-.8**2),
            "composition_loss_difference":.24,"nuisance_observability":"fixed projection can erase shift"}

def screening_scalar_panel(seed,count):
    """Independent synthetic bounded-score paths at the real 10-round
    screening horizon. The first round initializes a causal reference;
    missing observations and reference refreshes reset scalar state.
    Calibration is on whole null paths, never on evaluation observations.
    """
    from flcore.sync.sequential import screening_horizon_ok
    h=10;onset=5
    def sample(scenario,split):
        rng=np.random.default_rng(np.random.SeedSequence([seed,split]))
        a=rng.beta(2,18,(count,h))
        if scenario=="dependent":
            for r in range(1,h):a[:,r]=.7*a[:,r-1]+.3*a[:,r]
        if scenario=="persistent":a[:,onset:]=rng.beta(8,12,(count,h-onset))
        if scenario=="transient":a[:,onset:onset+1]=rng.beta(8,12,(count,1))
        return a
    scenarios=("iid","dependent","persistent","transient","missing","reference_reset")
    cal=sample("iid",0);test={s:sample(s,j+1) for j,s in enumerate(scenarios)}
    def trace(a,mode,calibration,scenario,split):
        out=np.full(a.shape,-1.)
        for i,path in enumerate(a):
            state={}
            for r,v in enumerate(path):
                ref="fixed" if scenario!="reference_reset" or r<4 else "refreshed"
                value=None if r==0 or (scenario=="missing" and r==4) else float(v)
                score=update_scores(state,{0:value},{0:ref},r,0,"own",mode,
                                    baseline=.1,allowance=.05,calibration=calibration,random_seed=int(np.random.SeedSequence([seed,split,i]).generate_state(1)[0]))[0]
                if score is not None:out[i,r]=score
        return out
    records=[]
    for mode in MODES:
        for calibration in ("fixed","warmup"):
            if mode=="instant":
                if calibration!="fixed":continue
            elif not screening_horizon_ok(6,"default",mode,calibration=="warmup",h):continue
            fit=trace(cal,mode,calibration,"iid",0)
            threshold=alarm_threshold(fit) if np.any(fit>=0) else None
            results={}
            for split,(scenario,a) in enumerate(test.items(),1):
                z=trace(a,mode,calibration,scenario,split)
                results[scenario]={**evaluate(z,threshold,onset if scenario in ("persistent","transient") else None),
                    "informative_fraction":float(np.mean(z>=0)),
                    "paths_with_score":int(np.sum(np.any(z>=0,axis=1)))}
            records.append({"method":mode,"calibration":calibration,"threshold":threshold,
                            "calibration_paths_with_score":int(np.sum(np.any(fit>=0,axis=1))),"results":results})
    return {"horizon":h,"onset":onset,"methods":records,
            "scope":"synthetic bounded scalar scores; whole-path calibration under iid null only, not trained FedCL error control"}

def screening_multivariate_panel(seed,count):
    """Matched independent whole-path calibration at the ten-round screen horizon."""
    from flcore.sync.shift_multivariate import MODES as MV,step
    rng=np.random.default_rng(seed);h=10;d=16;onset=5
    def sample(scenario):
        a=rng.normal(0,.12,(count,h,d))
        if scenario=="dependent":
            for r in range(1,h):a[:,r]=.7*a[:,r-1]+.7*a[:,r]
        if scenario=="sparse":a[:,onset:,1]+=.55
        if scenario=="dense":a[:,onset:]+=.3
        return np.clip(a,-1,1)
    cal=sample("iid");tests={s:sample(s) for s in ("iid","dependent","sparse","dense","missing")}
    def traces(a,mode,form,fit,missing=False,split=0):
        out=np.full(a.shape[:2],-1.)
        for i,path in enumerate(a):
            state={}
            for r,v in enumerate(path):
                v=None if missing and r==4 else np.abs(v) if form=="magnitude" else v
                score=step(state,v,r,0,mode,form,fit,random_seed=int(np.random.SeedSequence([seed,split,i]).generate_state(1)[0]))
                if score is not None:out[i,r]=score
        return out
    rows=[]
    for mode in MV[1:]:
        for form in ("magnitude","signed"):
            for fit in (3,5):
                threshold=alarm_threshold(traces(cal,mode,form,fit))
                results={}
                for split,(s,a) in enumerate(tests.items(),1):
                    trace=traces(a,mode,form,fit,s=="missing",split)
                    results[s]={**evaluate(trace,threshold,onset if s in ("sparse","dense") else None),"informative_fraction":float(np.mean(trace>=0))}
                rows.append({"method":mode,"form":form,"fit":fit,"threshold":threshold,"results":results})
    return {"horizon":h,"dimensions":d,"onset":onset,"methods":rows,"scope":"synthetic whole-path calibration; not adaptive FedCL error control"}

def benchmark(seed=19031,count=64):
    # Calibration split is large enough for finite-horizon .05 order statistic.
    fit=get_paths("iid",count,seed);cal=get_paths("iid",count,seed+1)
    tests={s:get_paths(s,count,seed+100+i) for i,s in enumerate((*NULLS,*ALTERNATIVES))}
    results=[]
    # Each raw statistic, plus five fusion variants, independently calibrated.
    for j,name in enumerate(DETECTORS):
        a=cal[:,:,j];threshold=alarm_threshold(a)
        results.append({"detector":name,"method":"instant","threshold":threshold,
                        "results":{s:evaluate(v[:,:,j],threshold,None if s in NULLS else 10) for s,v in tests.items()}})
    for method in ("mean","max","topk","robust","whitened"):
        a=scores(cal,fit,method);all_scores={s:scores(v,fit,method) for s,v in tests.items()}
        for mode in MODES if method=="mean" else ("instant",):
            trace=filter_paths(a,mode);threshold=alarm_threshold(trace)
            results.append({"detector":"fusion_"+method,"method":mode,"threshold":threshold,
                            "results":{s:evaluate(filter_paths(v,mode),threshold,None if s in NULLS else 10) for s,v in all_scores.items()}})
    rng=np.random.default_rng(seed+2)
    paired=[]
    for name in ("welch","brown_forsythe","covariance","mmd_u","energy","mst","knn","classifier"):
        for scenario in ("iid","location","covariance","parity"):
            a,_,b,_=stream(rng,scenario)
            paired.append({"test":name,"scenario":scenario,**permutation(name,a,b[-1],rng,39)})
    from shift_evidence import synthetic as evidence
    return {"schema":1,"evidence_calibration":evidence(seed+3),"screening_multivariate":screening_multivariate_panel(seed+4,count),"screening_scalar":screening_scalar_panel(seed+5,count),"seed":seed,"paths_per_split":count,"horizon":20,"shift_onset":10,"sample_size":32,
            "nulls":list(NULLS),"alternatives":list(ALTERNATIVES),"methods":results,"iid_permutation_examples":paired,
            "analytic_examples":examples(),"semantics":"Synthetic finite-horizon calibration under matched iid null; other stable streams stress-test transfer. Restricted run length is right-censored at H+1, not infinite-horizon ARL. No CIFAR performance or live FedCL guarantees."}
def main():
    p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=19031);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    data=benchmark(a.seed);a.output.parent.mkdir(parents=True,exist_ok=True);tmp=a.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n");tmp.replace(a.output)
if __name__=="__main__":main()
