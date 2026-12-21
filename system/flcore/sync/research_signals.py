"""Pre-admission research reports; bounded, deterministic, no raw samples on wire.

All nonlinear M2 reports are support-weighted descriptor centroids, not exact
pooled estimators. Fixed public anchors are reserved training-domain probes, not
validation/test samples. No mutation of the live training model or optimizer.
"""
import copy, math, time
from dataclasses import replace
import torch
import torch.nn.functional as F
from .research_registry import RESEARCH_NAMES
from .comparators import histogram_rows
from .tier_a_signals import replay_groups, replay_diagnostic, public_inputs
from .tier_a_reports import make_layout
from .expanded_signals import native_head
from .signals import seed

def fixed_indices(n, cap, device):
    return torch.linspace(0,n-1,min(n,cap),device=device).round().long()

def unit_rows(x):
    return F.normalize(x,dim=1,eps=1e-12)

def directional_concentration(g):
    g=g[g.norm(dim=1)>1e-12]
    return None if len(g)<2 else unit_rows(g).mean(0).norm()

def noise_components(g):
    if len(g)<2:return None
    mean=g.mean(0).square().sum()
    noise=(g-g.mean(0)).square().sum(1).mean()
    return torch.stack((noise,mean,torch.log1p(noise/(mean+1e-12))))

def target_alignment(h,y):
    if len(h)<3 or y.unique().numel()<2:return None
    a=h-h.mean(0)
    b=F.one_hot(y).float();b=b-b.mean(0)
    k=a@a.T;l=b@b.T
    den=k.norm()*l.norm()
    return (k*l).sum()/den if den>1e-12 else None

def neighbor_purity(h,y):
    if len(h)<3:return None
    d=torch.cdist(h,h);d.fill_diagonal_(float("inf"))
    idx=d.topk(min(3,len(h)-1),largest=False).indices
    return (y[idx]==y[:,None]).float().mean(1)

def twonn_logratio(h):
    if len(h)<4:return None
    d=torch.cdist(h,h);d.fill_diagonal_(float("inf"))
    v=d.topk(2,largest=False).values
    # Duplicate points cannot support the continuous TwoNN estimate.
    keep=(v[:,0]>1e-8)&(v[:,1]>v[:,0]+1e-8)
    return (v[keep,1]/v[keep,0]).log() if keep.sum()>=3 else None

def moran(z):
    # Image-level I, averaged over nonconstant channel maps.
    if min(z.shape[-2:])<2:return None
    z=z-z.mean((-2,-1),keepdim=True)
    h,w=z.shape[-2:]
    denom=z.square().sum((-2,-1))
    numer=2*((z[...,1:,:]*z[...,:-1,:]).sum((-2,-1))+
             (z[...,:,1:]*z[...,:,:-1]).sum((-2,-1)))
    val=(h*w)/(2*((h-1)*w+h*(w-1)))*numer/denom.clamp_min(1e-12)
    valid=denom>1e-12
    counts=valid.sum(1)
    keep=counts>0
    return ((val*valid).sum(1)/counts.clamp_min(1))[keep] if keep.any() else None

def observed_history(c,key,r,correct):
    old=c.signal_history.get(key)
    # Duplicate observation of a round is idempotent; a gap is not a known transition.
    v=correct.detach().cpu().bool()
    if old is None:
        old={"round":r,"correct":v,"counts":torch.zeros_like(v,dtype=torch.long),
             "observed_pairs":0,"best":float(v.float().mean())}
    elif r>old["round"]:
        if r==old["round"]+1:
            old["counts"]=old["counts"]+(old["correct"]&~v).long()
            old["observed_pairs"]+=1
        old.update(round=r,correct=v,best=max(old["best"],float(v.float().mean())))
    c.signal_history[key]=old
    return old

def extract(ex,c,data,t,r,version,kind):
    name=kind.removeprefix("tier_a_ext_")
    if name not in RESEARCH_NAMES:raise ValueError(name)
    start=time.monotonic()
    cost={"observation_round":r,"forward_examples":0,"backward_examples":0,"seconds":0.,
          "replay_loss_by_task":{},"replay_loss_change_by_task":{}}
    model=copy.deepcopy(c.model).eval()
    replay_diagnostic(ex,c,model,{k:None for k in c.task_memories if k<t and c.task_memories[k]},cost,t)
    groups=replay_groups(ex,c,t,r)
    current=ex._probe(c,data,t,r)
    if current is not None:groups[t]=current
    layout=[]; values=[]; total=0
    op=getattr(ex.args,"sync_comparison","default")
    from .comparison_registry import PERSISTENCE_IMAGE_OPS, PSD_DISTANCE_OPS
    margin_moment_ops=("standardized_rms",*PSD_DISTANCE_OPS)
    def put(key,group,size,metric,value=None,n=0):
        nonlocal total
        layout.append((key,group,size,metric))
        if value is not None and n>0:
            v=torch.as_tensor(value).detach().cpu().double().flatten()
            if len(v)!=size or not torch.isfinite(v).all():raise ValueError("invalid research report "+key)
            values.extend([float(n),*v.tolist()]);total+=int(n)
        else:values.extend([0.]*(size+1))
    def hist(key,group,v):
        if v is not None:v=v.flatten()
        if op in ("quantile_w1","quantile_w2","lower_tail_quantile","upper_tail_quantile","hurdle_quantile_w1","hurdle_quantile_w2"):
            resolution=getattr(ex.args,"sync_research_quantiles",21)
            mode=getattr(ex.args,"sync_research_quantile_estimator","exact")
            if v is not None and len(v) and mode!="exact":
                from .research_monitoring import compact_quantiles
                q,retained=compact_quantiles(v,resolution,int(mode.removeprefix("compact")),seed(ex.args.seed,key,"quantile_compactor"))
                cost.setdefault("quantile_compactor",{})[key]={"input":len(v),"retained":retained,"capacity_per_level":int(mode.removeprefix("compact"))}
            else:q=torch.quantile(v,torch.linspace(0,1,resolution,device=v.device)) if v is not None and len(v) else None
            put(key,group,resolution,"comparison_quantile_grid",q,len(v) if v is not None else 0)
        else:
            # Fixed monotone scale transforms improve occupancy of the shared
            # signed-log grid. They are part of the versioned representation.
            u=v
            if v is not None:
                if name in ("population_activity","neighborhood_purity"):u=6*(v-.5)
                elif name in ("filter_coherence","representation_anisotropy","spatial_autocorrelation","activation_correlation_profile"):u=3*v
                elif name=="weight_spectrum":u=3*(v-1)
            put(key,group,8,"tv" if op=="default" else "comparison_hist",
                histogram_rows(u[:,None]) if u is not None and len(u) else None,
                len(v) if v is not None else 0)
    def vec(key,group,size,v,n):
        put(key,group,size,"relative",v,n)
    d=max(2,min(16,ex.args.sync_sketch_dim))
    parameter_names=("weight_distribution","weight_spectrum","filter_coherence","reference_weight_displacement","weight_rank_profile")
    from .research_updates import CACHED_NAMES,usable_cache,stage_keys
    cache=None
    from . import research_functional
    from . import shift_signals
    from . import research_followup, research_joint_windows, research_remaining, research_final, research_monitoring
    if name in research_monitoring.NAMES:
        research_monitoring.extract(name,ex,c,model,groups,t,r,cost,put,d)
    elif name in research_final.NAMES:
        research_final.extract(name,ex,c,model,groups,t,r,cost,put,d)
    elif name in research_remaining.NAMES:
        research_remaining.extract(name,ex,c,model,groups,t,r,cost,put,d)
    elif name in research_joint_windows.NAMES:
        research_joint_windows.extract(name,ex,c,model,groups,t,r,cost,put,d)
    elif name in research_followup.NAMES:
        research_followup.extract(name,ex,c,model,groups,t,r,cost,put,d)
    elif name=="reference_normalized_fusion":
        from .shift_fusion import extract as fusion_extract
        fusion_extract(ex,c,groups,t,r,cost,put)
    elif name in shift_signals.NAMES:
        shift_signals.extract(name,ex,c,model,groups,t,r,cost,put,d)
    elif name in research_functional.NAMES:
        research_functional.extract(name,ex,c,model,groups,t,r,cost,put,d)
    elif name in CACHED_NAMES:
        cache=usable_cache(ex,c,t,r)
        cost["cached_update_source_round"]=cache["round"] if cache else None
        cost["cached_update_age"]=r-cache["round"] if cache else None
        b=cache["blocks"] if cache else {};n=cache["samples"] if cache else 0
        if name=="completed_update_allocation":
            stages=stage_keys(model,t)
            if op in ("angular","rank_spearman"):
                # Rank comparable stage quantities independently. The
                # scale-relative update and allocation mass have different units.
                for group in ("current","past"):
                    keys=[key for key in stages if
                          ("past" if key.startswith("heads.") and int(key.split(".")[1])<t else "current")==group]
                    if not keys:continue
                    complete=all(key in b for key in keys)
                    for idx,tag in enumerate(("relative_update","allocation_mass")):
                        put(f"{group}:{tag}",group,len(keys),"comparison_profile",
                            [b[key][idx] for key in keys] if complete else None,n if complete else 0)
            else:
                for key in stages:
                    group="past" if key.startswith("heads.") and int(key.split(".")[1])<t else "current"
                    vec(key,group,2,b.get(key),n if key in b else 0)
        elif name=="completed_update_turning":
            vec("turning","current",2,b.get("turning"),n if "turning" in b else 0)
        else:
            for k in range(t+1):
                group="current" if k==t else "past";key=str(k)
                vec("task_"+key,group,2,b.get(key),n if key in b else 0)
                # Separate efficiency block: zero parameter displacement leaves
                # this statistic undefined (BN state can still change).
                ek=key+"_efficiency"
                vec("task_"+ek,group,1,b.get(ek),n if ek in b else 0)
    elif name in parameter_names:
        reference=dict(ex.anchor.named_parameters()) if ex.anchor is not None and getattr(ex,"tier_a_anchor_ready",False) else {}
        with torch.no_grad():
            for key,p in model.named_parameters():
                if not key.endswith("weight") or p.ndim<2:continue
                if key.startswith("heads."):
                    if name=="filter_coherence":continue
                    task=int(key.split(".")[1])
                    if task>t:continue
                    group="past" if task<t else "current"
                else:group="current"
                m=p.detach().float().reshape(p.shape[0],-1)
                if name=="weight_distribution":
                    flat=m.flatten()*math.sqrt(m.shape[1]);hist(key,group,flat[fixed_indices(len(flat),4096,flat.device)])
                elif name in ("weight_spectrum","weight_rank_profile"):
                    rows=m[fixed_indices(len(m),16,m.device)]
                    sigma=torch.linalg.svdvals(rows)
                    if name=="weight_spectrum":hist(key,group,sigma)
                    else:
                        energy=sigma.square();total_energy=energy.sum()
                        prob=sigma/sigma.sum().clamp_min(1e-12)
                        q=torch.stack((total_energy/energy.max().clamp_min(1e-12),
                            torch.exp(-(prob*prob.clamp_min(1e-12).log()).sum()) if total_energy>0 else total_energy,
                            total_energy.sqrt()/math.sqrt(len(rows))))
                        vec(key,group,3,q,len(rows))
                elif name=="filter_coherence":
                    rows=m[fixed_indices(len(m),32,m.device)]
                    rows=rows[rows.norm(dim=1)>1e-12]
                    q=unit_rows(rows)@unit_rows(rows).T
                    idx=torch.triu_indices(len(rows),len(rows),1,device=q.device)
                    hist(key,group,q[idx[0],idx[1]])
                else:
                    q=None
                    if key in reference:
                        a=p.detach().float().flatten();b=reference[key].detach().to(a).flatten()
                        z=a-b
                        q=torch.stack((z.norm(),z.norm()/(b.norm()+1e-12),F.cosine_similarity(a[None],b[None])[0]))
                    vec(key,group,3,q,p.numel() if q is not None else 0)
    elif name in ("anchor_forgetting_events","anchor_retention","anchor_probabilistic_loss","anchor_margin_erosion","anchor_learning_latency"):
        for k in range(t+1):
            group="current" if k==t else "past"; key=f"task_{k}"
            # The manifest defines ordered class-balanced anchors. An unavailable
            # public-probe configuration is an explicit missing report.
            if not (getattr(ex.args,"dataset_manifest",None) or {}).get("public_probe_per_class"):
                size=c.classes_per_task*(getattr(ex.args,"dataset_manifest",None) or {}).get("public_probe_per_class",0)
                if name=="anchor_margin_erosion":hist(key,group,None)
                elif name=="anchor_learning_latency":
                    vec(key+"_acquisition",group,2,None,0)
                    vec(key+"_latency",group,1,None,0)
                    vec(key+"_stable_latency",group,1,None,0)
                else:vec(key,group,max(1,size) if name=="anchor_probabilistic_loss" else 3,None,0)
                continue
            x=public_inputs(ex,c,k)
            C=c.classes_per_task
            y=torch.arange(C,device=x.device).repeat_interleave(len(x)//C)
            if len(y)!=len(x):raise ValueError("public anchor label layout")
            with torch.no_grad():p=torch.cat([model(xx,k) for xx in x.split(c.batch_size)])
            cost["forward_examples"]+=len(x)
            if name=="anchor_probabilistic_loss":
                vec(key,group,len(x),F.cross_entropy(p,y,reduction="none"),len(x));continue
            if name=="anchor_margin_erosion":
                alt=p.clone();alt.scatter_(1,y[:,None],-torch.inf)
                m=(p.gather(1,y[:,None])[:,0]-alt.max(1).values).detach().cpu()
                tag=f"research_margin:{k}:{ex.args.dataset_manifest['manifest_id']}"
                prev=c.signal_history.get(tag)
                peak=torch.maximum(m,prev["peak"]) if prev else m
                c.signal_history[tag]={"round":r,"peak":peak}
                hist(key,group,peak-m if prev else None)
                continue
            if name=="anchor_learning_latency":
                tag=f"research_latency:{k}:{ex.args.dataset_manifest['manifest_id']}"
                correct=(p.argmax(1)==y).detach().cpu()
                prev=c.signal_history.get(tag)
                st=prev if prev else {"round":r-1,"first":torch.full((len(y),),-1,dtype=torch.long),
                                      "first_stable":torch.full((len(y),),-1,dtype=torch.long),"previous":torch.zeros(len(y),dtype=torch.bool)}
                if r>st["round"]:
                    st["first"][(st["first"]<0)&correct]=r
                    if r==st["round"]+1:
                        st["first_stable"][(st["first_stable"]<0)&st["previous"]&correct]=r
                    st.update(round=r,previous=correct)
                    c.signal_history[tag]=st
                start_round=k*((ex.args.global_rounds+1)//ex.args.tasks) if hasattr(ex.args,"global_rounds") else 0
                learned=st["first"]>=0;stable=st["first_stable"]>=0
                # Always report observed acquisition fractions, including zero.
                # Conditional latency is unavailable rather than zero for censored anchors.
                vec(key+"_acquisition",group,2,[float(learned.float().mean()),float(stable.float().mean())],len(x))
                vec(key+"_latency",group,1,[float((st["first"][learned]-start_round).float().mean())] if learned.any() else None,int(learned.sum()))
                vec(key+"_stable_latency",group,1,[float((st["first_stable"][stable]-start_round).float().mean())] if stable.any() else None,int(stable.sum()))
                continue
            st=observed_history(c,f"research_anchor:{name}:{k}:{ex.args.dataset_manifest['manifest_id']}",r,p.argmax(1)==y)
            acc=float(st["correct"].float().mean())
            if name=="anchor_forgetting_events":
                pairs=st["observed_pairs"]
                q=[float(st["counts"].float().mean()),float((st["counts"]>0).float().mean()),float(st["counts"].float().mean()/max(1,pairs))] if pairs else None
            else:q=[acc,st["best"],max(0.,st["best"]-acc)]
            vec(key,group,3,q,len(x) if q is not None else 0)
    elif name=="virtual_plasticity_retention":
        # One fixed current-data update on a disjoint half of the current probe.
        virtual=None; evals=dict(groups)
        if current is not None and len(current[0])>=4:
            x,y=current;split=len(x)//2
            virtual=copy.deepcopy(model).eval();virtual.zero_grad(set_to_none=True)
            for xx,yy in zip(x[:split].split(c.batch_size),y[:split].split(c.batch_size)):
                (F.cross_entropy(virtual(xx,t),yy,reduction="sum")/split).backward()
            with torch.no_grad():
                for p in virtual.parameters():
                    if p.grad is not None:p.add_(p.grad,alpha=-.005)
            cost["forward_examples"]+=split;cost["backward_examples"]+=split
            evals[t]=(x[split:],y[split:])
        for k in range(t+1):
            group="current" if k==t else "past";pair=evals.get(k)
            q=None;n=0
            if virtual is not None and pair is not None:
                x,y=pair;n=len(x)
                with torch.no_grad():
                    a=torch.cat([F.cross_entropy(model(xx,k),yy,reduction="none") for xx,yy in zip(x.split(c.batch_size),y.split(c.batch_size))])
                    b=torch.cat([F.cross_entropy(virtual(xx,k),yy,reduction="none") for xx,yy in zip(x.split(c.batch_size),y.split(c.batch_size))])
                q=torch.stack((a.mean(),b.mean(),(a-b).mean(),(a-b).square().mean()))
                cost["forward_examples"]+=2*n
            vec(f"task_{k}",group,4,q,n)
    else:
        for k in range(t+1):
            group="current" if k==t else "past"; key=f"task_{k}";pair=groups.get(k)
            hist_names=("population_activity","true_class_margin","neighborhood_purity","twonn_geometry","spatial_autocorrelation","activation_correlation_profile","representation_anisotropy")
            size={"class_selectivity":d,"directional_gradient_concentration":1,"gradient_noise_ratio":3,
                  "kernel_target_alignment":1,"brightness_response":6,"selective_risk_profile":4,
                  "translation_response":6,"frequency_response":4,"residual_branch_effect":8,
                  "joint_residual_interaction":3,"frozen_anchor_patch":3,
                  "reference_interpolation_barrier":4,"effective_receptive_field":3,
                  "occlusion_response":6,"contrast_response":6,"blur_response":6,
                  "nonlinear_response_remainder":3,"feature_rips_persistence":6,
                  "feature_graph_signal_energy":3,"threeway_kernel_dependence":3,
                  "conditional_coding_gain":4,"uncertainty_adjusted_margin":2,
                  "adaptive_brightness_acquisition":2,"anchor_procrustes_geometry":2,
                  "spatial_variogram_profile":6,"feature_split_half_reliability":3}.get(name)
            special={"persistence_landscape":(132,"comparison_persistence_landscape"),"betti_curve":(66,"comparison_betti"),"graph_heat_trace":(5,"comparison_heat_trace")}.get(op) if name in ("feature_rips_persistence","feature_graph_signal_energy") else None
            if name=="feature_rips_persistence" and op=="persistence_silhouette":special=(66,"comparison_silhouette")
            if name=="feature_rips_persistence" and op in PERSISTENCE_IMAGE_OPS:special=(128,"comparison_profile")
            if name=="reference_interpolation_barrier" and op!="default":special=(5,"comparison_profile")
            if name=="anchor_procrustes_geometry" and op=="orthogonal_procrustes":special=(4*d,"comparison_anchor_matrix")
            if name=="relu_hurdle" and op in ("hellinger_kantorovich","unbalanced_w1"):special=(8,"comparison_submass")
            if special:size=special[0]
            if pair is None:
                if special:put(key,group,size,special[1],None,0)
                elif name in hist_names:hist(key,group,None)
                elif name=="activation_statistic_heterogeneity":hist(key+"_means",group,None);hist(key+"_variances",group,None)
                elif name=="relu_hurdle":
                    put(key+"_zero",group,1,"unit_l1")
                    if op in ("hurdle_quantile_w1","hurdle_quantile_w2"):hist(key+"_positive",group,None)
                    else:put(key+"_positive",group,8,"tv")
                elif name=="uncertainty_adjusted_margin":
                    if op=="default":put(key,group,2,"uncertain_mean")
                    elif op in margin_moment_ops:put(key,group,2,"moments")
                    else:hist(key,group,None)
                else:vec(key,group,size,None,0)
                continue
            x,y=pair;n=len(x);q=None
            from . import research_advanced as advanced
            if name=="adaptive_brightness_acquisition":
                q,n=advanced.acquisition(model,x,y,k,c.batch_size,getattr(ex.args,"sync_research_acquisition","adaptive"),cost)
            elif name=="anchor_procrustes_geometry":
                if ex.anchor is not None and getattr(ex,"tier_a_anchor_ready",False) and (getattr(ex.args,"dataset_manifest",None) or {}).get("public_probe_per_class"):
                    from .extra_signals import features
                    xx=public_inputs(ex,c,k);xx=xx[fixed_indices(len(xx),32,xx.device)]
                    if special:
                        if len(xx)>=4:
                            xx=xx[fixed_indices(len(xx),4,xx.device)];h=features(model,xx,c.batch_size);q=h[:,fixed_indices(h.shape[1],d,h.device)];q=q-q.mean(0);n=4;cost["forward_examples"]+=n
                    else:
                        q=advanced.procrustes(features(model,xx,c.batch_size),features(ex.anchor,xx,c.batch_size))
                        n=len(xx);cost["forward_examples"]+=2*n
            elif name=="spatial_variogram_profile":
                with torch.no_grad():
                    z=torch.cat([model.layer1(F.relu(model.bn1(model.conv1(xx)))) for xx in x.split(c.batch_size)])
                q=advanced.variogram(z[:,fixed_indices(z.shape[1],d,z.device)])
                cost["forward_examples"]+=n
            elif name=="spatial_autocorrelation":
                with torch.no_grad():
                    z=torch.cat([model.layer1(F.relu(model.bn1(model.conv1(xx)))) for xx in x.split(c.batch_size)])
                q=moran(z[:,fixed_indices(z.shape[1],d,z.device)])
                cost["forward_examples"]+=n
            elif name=="reference_interpolation_barrier":
                if ex.anchor is not None and getattr(ex,"tier_a_anchor_ready",False):
                    ref=ex.anchor.state_dict();local=model.state_dict();tmp=copy.deepcopy(model).eval();losses=[]
                    with torch.no_grad():
                        for alpha in (0.,.25,.5,.75,1.):
                            tmp.load_state_dict({key:(ref[key].to(v)*(1-alpha)+v*alpha) if v.is_floating_point() else v
                                                 for key,v in local.items()})
                            logits=torch.cat([tmp(xx,k) for xx in x.split(c.batch_size)])
                            losses.append(F.cross_entropy(logits,y))
                    a,b=losses[0],losses[-1]
                    excess=torch.stack([v-((1-alpha)*a+alpha*b) for alpha,v in zip((.25,.5,.75),losses[1:-1])])
                    q=torch.stack(losses) if op!="default" else [a,b,excess.max().clamp_min(0),excess.mean()]
                    cost["forward_examples"]+=5*n
            elif name=="effective_receptive_field":
                # Center activation of eight fixed channels in stage 2.
                u=x[:min(4,n)].detach().clone().requires_grad_(True)
                z=model.layer2(model.layer1(F.relu(model.bn1(model.conv1(u)))))
                v=z[:,fixed_indices(z.shape[1],8,z.device),z.shape[-2]//2,z.shape[-1]//2].mean(1)
                grad=torch.autograd.grad(v.sum(),u)[0].square().sum(1)
                cost["forward_examples"]+=len(u);cost["backward_examples"]+=len(u)
                mass=grad.sum((-2,-1));keep=mass>1e-12
                if keep.any():
                    w=grad[keep]/mass[keep,None,None]
                    yy,xx=torch.meshgrid(torch.linspace(-1,1,w.shape[-2],device=w.device),
                                         torch.linspace(-1,1,w.shape[-1],device=w.device),indexing="ij")
                    my=(w*yy).sum((-2,-1));mx=(w*xx).sum((-2,-1))
                    dy=yy-my[:,None,None];dx=xx-mx[:,None,None]
                    a=(w*dy.square()).sum((-2,-1));b=(w*dx.square()).sum((-2,-1));cxy=(w*dx*dy).sum((-2,-1))
                    trace=a+b;gap=((a-b).square()+4*cxy.square()).sqrt()
                    q=torch.stack((trace.mean(),(gap/trace.clamp_min(1e-12)).mean(),(mx.square()+my.square()).sqrt().mean()))
                    n=int(keep.sum())
                else:n=0
            elif name=="nonlinear_response_remainder":
                with torch.no_grad():
                    def predict(z):return torch.cat([model(xx,k) for xx in z.split(c.batch_size)])
                    p=predict(x);plus=predict(x+.01);minus=predict(x-.01);far=predict(x+.25)
                    linear=(plus-minus)*(.25/.02);actual=far-p
                    residual=(actual-linear).norm(dim=1)
                    q=torch.stack((residual.mean(),actual.norm(dim=1).mean(),
                                   (residual/(actual.norm(dim=1)+linear.norm(dim=1)+1e-12)).mean()))
                cost["forward_examples"]+=4*n
            elif name in ("translation_response","frequency_response","occlusion_response","contrast_response","blur_response"):
                with torch.no_grad():
                    p0=torch.cat([model(xx,k) for xx in x.split(c.batch_size)])
                    probs=p0.softmax(-1);loss0=F.cross_entropy(p0,y);q=[]
                    if name=="translation_response":
                        # Reflection padding, no wraparound. Shift right by fixed pixels.
                        variants=[F.pad(x,(a,0,0,0),mode="reflect")[...,:x.shape[-1]] for a in (1,2,4)]
                    elif name=="occlusion_response":
                        variants=[]
                        for side in (4,8,12):
                            z=x.clone();cy,cx=x.shape[-2]//2,x.shape[-1]//2
                            z[...,max(0,cy-side//2):min(x.shape[-2],cy+(side+1)//2),
                              max(0,cx-side//2):min(x.shape[-1],cx+(side+1)//2)]=0.
                            variants.append(z)
                    elif name=="contrast_response":
                        center=x.mean((-2,-1),keepdim=True)
                        variants=[center+(x-center)*a for a in (.5,.75,1.25)]
                    elif name=="blur_response":
                        variants=[F.avg_pool2d(F.pad(x,(k//2,)*4,mode="reflect"),k,stride=1) for k in (3,5,7)]
                    else:
                        fft=torch.fft.rfft2(x)
                        fy=torch.fft.fftfreq(x.shape[-2],device=x.device)[:,None]
                        fx=torch.fft.rfftfreq(x.shape[-1],device=x.device)[None,:]
                        mask=(fy.square()+fx.square())<=.15**2
                        variants=[torch.fft.irfft2(fft*torch.where(mask,.5,1.),s=x.shape[-2:]),
                                  torch.fft.irfft2(fft*torch.where(mask,1.,.5),s=x.shape[-2:])]
                    for z in variants:
                        v=torch.cat([model(xx,k) for xx in z.split(c.batch_size)])
                        q.extend([F.cross_entropy(v,y)-loss0,(probs-v.softmax(-1)).abs().sum(1).mean()/2])
                cost["forward_examples"]+=(1+len(variants))*n
            elif name in ("residual_branch_effect","joint_residual_interaction","frozen_anchor_patch"):
                def evaluate_mask(modules):
                    hooks=[m.register_forward_hook(lambda mod,inp,out:torch.zeros_like(out)) for m in modules]
                    try:
                        with torch.no_grad():return torch.cat([model(xx,k) for xx in x.split(c.batch_size)])
                    finally:
                        for hook in hooks:hook.remove()
                p0=evaluate_mask(());loss0=F.cross_entropy(p0,y);cost["forward_examples"]+=n
                stages=[model.layer1[-1].bn2,model.layer2[-1].bn2,model.layer3[-1].bn2,model.layer4[-1].bn2]
                if name=="residual_branch_effect":
                    q=[]
                    for m in stages:
                        v=evaluate_mask((m,));cost["forward_examples"]+=n
                        q.extend([F.cross_entropy(v,y)-loss0,(p0.softmax(-1)-v.softmax(-1)).abs().sum(1).mean()/2])
                elif name=="joint_residual_interaction":
                    a,b,ab=[F.cross_entropy(evaluate_mask(ms),y)-loss0 for ms in ((stages[1],),(stages[2],),(stages[1],stages[2]))]
                    cost["forward_examples"]+=3*n;q=[a,b,ab-a-b]
                elif ex.anchor is not None and getattr(ex,"tier_a_anchor_ready",False):
                    vals=[];refs=[]
                    with torch.no_grad():
                        for xx in x.split(c.batch_size):
                            h=ex.anchor.layer2(ex.anchor.layer1(F.relu(ex.anchor.bn1(ex.anchor.conv1(xx)))))
                            ref=ex.anchor(xx,k);refs.append(ref)
                            hook=model.layer2.register_forward_hook(lambda m,i,o:h)
                            try:vals.append(model(xx,k))
                            finally:hook.remove()
                    v=torch.cat(vals);ref=torch.cat(refs);cost["forward_examples"]+=3*n
                    q=[F.cross_entropy(v,y)-loss0,F.cross_entropy(ref,y)-loss0,
                       (p0.softmax(-1)-v.softmax(-1)).abs().sum(1).mean()/2]
            elif name=="brightness_response":
                # CIFAR normalized-input coordinates, not a claimed physical luminance model.
                with torch.no_grad():
                    logits=torch.cat([model(xx,k) for xx in x.split(c.batch_size)])
                    p=logits.softmax(-1);loss=F.cross_entropy(logits,y);q=[]
                    for delta in (-.25,.25,.5):
                        v=torch.cat([model(xx+delta,k) for xx in x.split(c.batch_size)])
                        q.extend([F.cross_entropy(v,y)-loss,(p-v.softmax(-1)).abs().sum(1).mean()/2])
                cost["forward_examples"]+=4*n
            else:
                h,logits,p,res,design,g,loss=native_head(model,x,y,k,c.batch_size,ex.args,d)
                cost["forward_examples"]+=n
                if name=="population_activity":q=(h>0).float().mean(1)
                elif name=="true_class_margin":
                    alt=logits.clone();alt.scatter_(1,y[:,None],-torch.inf)
                    q=logits.gather(1,y[:,None])[:,0]-alt.max(1).values
                elif name=="class_selectivity":
                    # Per-channel variance of class means / total variance. At
                    # least two classes with two examples each; class-balanced.
                    labels=[v for v in y.unique() if (y==v).sum()>=2]
                    if len(labels)>=2:
                        h=h[:,fixed_indices(h.shape[1],d,h.device)]
                        centers=torch.stack([h[y==v].mean(0) for v in labels])
                        within=torch.stack([h[y==v].var(0,unbiased=False) for v in labels]).mean(0)
                        between=centers.var(0,unbiased=False)
                        q=between/(between+within+1e-12)
                elif name=="relu_hurdle":
                    # Preserve per-image zero fraction and positive values as distinct blocks.
                    a=h[:,fixed_indices(h.shape[1],d,h.device)]
                    positive=a[a>0]
                    if special:
                        q=histogram_rows(positive[:,None])*len(positive)/a.numel() if len(positive) else a.new_zeros(8)
                        put(key,group,8,"comparison_submass",q,n);continue
                    put(key+"_zero",group,1,"unit_l1",(a<=0).float().mean(),n)
                    if op in ("hurdle_quantile_w1","hurdle_quantile_w2"):
                        hist(key+"_positive",group,positive)
                    else:put(key+"_positive",group,8,"tv",histogram_rows(positive[:,None]) if len(positive) else None,len(positive))
                    continue
                elif name=="feature_rips_persistence":
                    if op in PERSISTENCE_IMAGE_OPS:
                        from .research_remaining import persistence_image
                        q=persistence_image(h)
                        n=min(n,16)
                    else:q=advanced.persistence_curves(h,op) if special else advanced.persistence_profile(h)
                elif name=="feature_graph_signal_energy":q=advanced.sample_graph_heat(h) if special else advanced.graph_energy(h,y)
                elif name=="threeway_kernel_dependence":q=advanced.joint_dependence(h,seed(ex.args.seed,"threeway_kernel"),"lancaster" if op=="lancaster_profile_l2" else "dhsic")
                elif name=="conditional_coding_gain":q=advanced.coding_gain(h,y,c.classes_per_task)
                elif name=="uncertainty_adjusted_margin":
                    alt=logits.clone();alt.scatter_(1,y[:,None],-torch.inf)
                    margin=torch.tanh(logits.gather(1,y[:,None])[:,0]-alt.max(1).values)
                    if op in ("default",*margin_moment_ops):put(key,group,2,"uncertain_mean" if op=="default" else "moments",torch.stack((margin.mean(),margin.square().mean())) if n>=2 else None,n if n>=2 else 0)
                    else:hist(key,group,margin)
                    continue
                elif name=="feature_split_half_reliability":
                    if n>=8:
                        mid=n//2;a,b=h[:mid],h[mid:]
                        u,v=a.mean(0),b.mean(0)
                        va,vb=a.var(0,unbiased=False),b.var(0,unbiased=False)
                        rel=lambda m,z:(m-z).norm()/(m.norm()+z.norm()+1e-12)
                        ka,kb=target_alignment(a,y[:mid]),target_alignment(b,y[mid:])
                        if ka is not None and kb is not None:q=torch.stack((rel(u,v),rel(va,vb),(ka-kb).abs()))
                elif name=="directional_gradient_concentration":q=directional_concentration(g)
                elif name=="gradient_noise_ratio":q=noise_components(g)
                elif name=="kernel_target_alignment":q=target_alignment(h,y)
                elif name=="activation_statistic_heterogeneity":
                    z=h[:,fixed_indices(h.shape[1],min(64,h.shape[1]),h.device)]
                    hist(key+"_means",group,z.mean(0) if n>=2 else None)
                    hist(key+"_variances",group,z.var(0,unbiased=False) if n>=2 else None)
                    continue
                elif name=="activation_correlation_profile":
                    z=h[:,fixed_indices(h.shape[1],min(64,h.shape[1]),h.device)];z=z-z.mean(0)
                    z=z[:,z.norm(dim=0)>1e-12]
                    if n>=3 and z.shape[1]>=2:
                        u=F.normalize(z,dim=0,eps=1e-12);corr=u.T@u
                        idx=torch.triu_indices(len(corr),len(corr),1,device=corr.device);q=corr[idx[0],idx[1]]
                elif name=="representation_anisotropy":
                    z=h[h.norm(dim=1)>1e-12]
                    if len(z)>=3:
                        sim=unit_rows(z)@unit_rows(z).T;idx=torch.triu_indices(len(z),len(z),1,device=z.device);q=sim[idx[0],idx[1]]
                elif name=="selective_risk_profile":
                    order=p.max(1).values.argsort(descending=True,stable=True)
                    err=(logits.argmax(1)!=y).float()[order]
                    if n>=4:q=torch.stack([err[:max(1,math.ceil(n*f))].mean() for f in (.25,.5,.75,1.)])
                elif name=="neighborhood_purity":q=neighbor_purity(h,y)
                elif name=="twonn_geometry":q=twonn_logratio(h)
                else:raise ValueError(name)
            if special:put(key,group,size,special[1],q,n if q is not None else 0)
            elif name in hist_names:hist(key,group,q)
            else:vec(key,group,size,q,n if q is not None else 0)
    cost["seconds"]=time.monotonic()-start
    if not total:return None,cost
    coordinate=f"research_v3:{name}:{ex.args.seed}:{d}"
    if name=="reference_normalized_fusion" and getattr(ex.args,"sync_fusion_compare","common")!="common":
        coordinate+=":fusion_compare="+ex.args.sync_fusion_compare
    report=ex._vector(c,t,r,version,kind,make_layout(layout,coordinate),values,total,"tier_a")
    if cache is not None:report=replace(report,window=f"research_update:{cache['round']}",model_version=cache["start_version"])
    return report,cost
