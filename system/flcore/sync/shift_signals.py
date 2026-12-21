"""Distribution-shift probes, A164–A186. Reference-relative descriptors, not p-values.
Public probes are reserved, fixed and class-major; no private rows leave the
client. Reference fitting is separated from held-out reference diagnostics.
Nonlinear descriptor pooling is not exact population pooling.
"""
import math
import torch
import torch.nn.functional as F
from .expanded_signals import project
from .extra_signals import features
from .research_functional import public
from .signals import seed

NAMES=["composition_conditional_loss","gradient_drift_factorization","reference_conditioned_residual","standardized_predictive_residual","class_prior_adjusted_prediction","uniform_target_gradient","entropy_gradient","teacher_disagreement_gradient","augmentation_consistency_gradient","local_binary_texture","graylevel_cooccurrence","edge_orientation","activation_pattern_rarity","reference_channel_exceedance","sparse_neuron_drift","cross_layer_drift_amplification","neighborhood_hubness","reference_pit","reference_surprisal","density_ratio_ess","reference_stein_features","conditional_quantile_residual","directional_reference_coverage"]
SIZES=dict(zip(NAMES,[7,5,3,4,3,4,4,4,4,256,128,8,5,3,5,8,3,10,4,6,4,3,2]))

def class_centered_residuals(values, labels, reference, reference_labels, classes):
    residuals={}
    for label in range(classes):
        local_values=values[labels==label]
        reference_values=reference[reference_labels==label]
        if len(local_values) and len(reference_values):
            residuals[label]=local_values-reference_values.mean()
    return residuals

def flat(v):
    return torch.stack([torch.as_tensor(x).detach().cpu().reshape(()) for x in v])

def composition(y,l,ry,rl,classes,profile=False):
    """Exact unconditioned mean-loss decomposition, including support changes.

    Common class means are defined only where both windows have samples.
    Entry and exit are contributions to the aggregate loss change, not
    counterfactual within-class effects. No missing class mean is imputed.
    """
    p=torch.bincount(y,minlength=classes).float()/len(y)
    q=torch.bincount(ry,minlength=classes).float()/len(ry)
    common=(p>0)&(q>0);enter=(p>0)&(q==0);exit=(p==0)&(q>0)
    parts=l.new_zeros((4,classes))
    for i in common.nonzero().flatten():
        mu=l[y==i].mean();nu=rl[ry==i].mean()
        parts[0,i]=(p[i]-q[i])*nu;parts[1,i]=p[i]*(mu-nu)
    for i in enter.nonzero().flatten():parts[2,i]=p[i]*l[y==i].mean()
    for i in exit.nonzero().flatten():parts[3,i]=-q[i]*rl[ry==i].mean()
    a,b,en,ex=parts.sum(1)
    total=l.mean()-rl.mean()
    if not torch.allclose(a+b+en+ex,total,atol=1e-5,rtol=1e-4):raise ValueError("loss decomposition residual")
    if profile:return parts
    return flat([a,b,en,ex,total,p[enter].sum(),q[exit].sum()])

def conditional_loss_effects(y,l,ry,rl,classes,robust=False):
    """Signed within-class mean-loss effects and descriptive pooled scales.

    Class identities stay fixed, and missing/undersampled classes have no
    estimand. The scale is within-window dispersion, not a standard error.
    """
    out=[]
    for j in range(classes):
        a=l[y==j];b=rl[ry==j];n=min(len(a),len(b))
        if n<2:out.append((None,0));continue
        if robust:
            ma,mb=a.median(),b.median()
            sa=1.4826*(a-ma).abs().median();sb=1.4826*(b-mb).abs().median()
            effect=ma-mb;scale=((sa.square()+sb.square())/2).sqrt()
        else:
            effect=a.mean()-b.mean();scale=((a.var(unbiased=False)+b.var(unbiased=False))/2).sqrt()
        out.append((torch.stack((effect,scale)),n))
    return out

def factorization(a,e,b,f,profile=False):
    ma=a.mean(0);me=e.mean(0);mb=b.mean(0);mf=f.mean(0)
    da=ma-mb;de=me-mf
    cov=lambda x,y:(y-y.mean(0)).T@(x-x.mean(0))/len(x)
    parts=[torch.outer(mf,da),torch.outer(de,mb),torch.outer(de,da),cov(a,e)-cov(b,f)]
    delta=e.T@a/len(a)-f.T@b/len(b)
    if not torch.allclose(sum(parts),delta,atol=2e-5,rtol=1e-4):raise ValueError("gradient factorization residual")
    if profile:return torch.stack([v.flatten() for v in parts])
    return flat([v.norm() for v in parts]+[delta.norm()])

def summary(x):
    x=x.flatten()
    return flat([x.mean(),x.std(unbiased=False),torch.quantile(x,.9),torch.quantile(x,.1)])

def gradient_profile(g):
    n=g.norm(dim=1)
    return flat([n.mean(),n.std(unbiased=False),g.mean(0).norm(),torch.quantile(n,.9)])

def texture(x,name):
    z=x.mean(1);center=z[:,1:-1,1:-1]
    if name=="local_binary_texture":
        code=torch.zeros_like(center,dtype=torch.long)
        for i,(a,b) in enumerate(((0,0),(0,1),(0,2),(1,2),(2,2),(2,1),(2,0),(1,0))):
            code+=((z[:,a:a+center.shape[1],b:b+center.shape[2]]>=center).long()<<i)
        h=torch.bincount(code.flatten(),minlength=256).float()
        return h/h.sum()
    if name=="graylevel_cooccurrence":
        # Fixed standardized-pixel bins; no per-window min/max rescaling.
        bins=torch.bucketize(z.contiguous(),z.new_tensor([-2.,-1.25,-.5,0.,.5,1.25,2.]))
        out=[]
        for a,b in ((bins[:,:,:-1],bins[:,:,1:]),(bins[:,:-1,:],bins[:,1:,:])):
            h=torch.bincount((8*a+b).flatten(),minlength=64).float();out.append(h/h.sum()/2)
        return torch.cat(out)
    dx=z[:,1:-1,2:]-z[:,1:-1,:-2];dy=z[:,2:,1:-1]-z[:,:-2,1:-1]
    mag=(dx.square()+dy.square()).sqrt()
    idx=(torch.remainder(torch.atan2(dy,dx),math.pi)*8/math.pi).long().clamp(0,7)
    h=torch.zeros(8,device=x.device).scatter_add_(0,idx.flatten(),mag.flatten())
    return h/h.sum() if h.sum()>1e-12 else None

def pit(x,ref):
    return ((x[:,None,:]>ref[None,:,:]).float()+.5*(x[:,None,:]==ref[None,:,:]).float()).mean(1)

def split_ref(x,y):
    fit=[];cal=[]
    for k in y.unique():
        idx=(y==k).nonzero().flatten();m=len(idx)//2
        fit.extend(idx[:m].tolist());cal.extend(idx[m:].tolist())
    return x[fit],y[fit],x[cal],y[cal]

def ratio_ess(a,b,seed_value=0,view="default"):
    """Two-fold cross-fitting with equal domain priors and matched sizes.

    Every held-out logit is computed by a model fitted on the other fold.
    This estimates a regularized classifier density-ratio proxy; clipping
    sensitivity is part of the report. Not a certified density estimate.
    """
    n=min(len(a),len(b))
    if n<4:return None
    rng=torch.Generator().manual_seed(seed_value)
    a=a[torch.randperm(len(a),generator=rng)[:n].to(a.device)].double()
    b=b[torch.randperm(len(b),generator=rng)[:n].to(b.device)].double()
    out=[];other=[]
    halves=[torch.arange(0,n//2,device=a.device),torch.arange(n//2,n,device=a.device)]
    for fit,test in (halves,halves[::-1]):
        x=torch.cat((a[fit],b[fit]));y=torch.cat((x.new_zeros(len(fit)),x.new_ones(len(fit))))
        mu=x.mean(0);sd=x.std(0,unbiased=False).clamp_min(1e-4)
        def design(v):
            return torch.cat((((v-mu)/sd).clamp(-8,8),v.new_ones((len(v),1))),1)
        z=design(x);w=z.new_zeros(z.shape[1]);pen=torch.ones_like(w);pen[-1]=0
        for _ in range(100):w-=.05*(z.T@(torch.sigmoid(z@w)-y)/len(z)+.05*pen*w)
        out.append(design(a[test])@w);other.append(design(b[test])@w)
    logits=torch.cat(out);current=torch.cat(other)
    def ess(cap):
        v=logits.clamp(-cap,cap).exp()
        return v.sum().square()/v.square().sum()/len(v)
    if view=="distribution":return logits,current
    if view=="profile":return torch.stack((ess(2),ess(4),ess(8)))
    weights=logits.clamp(-8,8).exp()
    error=F.binary_cross_entropy_with_logits(torch.cat((logits,current)),torch.cat((logits.new_zeros(n),current.new_ones(n))))
    return flat([ess(8),weights.std(unbiased=False)/weights.mean(),logits.abs().max(),error,ess(2),ess(4)])

def pattern_rarity(h,rh,seed_value,profile=False):
    # Multiple fixed common channel subsets; thresholds defined by reference
    # medians, avoiding the all-positive ReLU pattern degeneracy.
    rng=torch.Generator().manual_seed(seed_value);vals=[]
    for _ in range(8):
        ix=torch.randperm(h.shape[1],generator=rng)[:min(6,h.shape[1])].to(h.device)
        u,v=h[:,ix],rh[:,ix];med=v.median(0).values
        keep=v.max(0).values-v.min(0).values>1e-8
        if profile:
            # Keep fixed six-bit identities; reference-constant channels
            # produce zero bits rather than changing the codebook.
            weights=2**torch.arange(u.shape[1],device=h.device)
            code=(((u>med)&keep)*weights).sum(dim=1)
            vals.append(torch.bincount(code,minlength=64).float()/len(code))
            continue
        if not keep.any():continue
        u=u[:,keep];v=v[:,keep];med=med[keep]
        weights=2**torch.arange(u.shape[1],device=h.device)
        code=((u>med)*weights).sum(dim=1)
        rc=((v>med)*weights).sum(dim=1)
        K=2**u.shape[1];counts=torch.bincount(rc,minlength=K).float()
        sur=-((counts[code]+.5)/(counts.sum()+.5*K)).log()
        vals.append(torch.stack((sur.mean(),torch.quantile(sur,.9),(counts[code]==0).float().mean())))
    if not vals:return None
    z=torch.stack(vals)
    if profile:return z
    return flat([*z.mean(0),z[:,0].std(unbiased=False),z[:,2].max()])

def coverage(a,b,profile=False):
    # Match both reference and current sizes. Each threshold is a leave-one-
    # out radius quantile for that population, not literal support.
    n=min(len(a),len(b),32)
    if n<4:return None
    a=a[:n];b=b[:n]
    def threshold(z,p):
        d=torch.cdist(z,z);d.fill_diagonal_(float("inf"))
        return torch.quantile(d.min(1).values,p)
    d=torch.cdist(a,b)
    if profile:
        return torch.stack([torch.stack([(v>threshold(z,p)).float().mean() for p in (.5,.75,.9)]) for v,z in ((d.min(0).values,a),(d.min(1).values,b))]),n
    return flat([(d.min(0).values>threshold(a,.9)).float().mean(),(d.min(1).values>threshold(b,.9)).float().mean()])

def channel_stats(m,x,batch):
    layers=[]
    for xx in x.split(batch):
        z=F.relu(m.bn1(m.conv1(xx)));v=[]
        for stage in (m.layer1,m.layer2,m.layer3,m.layer4):
            z=stage(z);v.append(z.mean((2,3)))
        layers.append(v)
    return [torch.cat(v)[:,::max(1,v[0].shape[1]//32)][:,:32] for v in zip(*layers)]

def sparse_reference_effect(local,reference,labels,mode,op,seed_value):
    """Held-out reference resampling, matched observation count; descriptive
    sparse aggregate, not a formal HC/BJ null test under dependent channels."""
    rng=torch.Generator().manual_seed(seed_value);prob=[]
    for a,b in zip(local,reference):
        fit,_,cal,_=split_ref(b,labels)
        if min(len(a),len(fit),len(cal))<2:continue
        if mode=="exceedance":
            lo,hi=torch.quantile(fit,fit.new_tensor([.1,.9]),dim=0)
            stat=lambda v:((v<lo)|(v>hi)).float().mean(0)
        else:
            grid=fit.new_tensor([.1,.25,.5,.75,.9]);q=torch.quantile(fit,grid,dim=0)
            sd=fit.std(0,unbiased=False).clamp_min(.05)
            stat=lambda v:((torch.quantile(v,grid,dim=0)-q).abs()/sd).mean(0)
        observed=stat(a)
        null=torch.stack([stat(cal[torch.randint(len(cal),(len(a),),generator=rng).to(cal.device)]) for _ in range(64)])
        prob.append((1+(null>=observed).sum(0)).double()/65)
    if not prob:return None
    p=torch.cat(prob).sort().values;n=len(p);rank=torch.arange(1,n+1,device=p.device,dtype=p.dtype)/n
    active=(rank>p)&(p<=.5)
    if not active.any():score=p.new_zeros(())
    elif op=="higher_criticism":score=(math.sqrt(n)*(rank[active]-p[active])/torch.sqrt(p[active]*(1-p[active]))).max()
    else:
        a,b=rank[active],p[active]
        score=(n*(torch.xlogy(a,a/b)+torch.xlogy(1-a,(1-a)/(1-b)))).max()
    return torch.stack((score/(1+score),(p<=.1).double().mean()))

@torch.no_grad()
def extract(name,ex,c,model,groups,t,r,cost,put,d):
    ref=ex.anchor if getattr(ex,"tier_a_anchor_ready",False) else None
    op=getattr(ex.args,"sync_comparison","default")
    from .comparison_registry import CONDITIONAL_HIST_OPS
    conditional_distribution=op in CONDITIONAL_HIST_OPS and name in (
        "composition_conditional_loss","reference_conditioned_residual",
    )
    from .comparison_registry import PROBABILITY,CHI_OPERATORS,INFORMATION_OPERATORS
    from .distribution_views import put_distribution
    prob_ops=(*PROBABILITY,*CHI_OPERATORS,*INFORMATION_OPERATORS,"aitchison")
    conditional_scale_ops=("robust_standardized_rms","robust_standardized_max","standardized_rms")
    for k in range(t+1):
        pair=groups.get(k);q=None;n=0
        group="current" if k==t else "past";metric="relative";size=SIZES[name]
        gradient_mean=op in ("angular","canberra","bray_curtis")
        if name in NAMES[5:9] and op!="default":size=d if gradient_mean else d+d*d;metric="relative" if gradient_mean else "covmom"
        if name=="reference_stein_features" and op!="default":size=2*d;metric="relative" if op=="angular" else "comparison_profile"
        if name in ("local_binary_texture","graylevel_cooccurrence","edge_orientation","reference_pit"):metric="tv"
        if pair is not None:
            x,y=pair;n=len(x);C=c.classes_per_task
            if name in ("local_binary_texture","graylevel_cooccurrence","edge_orientation"):
                q=texture(x,name)
            elif name=="neighborhood_hubness" and n>=4:
                h=features(model,x,c.batch_size);cost["forward_examples"]+=n
                dist=torch.cdist(h,h);dist.fill_diagonal_(float("inf"))
                counts=torch.bincount(dist.topk(min(3,n-1),largest=False).indices.flatten(),minlength=n).float()
                q=flat([(counts==0).float().mean(),counts.max()/counts.sum(),counts.std(unbiased=False)/counts.mean()])
            elif name in ("uniform_target_gradient","entropy_gradient","teacher_disagreement_gradient","augmentation_consistency_gradient"):
                h=features(model,x,c.batch_size);cost["forward_examples"]+=n
                p=model.heads[k](h).softmax(-1)
                if name=="uniform_target_gradient":e=p-1/C
                elif name=="entropy_gradient":
                    logp=p.clamp_min(1e-12).log();e=-p*(logp-(p*logp).sum(1,keepdim=True))
                elif name=="teacher_disagreement_gradient":
                    e=None
                    if ref is not None:
                        target=torch.cat([ref(v,k).softmax(-1) for v in x.split(c.batch_size)])
                        cost["forward_examples"]+=n;e=p-target
                else:
                    shifted=F.pad(x,(1,0,0,0),mode="reflect")[...,:x.shape[-1]]
                    target=torch.cat([model(v,k).softmax(-1) for v in shifted.split(c.batch_size)])
                    cost["forward_examples"]+=n;e=p-target
                if e is not None:
                    a=project(torch.cat((h,torch.ones_like(h[:,:1])),1),d,ex.args,"shift_gradient")
                    g=(e[:,:,None]*a[:,None,:]).flatten(1)
                    if op!="default":
                        g=project(g,d,ex.args,"label_free_head_gradient");mu=g.mean(0)
                        q=mu if gradient_mean else torch.cat((mu,(g.T@g/len(g)).flatten())) if len(g)>=2 else None
                    else:q=gradient_profile(g)
            elif ref is not None and (anchor:=public(ex,c,k)) is not None:
                rx,ry=anchor
                # Data-shift probes measure BOTH windows with a fixed encoder.
                # A164–A168 use the same local model on both windows to isolate
                # data effects conditional on current model state.
                m=model if name in NAMES[:5] else ref
                if name in ("reference_channel_exceedance","sparse_neuron_drift","cross_layer_drift_amplification"):
                    a=channel_stats(m,x,c.batch_size);b=channel_stats(m,rx,c.batch_size)
                    cost["forward_examples"]+=n+len(rx);ds=[]
                    for u,v in zip(a,b):
                        scale=v.std(0,unbiased=False).clamp_min(.05)
                        grid=u.new_tensor([.1,.25,.5,.75,.9])
                        ds.append(((torch.quantile(u,grid,dim=0)-torch.quantile(v,grid,dim=0)).abs()/scale).mean(0))
                    if op in ("higher_criticism","berk_jones"):
                        mode="exceedance" if name=="reference_channel_exceedance" else "quantile"
                        q=sparse_reference_effect(a[-1:] if mode=="exceedance" else a,b[-1:] if mode=="exceedance" else b,ry,mode,op,seed(ex.args.seed,c.id,k,r,"sparse_reference"))
                        cost["sparse_reference_resamples"]=64
                    elif name=="reference_channel_exceedance":
                        lo,hi=torch.quantile(b[-1],b[-1].new_tensor([.1,.9]),dim=0)
                        v=(a[-1]<lo).float().mean(0);w=(a[-1]>hi).float().mean(0)
                        q=flat([v.mean(),w.mean(),(v+w).max()])
                    elif name=="sparse_neuron_drift":
                        v=torch.cat(ds);mass=v.sum()
                        q=flat([v.mean(),v.median(),v.max(),torch.quantile(v,.9),v.topk(max(1,len(v)//10)).values.sum()/mass.clamp_min(1e-12)])
                    else:q=torch.stack(ds) if op!="default" else flat([z for v in ds for z in (v.mean(),v.max())])
                else:
                    h=features(m,x,c.batch_size);rh=features(m,rx,c.batch_size)
                    cost["forward_examples"]+=n+len(rx)
                    p=m.heads[k](h).softmax(-1);rp=m.heads[k](rh).softmax(-1)
                    l=-p.gather(1,y[:,None]).clamp_min(1e-12).log()[:,0]
                    rl=-rp.gather(1,ry[:,None]).clamp_min(1e-12).log()[:,0]
                    a=project(h,d,ex.args,"shift_reference");b=project(rh,d,ex.args,"shift_reference")
                    if name=="composition_conditional_loss":
                        if conditional_distribution:q=class_centered_residuals(l,y,rl,ry,C)
                        elif op in conditional_scale_ops:q=conditional_loss_effects(y,l,ry,rl,C,op.startswith("robust_"))
                        elif op in prob_ops:q=torch.bincount(y,minlength=C).float()/len(y)
                        else:q=composition(y,l,ry,rl,C,op!="default")
                    elif name=="gradient_drift_factorization":
                        q=factorization(torch.cat((a,torch.ones_like(a[:,:1])),1),p-F.one_hot(y,C),torch.cat((b,torch.ones_like(b[:,:1])),1),rp-F.one_hot(ry,C),op!="default")
                    elif name=="class_prior_adjusted_prediction":
                        pairs={j:(p[y==j].mean(0),rp[ry==j].mean(0),int((y==j).sum()),int((ry==j).sum())) for j in range(C) if (y==j).any() and (ry==j).any()}
                        if op!="default":q=pairs
                        elif pairs:
                            v=torch.stack([(u-v).abs().sum()/2 for u,v,_,_ in pairs.values()]);q=flat([v.mean(),v.max(),len(v)/C])
                    elif name=="standardized_predictive_residual":
                        vals={}
                        for j in range(C):
                            z=(rp[ry==j,j]-1)
                            if len(z)>=2 and (y==j).any():vals[j]=(p[y==j,j]-1-z.mean())/z.std(unbiased=False).clamp_min(.05)
                        if op!="default":q=vals
                        elif vals:q=summary(torch.cat(list(vals.values())))
                    elif name=="activation_pattern_rarity":
                        q=pattern_rarity(h,rh,seed(ex.args.seed,"pattern_rarity"),op!="default")
                    elif name=="density_ratio_ess":q=ratio_ess(b,a,seed(ex.args.seed,c.id,k,r,"density_ratio"),"default" if op=="default" else "profile" if op in ("profile_l1","profile_slope") else "distribution")
                    elif name=="directional_reference_coverage":q=coverage(b,a,op!="default")
                    else:
                        # Stratified split of the reserved reference rows.
                        bf,by,bc,cy=split_ref(b,ry)
                        if len(bf)>=2 and len(bc)>=2:
                            mu=bf.mean(0);sd=bf.std(0,unbiased=False).clamp_min(.05)
                            z=(a-mu)/sd;cal=(bc-mu)/sd
                            if name=="reference_pit":
                                u=pit(a,bf);bin=(u*10).long().clamp(0,9);hist=torch.bincount(bin.flatten(),minlength=10).float();q=hist/hist.sum()
                            elif name=="reference_surprisal":
                                v=.5*(z.square()+2*sd.log()+math.log(2*math.pi)).sum(1)
                                vc=.5*(cal.square()+2*sd.log()+math.log(2*math.pi)).sum(1)
                                q=v-vc.mean() if op!="default" else summary(v-vc.mean())
                            elif name=="reference_stein_features":
                                # Standardized diagonal Gaussian score -z.
                                # Test functions sin(z), cos(z); divergence
                                # included exactly. Fitted-model residual,
                                # not a calibrated KSD or omnibus test.
                                def stein(v):return torch.cat(((v.cos()-v*v.sin()).mean(0),(-v.sin()-v*v.cos()).mean(0)))
                                u=stein(z);v=stein(cal)
                                q=u-v if op!="default" else flat([u.norm(),v.norm(),(u-v).norm(),(u-v).abs().max()])
                            elif name=="conditional_quantile_residual":
                                vals={}
                                for j in range(C):
                                    u=l[y==j];v=rl[ry==j]
                                    if len(u) and len(v)>=2:vals[j]=pit(u[:,None],v[:,None]).flatten()
                                if op!="default":q=vals
                                elif vals:
                                    u=torch.cat(list(vals.values()));q=flat([u.mean(),(u<.1).float().mean(),(u>.9).float().mean()])
                            elif name=="reference_conditioned_residual":
                                # Fit ridge loss regression on reference-fit
                                # rows, estimate bias on untouched reference-cal rows.
                                rf,_,rc,_=split_ref(rl[:,None],ry)
                                design=lambda v:torch.cat((torch.ones_like(v[:,:1]),((v-mu)/sd).clamp(-10,10)),1)
                                f=design(bf);pen=torch.eye(f.shape[1],device=f.device);pen[0,0]=1e-6
                                coef=torch.linalg.solve(f.T@f+pen,f.T@rf)
                                u=l-(design(a)@coef)[:,0];v=rc[:,0]-(design(bc)@coef)[:,0]
                                if conditional_distribution:q=class_centered_residuals(u,y,v,cy,C)
                                else:q=u-v.mean() if op!="default" else flat([u.mean()-v.mean(),u.std(unbiased=False),v.std(unbiased=False)])
        key=f"task_{k}"
        if conditional_distribution:
            for j in range(c.classes_per_task):
                put_distribution(put,key+f":class_{j}",group,(q or {}).get(j),op,ex.args)
        elif op!="default" and name in ("reference_conditioned_residual","reference_surprisal"):
            put_distribution(put,key,group,q,op,ex.args,cost=cost)
        elif op!="default" and name in ("standardized_predictive_residual","conditional_quantile_residual"):
            for j in range(c.classes_per_task):
                put_distribution(put,key+f":class_{j}",group,(q or {}).get(j),op,ex.args,pit=name=="conditional_quantile_residual")
        elif op!="default" and name=="class_prior_adjusted_prediction":
            for j in range(c.classes_per_task):
                u,v,sa,sb=(q or {}).get(j,(None,None,0,0))
                if op=="profile_l1":put(key+f":class_{j}:difference",group,c.classes_per_task,"comparison_profile",u-v if sa and sb else None,min(sa,sb))
                else:
                    put(key+f":class_{j}:local",group,c.classes_per_task,"tv",u,sa)
                    put(key+f":class_{j}:reference",group,c.classes_per_task,"tv",v,sb)
        elif op!="default" and name=="cross_layer_drift_amplification":
            for j in range(4):put(key+f":stage_{j+1}",group,32,"comparison_profile",q[j] if q is not None else None,n if q is not None else 0)
        elif op!="default" and name=="density_ratio_ess":
            if op in ("profile_l1","profile_slope"):put(key+":clipping",group,3,"comparison_profile",q,min(n,len(anchor[0])) if q is not None else 0)
            else:
                for j,tag in enumerate(("reference_logratio","local_logratio")):put_distribution(put,key+":"+tag,group,q[j] if q is not None else None,op,ex.args,cost=cost)
        elif op!="default" and name=="directional_reference_coverage":
            for j,tag in enumerate(("local_outside_reference","reference_outside_local")):put(key+":"+tag,group,3,"comparison_profile",q[0][j] if q is not None else None,q[1] if q is not None else 0)
        elif name=="composition_conditional_loss" and op in prob_ops:
            put(key+":class_mass",group,c.classes_per_task,"tv",q,n if q is not None else 0)
        elif op in conditional_scale_ops and name=="composition_conditional_loss":
            for j in range(c.classes_per_task):
                v,s=q[j] if q is not None else (None,0)
                put(f"task_{k}:class_{j}:conditional_loss",group,2,"comparison_location_scale",v,s)
        elif op!="default" and name=="composition_conditional_loss":
            for j,tag in enumerate(("composition","conditional","entry","exit")):
                put(f"task_{k}:{tag}",group,c.classes_per_task,"comparison_profile",q[j] if q is not None else None,n if q is not None else 0)
        elif op!="default" and name=="gradient_drift_factorization":
            for j,tag in enumerate(("feature_mean","residual_mean","interaction","cross_covariance")):
                put(f"task_{k}:{tag}",group,c.classes_per_task*(d+1),"comparison_profile",q[j] if q is not None else None,n if q is not None else 0)
        elif op!="default" and name=="activation_pattern_rarity":
            for j in range(8):put(f"task_{k}:pattern{j}",group,64,"tv",q[j] if q is not None else None,n if q is not None else 0)
        else:put(f"task_{k}",group,2 if op in ("higher_criticism","berk_jones") else size,metric,q,n if q is not None else 0)
