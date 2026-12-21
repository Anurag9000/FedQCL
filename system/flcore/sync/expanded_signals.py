"""Bounded, pre-admission A09–A33 descriptors. No raw samples leave clients.
Nonlinear summaries in M2 are support-weighted descriptor centroids, not exact
pooled-population quantiles, eigenspaces or covariance. Gradient coordinates
are projected native linear-head coordinates except A09's virtual full update.
"""
import copy, math, time
import torch
import torch.nn.functional as F
from .signals import seed
from .tier_a_signals import replay_groups, replay_diagnostic, public_inputs
from .tier_a_reports import make_layout
from .extra_signals import features
from .expanded_registry import KINDS

def project(z, dim, args, tag):
    gen=torch.Generator().manual_seed(seed(args.seed,"expanded_projection",tag,z.shape[-1],dim))
    p=torch.randn(z.shape[-1],dim,generator=gen,dtype=z.dtype).to(z.device)/math.sqrt(dim)
    return z@p

def quant(z):
    return torch.quantile(z,torch.tensor([.1,.25,.5,.75,.9],device=z.device),dim=0).flatten()

def cov(z):
    q=z-z.mean(0)
    return q.T@q/max(1,len(z))

def flat(*xs):
    return torch.cat([torch.as_tensor(v).detach().cpu().float().reshape(-1) for v in xs])

def native_head(model,x,y,k,batch,args,d):
    h=features(model,x,batch)
    with torch.no_grad():
        logits=model.heads[k](h);p=logits.softmax(-1)
        residual=p-F.one_hot(y,p.shape[1])
        design=torch.cat((h,torch.ones_like(h[:,:1])),1)
        z=project(design,d,args,"head_design")
        g=(residual[:,:,None]*z[:,None,:]).flatten(1)
        g=project(g,d,args,"head_gradient")
        loss=F.cross_entropy(logits,y,reduction="none")
    return h,logits,p,residual,z,g,loss

def extract(ex,c,data,t,r,version,kind):
    from .research_registry import RESEARCH_KINDS
    if kind in RESEARCH_KINDS:
        from .research_signals import extract as research_extract
        return research_extract(ex,c,data,t,r,version,kind)
    if kind not in KINDS:raise ValueError("unknown expanded signal")
    name=kind.removeprefix("tier_a_ext_")
    from .expanded_registry import AUDIT_NAMES
    if name in AUDIT_NAMES:
        from .audit_signals import extract as audit_extract
        return audit_extract(ex,c,data,t,r,version,kind)
    from .layer_signals import ENHANCED,extract as layer_extract
    from .expanded_registry import LAYER_NAMES
    if name in (*LAYER_NAMES,*ENHANCED):return layer_extract(ex,c,data,t,r,version,kind)
    start=time.monotonic()
    cost={"observation_round":r,"forward_examples":0,"backward_examples":0,"seconds":0.,
          "replay_loss_by_task":{},"replay_loss_change_by_task":{}}
    model=copy.deepcopy(c.model).eval()
    replay_diagnostic(ex,c,model,{k:None for k in c.task_memories if k<t and c.task_memories[k]},cost,t)
    groups=replay_groups(ex,c,t,r)
    current=ex._probe(c,data,t,r)
    if current is not None:groups[t]=current
    d=max(2,min(16,ex.args.sync_sketch_dim)); C=c.classes_per_task
    layout=[]; values=[]; total=0
    def put(k,label,n,v=None,support=0,metric="relative"):
        nonlocal total
        layout.append((f"task_{k}_{label}","current" if k==t else "past",n,metric))
        if support:
            v=torch.as_tensor(v).detach().cpu().flatten()
            if len(v)!=n or not torch.isfinite(v).all():raise ValueError("invalid expanded descriptor "+name)
            values.extend([float(support),*v.tolist()]);total+=support
        else:values.extend([0.]*(n+1))
    def finish():
        cost["seconds"]=time.monotonic()-start
        if not total:return None,cost
        return ex._vector(c,t,r,version,kind,make_layout(layout,f"expanded_v2:{name}:{ex.args.seed}:{d}"),values,max(1,sum(len(xx) for xx,yy in groups.values())),"tier_a"),cost
    if name=="virtual_transfer":
        # Deterministic disjoint update/evaluation samples. A single current-data
        # virtual SGD step is tested against every available historical task.
        if current is None or len(current[0])<2:return finish()
        x,y=current;split=len(x)//2
        virtual=copy.deepcopy(model).eval()
        virtual.zero_grad(set_to_none=True)
        for bx,by in zip(x[:split].split(c.batch_size),y[:split].split(c.batch_size)):
            (F.cross_entropy(virtual(bx,t),by,reduction="sum")/split).backward()
        with torch.no_grad():
            for p in virtual.parameters():
                if p.grad is not None:p.add_(p.grad,alpha=-.005)
        cost["forward_examples"]+=split;cost["backward_examples"]+=split
        for k in range(t+1):
            pair=(x[split:],y[split:]) if k==t else groups.get(k)
            if pair is None:put(k,"transfer",2);continue
            xx,yy=pair
            with torch.no_grad():
                old=F.cross_entropy(model(xx,k),yy);new=F.cross_entropy(virtual(xx,k),yy)
            put(k,"transfer",2,flat(old,old-new),len(xx));cost["forward_examples"]+=2*len(xx)
        return finish()
    if name=="replay_age":
        for k in range(t+1):
            if k==t:
                items=data;age=0
            else:
                items=c.task_memories.get(k,[]);age=max(0,r-c.memory_rounds.get(k,r))
            if not len(items):put(k,"memory",C+3);continue
            counts=torch.bincount(torch.tensor([int(y)%C for _,y in items]),minlength=C).float()
            put(k,"memory",C+3,flat(counts/counts.sum(),math.log1p(len(items)),math.log1p(age),
                 cost["replay_loss_change_by_task"].get(k,0.)),len(items))
        return finish()
    from .comparators import kernel_embedding,marginal_row_layout,marginal_rows,use_hist,use_time,path_values,WINDOW
    row_width,row_metric=marginal_row_layout(ex.args)
    def histogram_rows(x):return marginal_rows(x,row_width)
    if name=="temporal_trajectory":
        for k in range(t+1):
            pair=groups.get(k)
            key=f"expanded_temporal:{k}"
            hist=c.signal_history.setdefault(key,[])
            if pair is not None:
                xx,yy=pair
                with torch.no_grad():loss=F.cross_entropy(model(xx,k),yy).item()
                h=torch.bincount(yy,minlength=C).float();h=h/h.sum()
                z=flat(h,loss)
                if not hist or hist[-1][0]!=r:hist.append((r,z.tolist()))
                hist[:]=hist[-max(WINDOW,ex.args.sync_history):]
                cost["forward_examples"]+=len(xx)
            if use_time(ex.args):
                v=path_values(hist,r) if pair is not None else None
                put(k,"trajectory",WINDOW*(C+1),v,WINDOW if v is not None else 0,"comparison_path");continue
            if len(hist)<2 or pair is None:put(k,"trajectory",4);continue
            z=torch.tensor([a[1] for a in hist]);ts=torch.tensor([a[0] for a in hist])
            steps=(z[1:]-z[:-1]).norm(dim=1)/(ts[1:]-ts[:-1]).clamp_min(1)
            put(k,"trajectory",4,flat(steps[-1],steps[-1]-steps[-2] if len(steps)>1 else 0.,steps.mean(),(z[-1]-z[0]).norm()),len(hist))
        return finish()
    if name=="anchor_similarity":
        for k in range(t+1):
            # Paired real public probes where available; deterministic synthetic
            # anchors for legacy streams without a reserved probe.
            if (getattr(ex.args,"dataset_manifest",None) or {}).get("public_probe_per_class"):
                x=public_inputs(ex,c,k)
            elif current is not None:
                gen=torch.Generator().manual_seed(seed(ex.args.seed,"expanded_public",k))
                x=torch.randn((32,*current[0].shape[1:]),generator=gen).to(c.device)
            else:
                put(k,"gram",32*32,metric="cka");put(k,"paired_geometry",10);continue
            # fixed 32 rows, same row order across clients
            if len(x)<32:x=x.repeat((math.ceil(32/len(x)),)+(1,)*(x.ndim-1))
            idx=torch.linspace(0,len(x)-1,32,device=x.device).round().long()
            x=x[idx]
            raw=features(model,x,c.batch_size).cpu();h=raw-raw.mean(0)
            gram=h@h.T
            put(k,"gram",1024,gram/gram.norm(),32,"cka") if gram.norm()>0 else put(k,"gram",1024,metric="cka")
            geometry=None
            if ex.anchor is not None and getattr(ex,"tier_a_anchor_ready",False):
                from .representation import measures
                anchor=features(ex.anchor,x,c.batch_size).cpu()
                geometry=measures(raw.numpy(),anchor.numpy(),rank=8)
                cost["forward_examples"]+=32
            put(k,"paired_geometry",10,geometry,32 if geometry is not None else 0)
            cost["forward_examples"]+=32
        return finish()
    # Fixed-size, task-aware blocks with explicit missing evidence.
    sizes={"gradient_covariance":d+d*d+2,"conditional_gradients":2*d,
           "joint_observables":(2*d+1)+(2*d+1)**2,"kernel_mmd":4*d,"loss_tails":7,
           "fisher_structure":d*d,"activation_gram":d*d,"sliced_wasserstein":5*d,
           "support_coverage":4*d,"gradient_subspace":d*d,"gradient_curvature":3,
           "confusion":C,"decision_geometry":15,"gradient_cancellation":3,
           "cluster_geometry":3,"preactivation":4*d,"batchnorm_shift":3*d,
           "robust_quantiles":5*d,"perturbation":3,"residual_paths":4,
           "coactivation":d*d+d}
    native_hist=use_hist(ex.args,name,("loss_tails","decision_geometry"))
    if native_hist:sizes[name]=row_width*(3 if name=="decision_geometry" else 1)
    conditional=name in ("conditional_gradients","loss_tails","confusion","activation_gram","cluster_geometry")
    metric={"joint_observables":"covmom","confusion":"js","kernel_mmd":"bounded_l2","sliced_wasserstein":"bounded_l1","support_coverage":"tv"}.get(name,"relative")
    if native_hist:metric=row_metric
    if name=="gradient_subspace":
        from .comparison_registry import PSD_DISTANCE_OPS
        if getattr(ex.args,"sync_comparison","default") in PSD_DISTANCE_OPS:metric="comparison_psd"
    tail_grid=name=="loss_tails" and getattr(ex.args,"sync_comparison","default") in ("upper_tail_quantile","lower_tail_quantile","quantile_w1","quantile_w2")
    if tail_grid:sizes[name]=getattr(ex.args,"sync_research_quantiles",21);metric="comparison_quantile_grid"
    operator=getattr(ex.args,"sync_comparison","default")
    from .comparison_registry import RFF_MMD_OPS
    rff=name=="kernel_mmd" and operator in RFF_MMD_OPS
    if rff:sizes[name]=(12 if operator in ("multiscale_mmd","conditional_mmd") else 4)*d;metric="comparison_rff"
    if name=="conditional_gradients" and getattr(ex.args,"sync_comparison","default") in ("bures","log_euclidean","affine_invariant","logdet","gaussian_ot","mahalanobis","standardized_max","standardized_rms","shrinkage_bures","shrinkage_mahalanobis","gaussian_kl","gaussian_jeffreys","directed_logdet","von_neumann"):metric="moments"
    if name=="support_coverage" and getattr(ex.args,"sync_comparison","default") in ("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","chernoff","jensen_renyi","bhattacharyya","pearson_chi2","neyman_chi2","density_power","ks","cvm","anderson_darling","w1","w2","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd"):metric="comparison_probability_rows"
    if name=="support_coverage":
        from .comparison_registry import HIST_MOMENT_PAIRS
        if ex.args.sync_comparison in (*HIST_MOMENT_PAIRS[18],"kuiper"):metric="comparison_probability_rows"
        if row_metric=="comparison_quantile_rows":sizes[name]=row_width*d;metric=row_metric
    if name=="sliced_wasserstein" and getattr(ex.args,"sync_comparison","default") in ("w1","w2","sliced_wasserstein","max_sliced_wasserstein","sliced_wasserstein2","max_sliced_wasserstein2"):metric="comparison_quantiles"
    for k in range(t+1):
        pair=groups.get(k); labels=range(C) if conditional else (None,)
        if pair is None:
            for label in labels:put(k,str(label),sizes[name],metric=metric)
            continue
        x,y=pair
        h,logits,p,residual,design,g,loss=native_head(model,x,y,k,c.batch_size,ex.args,d)
        cost["forward_examples"]+=len(x)
        # Common frozen encoder for distribution-only descriptors.
        feature_names=("kernel_mmd","activation_gram","sliced_wasserstein","support_coverage","cluster_geometry","robust_quantiles")
        if name in feature_names:
            if ex.anchor is None or not getattr(ex,"tier_a_anchor_ready",False):
                for label in labels:put(k,str(label),sizes[name],metric=metric)
                continue
            z=project(features(ex.anchor,x,c.batch_size),d,ex.args,"frozen_features")
            z=F.normalize(z,dim=1);cost["forward_examples"]+=len(x)
        else:z=project(h,d,ex.args,"native_features")
        for label in labels:
            mask=y==label if label is not None else torch.ones_like(y,dtype=torch.bool)
            n=int(mask.sum())
            if not n:put(k,str(label),sizes[name],metric=metric);continue
            a=z[mask];b=g[mask];l=loss[mask];pr=p[mask];des=design[mask]
            if name in ("gradient_covariance","gradient_subspace","joint_observables") and n<2:
                put(k,str(label),sizes[name],metric=metric);continue
            if name=="gradient_covariance":
                mu=b.mean(0);v=cov(b);q=flat(mu,v,v.trace(),mu.square().sum())
            elif name=="conditional_gradients":q=flat(b.mean(0),b.square().mean(0))
            elif name=="joint_observables":
                joint=torch.cat((a,b,l[:,None]),1);q=flat(joint.mean(0),joint.T@joint/len(joint))
            elif name=="kernel_mmd":
                gen=torch.Generator().manual_seed(seed(ex.args.seed,"expanded_rff",d))
                w=torch.randn((d,4*d),generator=gen).to(a)*2
                phase=torch.rand(4*d,generator=gen).to(a)*2*math.pi
                q=kernel_embedding(a,seed(ex.args.seed,"multi_rff",d),"activation",4*d,operator) if rff else (math.sqrt(2/(4*d))*torch.cos(a@w+phase)).mean(0)
            elif name=="loss_tails":
                # Five quantiles, mean, empirical top-decile average.
                tail=n*.1;whole=int(tail);ordered=l.sort(descending=True).values
                cvar=(ordered[:whole].sum()+(tail-whole)*ordered[min(whole,n-1)])/tail
                q=torch.quantile(l,torch.linspace(0,1,getattr(ex.args,"sync_research_quantiles",21),device=l.device)) if tail_grid else histogram_rows(l[:,None]) if native_hist else flat(quant(l),l.mean(),cvar)
            elif name=="fisher_structure":q=(b.T@b/n).flatten()
            elif name=="activation_gram":q=(a.T@a/n).flatten()
            elif name=="sliced_wasserstein":
                # Fixed projection directions; L1 over quantile grid is
                # a discrete sliced-W1 approximation (not exact continuous OT).
                gen=torch.Generator().manual_seed(seed(ex.args.seed,"sliced_unit_directions",d))
                directions=F.normalize(torch.randn((d,d),generator=gen).to(a),dim=0)
                q=quant(a@directions)
            elif name=="support_coverage":
                # Fixed public RFF-like directions with occupancy bins.
                u=project(a,d,ex.args,"support")
                if metric=="comparison_quantile_rows":
                    q=marginal_rows(u,row_width)
                else:
                    bins=torch.bucketize(u.contiguous(),torch.tensor([-.25,0.,.25],device=u.device))
                    q=F.one_hot(bins,4).float().mean(0).flatten()
            elif name=="gradient_subspace":
                _,_,vh=torch.linalg.svd(b-b.mean(0),full_matrices=False)
                rank=min(3,n-1,d,int(torch.linalg.matrix_rank(b-b.mean(0))))
                if getattr(ex.args,"sync_comparison","default") in ("principal_angles","chordal","projection"):
                    target=min(3,d-1)
                    if rank<target:put(k,str(label),sizes[name],metric=metric);continue
                    rank=target
                if rank==0:put(k,str(label),sizes[name],metric=metric);continue
                basis=vh[:rank];q=(basis.T@basis/rank).flatten()
            elif name=="gradient_curvature":
                # Exact CE Hessian in projected head-design coordinates.
                u=residual[mask,:,None]*des[:,None,:]
                direction=u.mean(0); response=des@direction.T
                hv=(pr*(response-(pr*response).sum(1,keepdim=True))).T@des/n
                norm=direction.square().sum()
                trace=((pr*(1-pr)).sum(1)*des.square().sum(1)).mean()
                q=flat(norm,trace,(direction*hv).sum()/norm.clamp_min(1e-12))
            elif name=="confusion":q=torch.bincount(pr.argmax(1),minlength=C).float()/n
            elif name=="decision_geometry":
                top=pr.topk(2,dim=1).values
                ent=-(pr*pr.clamp_min(1e-12).log()).sum(1)
                energy=-torch.logsumexp(logits[mask],dim=1)
                q=histogram_rows(torch.stack((top[:,0]-top[:,1],ent,energy),1)) if native_hist else flat(quant(top[:,0]-top[:,1]),quant(ent),quant(energy))
            elif name=="gradient_cancellation":
                norms=b.norm(dim=1);q=flat(torch.where(norms.sum()>0,1-b.sum(0).norm()/norms.sum().clamp_min(1e-12),norms.sum()),
                    b.sign().mean(0).abs().mean(),norms.mean())
            elif name=="cluster_geometry":
                center=a.mean(0);global_center=z.mean(0)
                scatter=(a-center).square().sum(1).mean()
                between=(center-global_center).square().sum()
                q=flat(scatter,between,between/(scatter+1e-6))
            elif name in ("preactivation","batchnorm_shift","coactivation","residual_paths"):
                # Inspect actual first-layer preactivations, BN input and
                # first residual block, using eval-mode copies.
                with torch.no_grad():
                    pre=model.conv1(x)
                    u=project(pre.mean(dim=(2,3)),d,ex.args,"preactivation")
                    if name=="preactivation":q=flat(u.mean(0),u.var(0,unbiased=False),u.abs().mean(0),(u>0).float().mean(0))
                    elif name=="batchnorm_shift":
                        bn=model.bn1
                        zz=(pre-bn.running_mean[None,:,None,None])/(bn.running_var[None,:,None,None]+bn.eps).sqrt()
                        w=project(zz.mean((2,3)),d,ex.args,"bn")
                        q=flat(w.mean(0),w.var(0,unbiased=False),w.square().mean(0))
                    elif name=="coactivation":
                        fire=(u>0).float();q=flat(fire.mean(0),fire.T@fire/n)
                    else:
                        inp=F.relu(model.bn1(pre));block=model.layer1[0]
                        # bn2 output is pre-sum residual branch in ResNet18.
                        captured=[]
                        hook=block.bn2.register_forward_hook(lambda m,i,o:captured.append(o))
                        try:out=block(inp)
                        finally:hook.remove()
                        res=captured[0].flatten(1);skip=inp.flatten(1)
                        ratio=res.norm(dim=1)/skip.norm(dim=1).clamp_min(1e-12)
                        q=flat(ratio.mean(),ratio.var(unbiased=False),F.cosine_similarity(res,skip).mean(),out.flatten(1).norm(dim=1).mean())
                cost["forward_examples"]+=len(x)
            elif name=="robust_quantiles":q=quant(a)
            elif name=="perturbation":
                # Horizontal flip is a label-preserving CIFAR image probe.
                with torch.no_grad():pp=model(x.flip(-1),k).softmax(-1)
                q=flat((p-pp).abs().sum(1).mean()/2,(p.argmax(1)!=pp.argmax(1)).float().mean(),
                       (p*(p.clamp_min(1e-12).log()-pp.clamp_min(1e-12).log())).sum(1).mean())
                cost["forward_examples"]+=len(x)
            else:raise ValueError(name)
            put(k,str(label),sizes[name],q,n,metric)
    return finish()
