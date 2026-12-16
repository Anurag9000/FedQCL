"""Fixed-reference multivariate sequential ranking. Descriptive, not p-values."""
import numpy as np
from .tier_a_reports import blocks
from .policies import distance
SUPPORTED_KINDS=("tier_a_distributions","tier_a_ext_true_class_margin","tier_a_ext_composition_conditional_loss","tier_a_ext_gradient_drift_factorization",*("tier_a_ext_reference_conditioned_residual","tier_a_ext_standardized_predictive_residual","tier_a_ext_class_prior_adjusted_prediction","tier_a_ext_uniform_target_gradient","tier_a_ext_entropy_gradient","tier_a_ext_teacher_disagreement_gradient","tier_a_ext_augmentation_consistency_gradient","tier_a_ext_reference_channel_exceedance","tier_a_ext_sparse_neuron_drift","tier_a_ext_cross_layer_drift_amplification","tier_a_ext_neighborhood_hubness","tier_a_ext_reference_surprisal","tier_a_ext_density_ratio_ess","tier_a_ext_reference_stein_features","tier_a_ext_conditional_quantile_residual","tier_a_ext_directional_reference_coverage","tier_a_ext_median_of_means_location","tier_a_ext_huber_reference_location","tier_a_ext_multiscale_observation_monitor",))
from .comparison_registry import ORIGINAL_KINDS
from .expanded_registry import ALL_KINDS
EXTRA_IDS=(2,8,10,12,15,17,18,21,22,29,50,57,59,60,69,74,79,100,108,109,115,116,117,159,181,192,200,220,232,251,)
SUPPORTED_KINDS=tuple(dict.fromkeys((*SUPPORTED_KINDS,*((*ORIGINAL_KINDS,*ALL_KINDS)[i-1] for i in EXTRA_IDS))))
MODES=("off","mewma","mcusum","kernel_scan","hotelling","covariance_scan","multiscale_kernel_scan","innovation","graph_scan")

def vector(cur,ref,form="magnitude"):
    if form not in ("magnitude","signed"):raise ValueError(form)
    if cur is None or ref is None or not cur.valid() or not ref.valid() or (cur.kind,cur.space,cur.task,cur.labels)!=(ref.kind,ref.space,ref.task,ref.labels):return None
    out=[]
    for a,b in zip(blocks(cur),blocks(ref)):
        name,group,n,metric,sa,x=a;sb,y=b[-2:]
        if group!="current":continue
        if not sb:continue # fixed reference defines the coordinate mask
        if not sa:return None
        x=np.asarray(x,float);y=np.asarray(y,float)
        if metric in ("js","tv"):
            x=x/x.sum();y=y/y.sum();v=x-y
        elif metric=="unit_l1":v=x-y
        else:v=(x-y)/(np.abs(x)+np.abs(y)+.05)
        if form=="magnitude":v=np.abs(v)
        ix=np.linspace(0,n-1,min(8,n)).round().astype(int)
        out.extend(v[ix].tolist())
    return np.asarray(out,float) if out else None

def step(state,x,r,task,mode,form="magnitude"):
    if mode not in MODES[1:]:raise ValueError(mode)
    if x is None:
        state.clear();return None
    x=np.asarray(x,float)
    if form not in ("magnitude","signed") or not np.isfinite(x).all() or np.any((x<(-1 if form=="signed" else 0))|(x>1)):raise ValueError("invalid vector novelty")
    if state.get("task")!=task or state.get("round")!=r-1 or state.get("dim")!=len(x) or state.get("form","magnitude")!=form:
        state.clear();state.update(task=task,dim=len(x),form=form,fit=[],history=[])
    state["round"]=r
    state["history"]=[*state["history"],x.tolist()][-8:]
    if len(state["fit"])<3:
        state["fit"].append(x.tolist());return None
    if mode=="graph_scan":
        from .graph_statistics import pairwise,mst_edges,mixing
        h=np.asarray(state["history"]);m=min(3,len(h)//2)
        if m<2:return None
        h=h[-2*m:];d=pairwise(h)
        if np.max(d)==0:return 0.
        ix=np.random.default_rng(2027+r).permutation(2*m)
        y=np.repeat([False,True],m)[ix]
        effect=mixing(mst_edges(d[np.ix_(ix,ix)]),y)
        z=max(0.,-float(effect[1])) if effect is not None else 0.
        return z/(1+z)
    if mode in ("kernel_scan","multiscale_kernel_scan","covariance_scan"):
        h=np.asarray(state["history"]);m=min(3,len(h)//2)
        if m<2:return None
        kernel=lambda u,v:np.exp(-np.mean((u[:,None,:]-v[None,:,:])**2,axis=-1)/.08)
        def discrepancy(m):
            a,b=h[-2*m:-m],h[-m:]
            if mode=="covariance_scan":
                a=a-a.mean(0);b=b-b.mean(0)
                return float(np.linalg.norm((a.T@a-b.T@b)/(m-1))/len(x))
            return max(0.,float(kernel(a,a).mean()+kernel(b,b).mean()-2*kernel(a,b).mean()))
        z=max(discrepancy(j) for j in range(2,min(4,len(h)//2)+1)) if mode=="multiscale_kernel_scan" else discrepancy(m)
        return z/(1+z)
    if "whitener" not in state:
        a=np.asarray(state["fit"]);mu=a.mean(0);C=(a-mu).T@(a-mu)/len(a)
        C=.5*C+.5*np.diag(np.diag(C))+.01*np.eye(len(x))
        vals,U=np.linalg.eigh(C)
        state["mu"]=mu.tolist();state["whitener"]=((U/np.sqrt(vals))@U.T).tolist()
    v=np.asarray(state["whitener"])@(x-np.asarray(state["mu"]))
    if mode=="hotelling":
        q=float(np.dot(v,v)/len(v));return q/(1+q)
    if mode=="innovation":
        # Fixed diagonal ridge AR(1) fitted only on warm-up vectors, then
        # whiten one-step residuals. Short-history descriptive pilot.
        fit=np.asarray(state["fit"]);center=np.asarray(state["mu"])
        a=fit[:-1]-center;b=fit[1:]-center
        phi=np.clip((a*b).sum(0)/((a*a).sum(0)+.05),-.95,.95)
        prev=np.asarray(state["history"][-2]);res=x-center-phi*(prev-center)
        q=float(np.linalg.norm(np.asarray(state["whitener"])@res)/np.sqrt(len(x)))
        return q/(1+q)
    old=np.asarray(state.get("accumulator",np.zeros(len(x))))
    if mode=="mewma":z=.35*v+.65*old
    else:
        u=old+v;norm=np.linalg.norm(u);z=u*max(0.,1-.5*np.sqrt(len(x))/max(norm,1e-12))
    state["accumulator"]=z.tolist()
    q=float(np.linalg.norm(z)/np.sqrt(len(z)))
    return q/(1+q)

def observe(state,cur,r,threshold,mode,form="magnitude"):
    from .shift_references import update
    ref=state.get("fixed")
    if cur is None or ref is None or ref.task!=cur.task:ref=None
    _,identity=update(state,cur,r,"fixed",threshold)
    v=vector(cur,ref,form) if cur is not None and ref is not None else None
    task=cur.task if cur is not None else state.get("task")
    score=step(state.setdefault("multivariate",{}),v,r,task,mode,form)
    return score,identity
