"""Independent synthetic qualification plus real campaign-only analyses.

No production results are manufactured from synthetic paths. Independent
trajectory groups, not rounds/clients, are the inference unit. All real
analysis is offline, after artifact validation, never an admission input.
"""
import argparse,json,math,sys
from pathlib import Path
from collections import defaultdict
from itertools import product
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"system"))
from flcore.sync.quantile_compactor import compact_numpy

def confidence_sequence(x,alpha=.05):
    # Hoeffding plus summable per-look spending. Valid for bounded [0,1]
    # observations with fixed conditional mean, including adapted sequences.
    x=np.asarray(x,float)
    if x.ndim!=2 or not np.isfinite(x).all() or np.any((x<0)|(x>1)) or not 0<alpha<1:raise ValueError("bounded paths required")
    t=np.arange(1,x.shape[1]+1);spend=6*alpha/(math.pi**2*t*t)
    mu=x.cumsum(1)/t;rad=np.sqrt(np.log(2/spend)/(2*t))
    return np.maximum(0,mu-rad),np.minimum(1,mu+rad)

def max_statistic(x):
    """Exact paired-sign maxT over all sign patterns (<=12 independent pairs).
    Complete-null joint sign symmetry; strong FWER needs subset pivotality.
    Parent gate uses max of descendant adjusted statistics.
    """
    x=np.asarray(x,float)
    if x.ndim!=2 or not 3<=len(x)<=12 or not np.isfinite(x).all():raise ValueError("paired null sign-flip design")
    n,p=x.shape
    def statistic(v):return np.abs(v.mean(0))/(v.std(0,ddof=1)/math.sqrt(n)+1e-10)
    obs=statistic(x)
    null=np.array([statistic(x*np.asarray(s)[:,None]).max() for s in product((-1,1),repeat=n)])
    pvals=(null[:,None]>=obs[None,:]-1e-12).mean(0)
    groups=[]
    for j in range(0,p,4):
        ix=list(range(j,min(j+4,p)));parent=float((null>=obs[ix].max()-1e-12).mean())
        groups.append({"stage":j//4,"parent_adjusted_p":parent,"children":[{"coordinate":k,"adjusted_p":float(pvals[k]),"localized":bool(parent<=.05 and pvals[k]<=.05)} for k in ix]})
    return {"pairs":n,"coordinates":p,"permutations":len(null),"adjusted_p":pvals.tolist(),"hierarchy":groups}

def detection_survival(hit):
    """Kaplan–Meier for independent paths within a prespecified event window.
    Discrete detection times; misses administratively censored at horizon.
    """
    h=np.asarray(hit,bool)
    if h.ndim!=2 or min(h.shape)<1:raise ValueError("empty detection panel")
    event=h.any(1);time=np.where(event,h.argmax(1)+1,h.shape[1]);s=1.;rows=[]
    for t in range(1,h.shape[1]+1):
        risk=int((time>=t).sum());det=int(((time==t)&event).sum());censor=int(((time==t)&~event).sum())
        if risk:s*=1-det/risk
        rows.append({"delay_window":t,"at_risk":risk,"detected":det,"censored":censor,"survival":s})
    return {"paths":len(h),"curve":rows,"restricted_mean_delay":float(sum([1.]+[q["survival"] for q in rows[:-1]])),"median_delay":next((q["delay_window"] for q in rows if q["survival"]<=.5),None)}

def fpca(x,components=3):
    x=np.asarray(x,float)
    if x.ndim!=2 or min(x.shape)<2 or not np.isfinite(x).all():raise ValueError("complete aligned functional trajectories required")
    mu=x.mean(0);z=x-mu;u,s,v=np.linalg.svd(z,full_matrices=False)
    k=min(components,len(s));v=v[:k].copy()
    for row in v:
        if row[np.argmax(np.abs(row))]<0:row*=-1
    e=s*s;den=e.sum()
    return {"trajectories":len(x),"grid_size":x.shape[1],"mean":mu.tolist(),"eigenfunctions":v.tolist(),"explained_fraction":(e[:k]/den).tolist() if den>0 else [0.]*k,"scores":(z@v.T).tolist()}

def errors(est,truth):
    a=np.asarray(est,float);d=a-np.asarray(truth,float)
    return {"bias":float(d.mean()),"sd":float(a.std(axis=0,ddof=1).mean()),"rmse":float(np.sqrt((d*d).mean()))}

def convergence(seed):
    from scipy.stats import norm
    from scipy.spatial.distance import cdist
    rng=np.random.default_rng(seed);q=[];rff=[];grid=np.linspace(0,1,21)[2:-2];truth=norm.ppf(grid)
    for n in (16,64,256,1024):
        exact=[];rows={16:[],32:[]};ret={16:[],32:[]}
        for i in range(64):
            x=rng.normal(size=n);exact.append(np.quantile(x,grid))
            for k in rows:
                z,m=compact_numpy(x,21,k,seed+n*100+i);rows[k].append(z[2:-2]);ret[k].append(m)
        q.append({"n":n,"exact":errors(exact,truth),"compactors":[{"capacity":k,"population":errors(rows[k],truth),"approximation":errors(rows[k],exact),"mean_retained":float(np.mean(ret[k]))} for k in rows]})
    # RBF MMD^2 population value under N(0,I) vs N(delta,I).
    d=4;delta=np.array([.7,0,0,0]);target=2*3**(-d/2)*(1-np.exp(-delta@delta/6))
    for n in (32,128):
        estimates={8:[],32:[],128:[]};exact=[]
        for i in range(32):
            x=rng.normal(size=(n,d));y=rng.normal(size=(n,d))+delta
            k=lambda a,b:np.exp(-cdist(a,b,"sqeuclidean")/2).mean()
            exact.append(k(x,x)+k(y,y)-2*k(x,y))
            for m in estimates:
                W=rng.normal(size=(d,m));b=rng.uniform(0,2*np.pi,size=m)
                z=lambda a:np.sqrt(2/m)*np.cos(a@W+b).mean(0)
                estimates[m].append(float(np.sum((z(x)-z(y))**2)))
        rff.append({"n":n,"population_mmd2":float(target),"exact_biased":errors(exact,target),"sketches":[{"dim":m,"population":errors(v,target),"approximation":errors(v,exact)} for m,v in estimates.items()]})
    return {"quantile":q,"rff_mmd2":rff}

FAMILIES={"location_scale":("location","scale","variance","tail","mixture","sparse","dense"),
          "dependence":("covariance","nonlinear_dependence","parity"),
          "support":("support_novelty","support_disappearance"),
          "label_concept":("label_prior","conditional_feature","concept"),
          "temporal":("temporal_dependence","transient","periodic","gradual","recurring"),
          "mixed":("mixed",)}
def fusion(seed):
    from shift_benchmark import get_paths,alarm_threshold,evaluate
    from scipy.optimize import minimize
    from scipy.special import expit
    # Training paths, calibration null paths and evaluation paths disjoint
    # by seed. Entire shift family absent from learned score fitting.
    fitnull=get_paths("iid",16,seed);cal=get_paths("iid",64,seed+1);testnull=get_paths("iid",32,seed+2)
    scenarios=[s for names in FAMILIES.values() for s in names]
    fit={s:get_paths(s,12,seed+10+i) for i,s in enumerate(scenarios)}
    test={s:get_paths(s,24,seed+100+i) for i,s in enumerate(scenarios)}
    mu=fitnull.reshape(-1,fitnull.shape[-1]).mean(0);sd=fitnull.reshape(-1,fitnull.shape[-1]).std(0).clip(1e-5,None)
    def design(x):
        z=np.clip((x-mu)/sd,-8,8)
        return np.concatenate((np.ones((*z.shape[:-1],1)),z),axis=-1)
    out=[]
    for name,hold in FAMILIES.items():
        included=[s for s in scenarios if s not in hold]
        neg=design(fitnull).reshape(-1,len(mu)+1);pos=np.concatenate([design(fit[s][:,10:]).reshape(-1,len(mu)+1) for s in included])
        X=np.concatenate((neg,pos));y=np.r_[np.zeros(len(neg)),np.ones(len(pos))]
        weight=np.r_[np.full(len(neg),.5/len(neg)),np.full(len(pos),.5/len(pos))]
        def fun(w):
            z=X@w;return float(np.dot(weight,np.logaddexp(0,z)-y*z)+.05*np.dot(w[1:],w[1:]))
        def grad(w):
            z=X@w;return X.T@(weight*(expit(z)-y))+.1*np.r_[0,w[1:]]
        model=minimize(fun,np.zeros(X.shape[1]),jac=grad,method="L-BFGS-B")
        if not model.success:raise ArithmeticError("fusion fit failed")
        score=lambda x:expit(design(x)@model.x)
        tau=alarm_threshold(score(cal));null=evaluate(score(testnull),tau)
        out.append({"heldout_family":name,"fit_families":[k for k in FAMILIES if k!=name],"weights":model.x.tolist(),"threshold":tau,"null":null,
                    "heldout":{s:evaluate(score(test[s]),tau,10) for s in hold}})
    return out

def synthetic(seed=71423):
    rng=np.random.default_rng(seed)
    x=rng.binomial(1,.3,size=(1024,100));lo,hi=confidence_sequence(x)
    cov=float(((lo<=.3)&(hi>=.3)).all(1).mean())
    z=rng.normal(size=(8,12));alt=z.copy();alt[:,4:6]+=3
    return {"schema":1,"seed":seed,"confidence_sequence":{"paths":len(x),"horizon":x.shape[1],"all_time_coverage":cov,"final_width":float((hi[:,-1]-lo[:,-1]).mean()),"conditional_mean_assumption":.3},
            "paired_maxT":{"null":max_statistic(z),"localized_alternative":max_statistic(alt)},
            "leave_shift_family_out":fusion(seed+1000),"estimator_convergence":convergence(seed+2000),
            "semantics":"Synthetic qualification only. Hoeffding spending assumes bounded observations with constant conditional mean; sign-flip maxT requires joint sign symmetry. Learned fusion calibrated on independent whole null paths, not live FedCL evidence."}

def read(path):return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
def grouped_regression(rows):
    # Leave one entire shift setting out. Fit on all other settings; each
    # trajectory has equal total weight. Report per-trajectory held-out error.
    if not rows:return []
    names=rows[0]["feature_order"];settings=sorted({v["setting"] for v in rows});out=[]
    for setting in settings:
        tr=[v for v in rows if v["setting"]!=setting];te=[v for v in rows if v["setting"]==setting]
        if not tr or not te:continue
        X=np.array([v["features"] for v in tr]);y=np.array([v["utility"] for v in tr]);groups=[v["experiment"] for v in tr]
        w=np.array([1/groups.count(g) for g in groups]);w=w/w.sum()
        mu=w@X;sd=np.sqrt(w@((X-mu)**2)).clip(1e-8,None);ym=w@y
        A=(X-mu)/sd
        def fit(cols):
            a=A[:,cols]
            coef=np.linalg.solve((a.T*w)@a+.1*np.eye(len(cols)),a.T@(w*(y-ym)))
            B=(np.array([v["features"] for v in te])-mu)/sd
            return ym+B[:,cols]@coef
        target=np.array([v["utility"] for v in te]);all_cols=list(range(len(names)));pred=fit(all_cols)
        def mse(p):
            return float(np.mean([np.mean((p[ix]-target[ix])**2) for g in sorted({v["experiment"] for v in te}) for ix in [np.array([v["experiment"]==g for v in te])]]))
        base=mse(np.full(len(te),ym));full=mse(pred)
        out.append({"heldout_setting":setting,"train_trajectories":len(set(groups)),"test_trajectories":len({v["experiment"] for v in te}),"baseline_mse":base,"full_mse":full,
                    "conditional_ablation_mse_delta":{name:mse(fit([j for j in all_cols if j!=i]))-full for i,name in enumerate(names)}})
    return out

def analyze_interventions(ledger):
    from intervention_campaign import SETTINGS,SELECTORS,SEEDS,ids
    from research_panel import balanced_variance
    from research_outcome_analysis import attribution
    from run_campaign import valid
    jobs=[j for j in read(ledger) if j["kind"]=="train"]
    if len(jobs)!=len(ids()) or {j["semantic_id"] for j in jobs}!=ids():raise ValueError("incomplete intervention analysis inventory")
    common=(*SELECTORS,"B-RANDOM","B-FULL");tab={};curves=defaultdict(list);retention=defaultdict(list);forward=[];loc=[];co=[];off=[]
    for job in jobs:
        if not valid(job):raise ValueError("unverified source "+job["semantic_id"])
        c=job["config"];sid=c["setting_id"];selector=c["selector_id"];seed=c["partition_seed"];root=Path(job["artifacts"][0]).parent
        metrics=read(root/"server_metrics.jsonl");rounds=read(root/"rounds.jsonl");decisions=read(root/"decisions.jsonl")
        p={(v["round"],v["task"]):v["accuracy"] for v in metrics};H=c["rounds"];T=c["tasks"];W=H//T
        x=[p[r,r//W] for r in range(H)];z=[float(np.mean([p[r,k] for k in range(r//W)])) for r in range(W,H)]
        curves[selector].append(x);retention[selector].append(z)
        if selector in common:tab[sid,seed,selector]=([p[H-1,k] for k in range(T)],[sum(i in row["selected"] for row in rounds)/H for i in range(c["clients"])])
        cf=defaultdict(dict)
        if c.get("complementarity_audit"):
            for v in read(root/"counterfactuals.jsonl"):cf[v["round"]][frozenset(v["subset"])]=-v["current_loss"]
        for row,decision in zip(rounds,decisions):
            r=row["round"]
            if "forward_transfer_audit" in row:
                v=row["forward_transfer_audit"];forward.append({"experiment":job["semantic_id"],"setting":sid,"seed":seed,"task":v["task"],"loss_advantage":[b["loss"]-a["loss"] for a,b in zip(v["trained"],v["scratch"])],"accuracy_advantage":[a["accuracy"]-b["accuracy"] for a,b in zip(v["trained"],v["scratch"])]})
            if "complementarity_audit" in row:
                q=row["complementarity_audit"];phi=attribution(cf[r],range(c["clients"]))["shapley"]
                for i,v in q["clients"].items():
                    co.append({"setting":sid,"experiment":job["semantic_id"],"feature_order":q["feature_order"],"features":[v["features"][k] for k in q["feature_order"]],"utility":phi[int(i)]})
                    off.append({"experiment":job["semantic_id"],"round":r,"client":int(i),**v["intervention_audit"]})
            if sid=="IS18" and r%W>=5:
                scores=decision["scores"];a=scores.get("0");others=[scores.get(str(i)) for i in range(1,c["clients"])]
                b=[v for v in others if v is not None]
                loc.append({"experiment":job["semantic_id"],"round":r,"affected_selected":0 in row["selected"],"rank_auc":float(np.mean([float(a>v)+.5*float(a==v) for v in b])) if a is not None and b else None,"supported_negative_clients":len(b)})
    # Balanced crossed finite decomposition (highest interaction includes
    # residual); no client/round pseudoreplication as independent seeds.
    task=np.array([[[tab[s,e,k][0] for k in common] for e in SEEDS] for s in SETTINGS])
    client=np.array([[[tab[s,e,k][1] for k in common] for e in SEEDS] for s in SETTINGS])
    return {"schema":1,"training_runs":len(jobs),"ids":sorted(ids()),
            "functional_pca":{"acquisition":{k:fpca(v) for k,v in curves.items() if len(v)>=2},"retention":{k:fpca(v) for k,v in retention.items() if len(v)>=2}},
            "variance":{"final_task_accuracy":balanced_variance(task,["setting","seed","selector","task"]),
                        "selection_frequency":balanced_variance(client,["setting","seed","selector","client"])},
            "forward_transfer":forward,"localization":loc,"complementarity":grouped_regression(co),"intervention_support_audit":off,
            "semantics":"Offline verified actual trajectories only. FPCA and finite crossed effects descriptive; no test-set selection. Utility target is exact same-state negative validation-loss Shapley, not future test performance. Co-measurements and fits never feed admission."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seed",type=int,default=71423);p.add_argument("--ledger");p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    result=analyze_interventions(a.ledger) if a.ledger else synthetic(a.seed)
    a.output.parent.mkdir(parents=True,exist_ok=True);tmp=a.output.with_suffix(".tmp");tmp.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n");tmp.replace(a.output)
