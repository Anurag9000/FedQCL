"""Fixed-reference multivariate sequential ranking. Descriptive, not p-values."""
import numpy as np
from .tier_a_reports import blocks
SUPPORTED_KINDS=("tier_a_distributions","tier_a_ext_true_class_margin","tier_a_ext_composition_conditional_loss","tier_a_ext_gradient_drift_factorization",*("tier_a_ext_reference_conditioned_residual","tier_a_ext_standardized_predictive_residual","tier_a_ext_class_prior_adjusted_prediction","tier_a_ext_uniform_target_gradient","tier_a_ext_entropy_gradient","tier_a_ext_teacher_disagreement_gradient","tier_a_ext_augmentation_consistency_gradient","tier_a_ext_reference_channel_exceedance","tier_a_ext_sparse_neuron_drift","tier_a_ext_cross_layer_drift_amplification","tier_a_ext_neighborhood_hubness","tier_a_ext_reference_surprisal","tier_a_ext_density_ratio_ess","tier_a_ext_reference_stein_features","tier_a_ext_conditional_quantile_residual","tier_a_ext_directional_reference_coverage","tier_a_ext_median_of_means_location","tier_a_ext_huber_reference_location","tier_a_ext_multiscale_observation_monitor",))
from .comparison_registry import ORIGINAL_KINDS
from .expanded_registry import ALL_KINDS
EXTRA_IDS=(2,8,10,12,15,17,18,21,22,29,50,57,59,60,69,79,100,108,109,115,116,117,181,192,220,232,251,)
SUPPORTED_KINDS=tuple(dict.fromkeys((*SUPPORTED_KINDS,*((*ORIGINAL_KINDS,*ALL_KINDS)[i-1] for i in EXTRA_IDS))))
MODES=("off","mewma","mcusum","kernel_scan","hotelling","covariance_scan","multiscale_kernel_scan","innovation","graph_scan")

# One canonical scalar selector per native object; vector detectors do not
# consume that scalar and must not be multiplied across equivalent operators.
TYPED_VIEWS={74:("copula_mmd",),102:("hellinger_kantorovich","hurdle_quantile_w1",),128:("profile_l1",),150:("quantile_w1",),153:("js",),154:("profile_l1",),155:("profile_l1",),156:("profile_l1",),159:("bures",),163:("profile_l1",),164:("profile_l1","robust_standardized_rms",),165:("profile_l1",),169:("standardized_rms","angular",),170:("standardized_rms","angular",),171:("standardized_rms","angular",),172:("standardized_rms","angular",),176:("js",),192:("quantile_w1","js",),193:("js",),195:("quantile_w1",),198:("profile_l1",),200:("bures",),204:("profile_l1",),212:("quantile_w1",),214:("profile_l1",),217:("profile_l1","js",),220:("bures",),228:("profile_l1",),232:("bures",),234:("robust_standardized_rms",),242:("profile_l1",),252:("profile_l1",),253:("profile_l1",)}
TYPED_VIEWS.update({1:("kl","gaussian_ot",),14:("kl","quantile_w1",),26:("kl",),29:("kl","quantile_w1",),34:("kl",),36:("kl",),39:("kl",),40:("kl",),42:("kl",),45:("kl",),47:("kl",),49:("js","quantile_w1",),51:("kl",),58:("kl",),62:("gaussian_kl",),65:("js","profile_l1",),77:("kl",),80:("kl","gaussian_kl","quantile_w1",),140:("js","standardized_rms","quantile_w1",),226:("js","quantile_w1",)})
for _i,_ops in {164:("js","standardized_rms",),166:("js","quantile_w1",),167:("js","quantile_w1",),168:("js","profile_l1",),179:("profile_l1",),182:("js","quantile_w1",),183:("js","quantile_w1","profile_l1",),185:("js","quantile_w1",),186:("profile_l1",),189:("profile_l1",),196:("profile_l1",),215:("profile_l1",),221:("js",),222:("js","quantile_w1",),227:("profile_l1",),240:("js","quantile_w1",),241:("js","quantile_w1",)}.items():
    TYPED_VIEWS[_i]=tuple(dict.fromkeys((*TYPED_VIEWS.get(_i,()),*_ops)))
def supports_multivariate(kind,op):
    from .comparison_registry import signal_index
    if op=="default":return kind in SUPPORTED_KINDS
    try:return op in TYPED_VIEWS.get(signal_index(kind),())
    except ValueError:return False

# Support-aware projections preserve explicit presence changes while
# retaining a fixed-dimensional geometry on reference-supported blocks.
SUPPORT_AWARE_VIEWS={1:("kl","gaussian_ot",),14:("kl","quantile_w1",),42:("kl",),58:("kl",),62:("gaussian_kl",),65:("js","profile_l1",),80:("kl","gaussian_kl","quantile_w1",),102:("hurdle_quantile_w1",),159:("bures",),164:("robust_standardized_rms","standardized_rms",),167:("js","quantile_w1",),168:("js","profile_l1",),185:("js","quantile_w1",),189:("profile_l1",),226:("quantile_w1",),253:("profile_l1",)}
def supports_support_aware(kind,op):
    from .comparison_registry import signal_index
    try:return op in SUPPORT_AWARE_VIEWS.get(signal_index(kind),()) and supports_multivariate(kind,op)
    except ValueError:return False

def vector(cur,ref,form="magnitude",projection="full"):
    if form not in ("magnitude","signed") or projection not in ("full","legacy8","support_aware"):raise ValueError("invalid vector form/projection")
    if cur is None or ref is None or not cur.valid() or not ref.valid() or (cur.kind,cur.space,cur.task,cur.labels,cur.schema,cur.metric,cur.histogram_distance)!=(ref.kind,ref.space,ref.task,ref.labels,ref.schema,ref.metric,ref.histogram_distance):return None
    out=[]
    for a,b in zip(blocks(cur),blocks(ref)):
        name,group,n,metric,sa,x=a;sb,y=b[-2:]
        if group!="current":continue
        if projection=="support_aware":
            change=float(bool(sa))-float(bool(sb))
            out.append(abs(change) if form=="magnitude" else change)
        if not sb:continue # fixed reference defines the geometry mask
        if not sa:
            if projection!="support_aware":return None
            # No geometry estimate is available. A zero placeholder is
            # distinguished by the explicit negative presence indicator.
            x=y
        x=np.asarray(x,float);y=np.asarray(y,float)
        if metric=="comparison_submass" and projection!="legacy8":
            # Explicitly retain zero activation mass, including all-zero windows.
            v=np.r_[max(0.,1-x.sum()),x]-np.r_[max(0.,1-y.sum()),y]
        elif metric in ("js","tv","comparison_hist","comparison_probability_rows"):
            from .tier_a_reports import probability_row_width
            width=(8 if metric=="comparison_hist" else 4 if metric=="comparison_probability_rows" else probability_row_width(cur.kind,n,x))
            if not width or n%width:return None
            if metric in ("js","tv") and width!=probability_row_width(ref.kind,n,y):return None
            if projection=="legacy8":width=n
            x=x.reshape(-1,width);y=y.reshape(-1,width)
            if np.any(x.sum(1)<=0) or np.any(y.sum(1)<=0):return None
            v=(x/x.sum(1,keepdims=True)-y/y.sum(1,keepdims=True)).ravel()
        elif metric=="unit_l1":v=x-y
        else:
            if projection!="legacy8" and metric=="covmom":
                d=(int(np.sqrt(1+4*n))-1)//2
                def native(z):
                    mu=z[:d];C=z[d:].reshape(d,d)-np.outer(mu,mu)
                    return np.r_[mu,C[np.triu_indices(d)]]
                x,y=native(x),native(y)
            elif projection!="legacy8" and metric=="moments":
                d=n//2
                x=np.r_[x[:d],np.maximum(0.,x[d:]-x[:d]**2)]
                y=np.r_[y[:d],np.maximum(0.,y[d:]-y[:d]**2)]
            elif projection!="legacy8" and metric=="comparison_psd":
                d=int(np.sqrt(n));ix=np.triu_indices(d)
                x,y=x.reshape(d,d)[ix],y.reshape(d,d)[ix]
            v=(x-y)/(np.abs(x)+np.abs(y)+.05)
        if form=="magnitude":v=np.abs(v)
        if projection=="legacy8":
            ix=np.linspace(0,len(v)-1,min(8,len(v))).round().astype(int);v=v[ix]
        out.extend(v.tolist())
    return np.asarray(out,float) if out else None

def step(state,x,r,task,mode,form="magnitude",fit_rounds=3,random_seed=2027):
    if fit_rounds not in (3,5):raise ValueError("unsupported fit horizon")
    if mode not in MODES[1:]:raise ValueError(mode)
    if x is None:
        state.clear();return None
    x=np.asarray(x,float)
    if form not in ("magnitude","signed") or not np.isfinite(x).all() or np.any((x<(-1 if form=="signed" else 0))|(x>1)):raise ValueError("invalid vector novelty")
    if state.get("task")!=task or state.get("round")!=r-1 or state.get("dim")!=len(x) or state.get("form","magnitude")!=form or state.get("fit_rounds",3)!=fit_rounds:
        state.clear();state.update(task=task,dim=len(x),form=form,fit_rounds=fit_rounds,fit=[],history=[],streak=0)
    state["round"]=r
    state["streak"]=state.get("streak",0)+1
    state["history"]=[*state["history"],x.tolist()][-8:]
    if len(state["fit"])<fit_rounds:
        state["fit"].append(x.tolist());return None
    if mode=="graph_scan":
        from .graph_statistics import pairwise,mst_edges,mixing
        h=np.asarray(state["history"]);m=min(3,len(h)//2)
        if m<2:return None
        h=h[-2*m:];d=pairwise(h)
        if np.max(d)==0:return 0.
        ix=np.random.default_rng(random_seed+r).permutation(2*m)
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
                # Exact Frobenius norm via small sample Gram matrices.
                sq=np.sum((a@a.T)**2)+np.sum((b@b.T)**2)-2*np.sum((a@b.T)**2)
                return float(np.sqrt(max(0.,sq))/((m-1)*len(x)))
            return max(0.,float(kernel(a,a).mean()+kernel(b,b).mean()-2*kernel(a,b).mean()))
        z=max(discrepancy(j) for j in range(2,min(4,len(h)//2)+1)) if mode=="multiscale_kernel_scan" else discrepancy(m)
        return z/(1+z)
    if "whiten_diagonal" not in state:
        a=np.asarray(state["fit"]);mu=a.mean(0);z=a-mu
        # C=D+B.T B exactly equals the former ridge/shrinkage covariance.
        # A thin SVD whitens in O(n_fit*d) storage, never a dense d*d matrix.
        D=.5*np.mean(z*z,axis=0)+.01
        scale=1/np.sqrt(D);B=z*scale/np.sqrt(2*len(a))
        _,s,V=np.linalg.svd(B,full_matrices=False)
        state["mu"]=mu.tolist();state["whiten_diagonal"]=scale.tolist()
        state["whiten_basis"]=V.tolist()
        state["whiten_correction"]=(1/np.sqrt(1+s*s)-1).tolist()
        state["empirical_rank"]=int(np.linalg.matrix_rank(z))
    def whiten(x):
        v=x*np.asarray(state["whiten_diagonal"]);V=np.asarray(state["whiten_basis"])
        return v+V.T@(np.asarray(state["whiten_correction"])*(V@v))
    v=whiten(x-np.asarray(state["mu"]))
    if mode=="hotelling":
        q=float(np.dot(v,v)/len(v));return q/(1+q)
    if mode=="innovation":
        # Fixed diagonal ridge AR(1) fitted only on warm-up vectors, then
        # whiten one-step residuals. Short-history descriptive pilot.
        fit=np.asarray(state["fit"]);center=np.asarray(state["mu"])
        a=fit[:-1]-center;b=fit[1:]-center
        phi=np.clip((a*b).sum(0)/((a*a).sum(0)+.05),-.95,.95)
        prev=np.asarray(state["history"][-2]);res=x-center-phi*(prev-center)
        q=float(np.linalg.norm(whiten(res))/np.sqrt(len(x)))
        return q/(1+q)
    old=np.asarray(state.get("accumulator",np.zeros(len(x))))
    if mode=="mewma":z=.35*v+.65*old
    else:
        u=old+v;norm=np.linalg.norm(u);z=u*max(0.,1-.5*np.sqrt(len(x))/max(norm,1e-12))
    state["accumulator"]=z.tolist()
    q=float(np.linalg.norm(z)/np.sqrt(len(z)))
    return q/(1+q)

def observe(state,cur,r,threshold,mode,form="magnitude",projection="full",fit_rounds=3):
    from .shift_references import update
    ref=state.get("fixed")
    if cur is None or ref is None or ref.task!=cur.task:ref=None
    # Native vector detectors do not consume the scalar comparator.
    _,identity=update(state,cur,r,"fixed",threshold,compare_fixed=False)
    v=vector(cur,ref,form,projection) if cur is not None and ref is not None else None
    task=cur.task if cur is not None else state.get("task")
    multi=state.setdefault("multivariate",{})
    if v is None:reset="missing" if cur is None or not cur.valid() else "reference_initialization" if ref is None else "incomparable"
    elif not multi:reset="initial"
    elif multi.get("task")!=task:reset="task"
    elif multi.get("round")!=r-1:reset="gap"
    elif multi.get("dim")!=len(v):reset="dimension"
    elif multi.get("form")!=form or multi.get("fit_rounds")!=fit_rounds:reset="configuration"
    else:reset=None
    score=step(multi,v,r,task,mode,form,fit_rounds)
    fit_count=len(multi.get("fit",[]));streak=multi.get("streak",0)
    state["multivariate_diagnostic"]={"projection":projection,"observed":v is not None,"informative":score is not None,
        "dimension":len(v) if v is not None else None,"fit_count":fit_count,
        "fit_required":fit_rounds,"effective_history":max(0,streak-fit_count),
        "observed_streak":streak,"reset":reset,"empirical_rank":multi.get("empirical_rank")}
    return score,identity
