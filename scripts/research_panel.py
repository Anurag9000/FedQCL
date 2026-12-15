#!/usr/bin/env python3
"""Independent-run metric prediction, agreement and balanced variance analyses.

A single S14/seed-42 screen cannot supply independent confirmation. This
module refuses inadequate panels rather than treating clients or rounds as
replicates. The caller supplies a preregistered, provenance-linked table;
features must be measured on the same run/checkpoint, strictly before the
target. No test-set accuracy may be used for model or subset selection.
"""
import argparse,json,math
from itertools import combinations
from pathlib import Path
import numpy as np

def agreement(a,b):
    x,y=np.asarray(a,float),np.asarray(b,float)
    if x.shape!=y.shape or x.ndim!=1 or len(x)<5 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("at least five independent paired measurements")
    d=x-y;bias=float(d.mean());sd=float(d.std(ddof=1))
    return {"n":len(d),"bias":bias,"difference_sd":sd,"limits_of_agreement":[bias-1.96*sd,bias+1.96*sd],
            "mean_difference_pairs":np.column_stack(((x+y)/2,d)).tolist(),
            "semantics":"descriptive normal-approximation limits; independent target units"}

def repeatability(matrix):
    x=np.asarray(matrix,float)
    if x.ndim!=2 or min(x.shape)<2 or x.shape[0]<5 or not np.isfinite(x).all():
        raise ValueError("require >=5 independent target units and >=2 repeated estimators")
    n,k=x.shape;grand=x.mean();r=x.mean(1);c=x.mean(0)
    msr=k*np.sum((r-grand)**2)/(n-1)
    msc=n*np.sum((c-grand)**2)/(k-1)
    mse=np.sum((x-r[:,None]-c[None,:]+grand)**2)/((n-1)*(k-1))
    den=msr+(k-1)*mse+k*(msc-mse)/n
    return {"targets":n,"replicates":k,"icc_absolute_single":float((msr-mse)/den) if den>1e-12 else None,
            "within_target_sd":float(np.sqrt(np.mean(x.var(1,ddof=1)))),"target_mean_square":float(msr),
            "replicate_mean_square":float(msc),"residual_mean_square":float(mse)}

def balanced_variance(x,axes):
    """Orthogonal finite crossed ANOVA decomposition, not REML variance inference."""
    a=np.asarray(x,float)
    if a.ndim!=len(axes) or len(set(axes))!=len(axes) or not 2<=a.ndim<=4 or min(a.shape)<2 or not np.isfinite(a).all():
        raise ValueError("complete balanced finite array with 2–4 named factors")
    total=float(np.sum((a-a.mean())**2));effects={():np.full(a.shape,a.mean())};out={}
    for k in range(1,a.ndim+1):
        for S in combinations(range(a.ndim),k):
            other=tuple(i for i in range(a.ndim) if i not in S)
            e=np.broadcast_to(a.mean(axis=other,keepdims=True) if other else a,a.shape).copy()
            for T,v in effects.items():
                if set(T)<set(S):e-=v
            effects[S]=e
            ss=float(np.sum(e*e));out["×".join(axes[i] for i in S)]={"sum_squares":ss,"fraction":ss/total if total>0 else None}
    if abs(sum(v["sum_squares"] for v in out.values())-total)>1e-8*max(1.,total):raise ValueError("variance decomposition")
    return {"total_ss":total,"effects":out,"semantics":"balanced finite crossed decomposition, highest interaction includes residual"}

def weights(groups):
    counts={g:groups.count(g) for g in set(groups)}
    w=np.asarray([1/counts[g] for g in groups]);return w/w.mean()

def train(X,y,g,indices):
    x=X[:,indices];w=weights(g)
    center=np.average(x,axis=0,weights=w)
    scale=np.sqrt(np.average((x-center)**2,axis=0,weights=w)).clip(1e-8,None)
    design=np.column_stack((np.ones(len(x)),(x-center)/scale))
    reg=np.eye(design.shape[1]);reg[0,0]=0.
    coef=np.linalg.solve((design.T*w)@design+reg,design.T@(w*y))
    return center,scale,coef

def predict(model,X,indices):
    center,scale,b=model
    return b[0]+((X[:,indices]-center)/scale)@b[1:]

def rmse(y,p,g):
    return float(np.sqrt(np.average((y-p)**2,weights=weights(g))))

def crossval(X,y,g,indices):
    group=np.asarray(g);pred=np.empty(len(y))
    for value in sorted(set(g)):
        test=group==value;keep=~test
        pred[test]=predict(train(X[keep],y[keep],group[keep].tolist(),indices),X[test],indices)
    return rmse(y,pred,g)

def panel(spec):
    names=spec["features"];cost=np.asarray(spec["feature_costs"],float);records=spec["rows"]
    if not names or len(names)>64 or len(set(names))!=len(names) or len(cost)!=len(names) or np.any(cost<=0) or not np.isfinite(cost).all():
        raise ValueError("1–64 named features and positive fixed costs")
    tolerance=float(spec["relative_rmse_tolerance"])
    if not 0<=tolerance<=1:raise ValueError("prespecify subset tolerance")
    if len({r["run_id"] for r in records})!=len(records):raise ValueError("one row per run")
    for r in records:
        if not r.get("source_sha256") or len(r["source_sha256"])!=64 or r["feature_round"]>=r["target_round"] or r["target_split"]!="validation":
            raise ValueError("require provenance, strict time ordering and validation targets")
        if r["split"] not in ("fit","test"):raise ValueError("panel split")
    fit=[r for r in records if r["split"]=="fit"];test=[r for r in records if r["split"]=="test"]
    def unpack(rows):
        X=np.asarray([r["values"] for r in rows],float);y=np.asarray([r["target"] for r in rows],float)
        g=[str(r["group"]) for r in rows]
        if X.ndim!=2 or X.shape[1]!=len(names) or len(set(g))<5 or not np.isfinite(X).all() or not np.isfinite(y).all():
            raise ValueError("require >=5 independent groups per split and complete finite features")
        return X,y,g
    X,y,g=unpack(fit);Z,z,h=unpack(test)
    if set(g)&set(h):raise ValueError("overlapping independent groups")
    indices=list(range(len(names)))
    full_cv=crossval(X,y,g,indices)
    # Greedy training-only cost-aware subset selection; held-out data never
    # enter the search. Stop as soon as full-CV tolerance is satisfied.
    chosen=[];current=crossval(X,y,g,chosen)
    while current>full_cv*(1+tolerance)+1e-12 and len(chosen)<len(indices):
        candidates=[(i,crossval(X,y,g,[*chosen,i])) for i in indices if i not in chosen]
        i,next_score=max(candidates,key=lambda v:((current-v[1])/cost[v[0]],-v[1],-v[0]))
        chosen.append(i);current=next_score
    full=predict(train(X,y,g,indices),Z,indices)
    reduced=predict(train(X,y,g,chosen),Z,chosen)
    baseline=np.full(len(z),np.average(y,weights=weights(g)))
    importance={}
    for i,name in enumerate(names):
        keep=[j for j in indices if j!=i]
        pred=predict(train(X,y,g,keep),Z,keep)
        importance[name]=rmse(z,pred,h)-rmse(z,full,h)
    invariance={}
    for setting in sorted({r["setting"] for r in test}):
        mask=np.array([r["setting"]==setting for r in test]);gg=np.asarray(h)[mask].tolist()
        invariance[setting]={"independent_groups":len(set(gg)),"full_rmse":rmse(z[mask],full[mask],gg),
                             "subset_rmse":rmse(z[mask],reduced[mask],gg),
                             "mean_residual":float(np.average(z[mask]-full[mask],weights=weights(gg)))}
    # Descriptive negative control: fit on cyclically reassigned group-average
    # outcomes, preserving group sizes and no evaluation targets.
    keys=sorted(set(g));means={k:float(np.mean(y[np.asarray(g)==k])) for k in keys}
    shifted={k:means[keys[(i+1)%len(keys)]] for i,k in enumerate(keys)}
    null_y=np.asarray([shifted[k] for k in g]);null=predict(train(X,null_y,g,indices),Z,indices)
    return {"fit_groups":len(set(g)),"test_groups":len(set(h)),"full_training_group_cv_rmse":full_cv,
            "subset_training_group_cv_rmse":current,"selected_features":[names[i] for i in chosen],
            "subset_cost":float(cost[chosen].sum()),"full_cost":float(cost.sum()),
            "full_heldout_rmse":rmse(z,full,h),"subset_heldout_rmse":rmse(z,reduced,h),
            "intercept_heldout_rmse":rmse(z,baseline,h),"group_reassignment_control_rmse":rmse(z,null,h),
            "conditional_leave_one_out_rmse_increase":importance,"setting_invariance":invariance,
            "fit_feature_correlation":{f"{names[i]}:{names[j]}":float(np.corrcoef(X[:,i],X[:,j])[0,1]) if X[:,i].std()>0 and X[:,j].std()>0 else None for i,j in combinations(indices,2)},
            "semantics":"held-out complete independent groups; greedy cost-aware predictive subset; no causality claim"}

def eligibility(train):
    groups={(j["config"]["setting_id"],j["config"]["partition_seed"],j["config"]["training_seed"]) for j in train}
    return {"schema":1,"setting_seed_groups":len(groups),"status":"requires_predeclared_independent_panel",
            "reason":"Screen trajectories use different selectors on shared data/seed, not independent same-state multi-metric replicates. Confirmatory panel must be supplied with independent group split and provenance.",
            "available_analyses":["cross-run prediction","conditional importance","cost-aware minimal subset","setting invariance","metric redundancy","negative control","ICC repeatability","Bland–Altman agreement","balanced variance decomposition"]}

def main():
    p=argparse.ArgumentParser();p.add_argument("--spec",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    s=json.loads(a.spec.read_text());out={"schema":1}
    if "prediction" in s:out["prediction"]=panel(s["prediction"])
    if "repeatability" in s:out["repeatability"]=repeatability(s["repeatability"])
    if "agreement" in s:out["agreement"]=agreement(*s["agreement"])
    if "variance" in s:out["variance"]=balanced_variance(s["variance"]["values"],s["variance"]["axes"])
    if len(out)==1:raise ValueError("no declared analysis")
    a.output.parent.mkdir(parents=True,exist_ok=True);tmp=a.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");tmp.replace(a.output)
if __name__=="__main__":main()
