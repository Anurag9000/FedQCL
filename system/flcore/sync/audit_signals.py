"""A56–A95: bounded, typed pre-admission statistical probes.

Reference-dependent features use a frozen bootstrap encoder and common public
probes (seeded synthetic fallback only for streams without a public manifest).
Native derivative probes intentionally measure local model AND data differences.
No private examples, gradients per example, or private point clouds are sent.
All nonlinear descriptors are compared as descriptors unless a sufficient
statistic metric is explicitly used. See docs/STATISTICAL_AUDIT_V2.md.
"""
import copy, math, time
import torch
from torch import nn
import torch.nn.functional as F
from .signals import seed
from .tier_a_signals import replay_groups,replay_diagnostic,public_inputs
from .tier_a_reports import make_layout
from .expanded_signals import flat,quant,cov,project,native_head
from .extra_signals import features
from .expanded_registry import AUDIT_NAMES

def moments(x):
    return flat(x.mean(0),x.T@x/len(x))

def summary(x):
    return flat(x.mean(0),x.square().mean(0),quant(x))

def corr(x,y):
    x=x-x.mean();y=y-y.mean()
    return (x*y).sum()/(x.norm()*y.norm()).clamp_min(1e-12)

def ranks(x):
    # Average ranks, including ties, on the same observations.
    return ((x[:,None]>x[None,:]).float().sum(1)+.5*(x[:,None]==x[None,:]).float().sum(1))/len(x)

def entropy(p):
    p=p.float();p=p/p.sum().clamp_min(1e-12)
    return -(p*p.clamp_min(1e-12).log()).sum()

def discrete(z):
    # Three binary variables, fixed zero thresholds after explicitly stated
    # transformations in the caller. No independently shuffled pairings.
    code=(z.long()*(2**torch.arange(z.shape[1],device=z.device))).sum(dim=1)
    return torch.bincount(code,minlength=2**z.shape[1]).float()/len(z)

def info(z):
    h=lambda cols:entropy(discrete(z[:,cols]))
    h1,h2,h3=h([0]),h([1]),h([2]);h12,h13,h23=h([0,1]),h([0,2]),h([1,2]);h123=h([0,1,2])
    tc=h1+h2+h3-h123;dtc=h12+h13+h23-2*h123
    return flat(h1+h2-h12,h13+h23-h3-h123,tc,dtc,tc-dtc,tc+dtc)

def centered_kernel(x,rbf):
    d=torch.cdist(x,x)
    a=torch.exp(-d.square()/2) if rbf else d
    return a-a.mean(0)-a.mean(1,keepdim=True)+a.mean()

def reference(ex,c,k,x):
    manifest=getattr(ex.args,"dataset_manifest",None) or {}
    if manifest.get("public_probe_per_class"):
        rx=public_inputs(ex,c,k)
        ry=torch.arange(c.classes_per_task,device=rx.device).repeat_interleave(manifest["public_probe_per_class"])
    else:
        gen=torch.Generator().manual_seed(seed(ex.args.seed,"audit_reference",k))
        rx=torch.randn((max(16,2*c.classes_per_task),*x.shape[1:]),generator=gen).to(x)
        ry=torch.arange(len(rx),device=x.device)%c.classes_per_task
    return rx,ry

def model_fisher(des,p):
    # Exact expectation over model labels in the declared projected linear
    # head coordinate system, not the observed-label empirical outer product.
    h=torch.diag_embed(p)-p[:,:,None]*p[:,None,:]
    return torch.einsum("nij,nab->iajb",h,des[:,:,None]*des[:,None,:]).reshape(p.shape[1]*des.shape[1],-1)/len(des)

def virtual(model,train,k,evals,rates,cost):
    x,y=train
    v=copy.deepcopy(model).eval()
    params=[p for p in v.parameters() if p.requires_grad]
    loss=F.cross_entropy(v(x,k),y)
    gs=torch.autograd.grad(loss,params,allow_unused=True)
    cost["forward_examples"]+=len(x);cost["backward_examples"]+=len(x)
    with torch.no_grad():
        base=[F.cross_entropy(v(xx,kk),yy).item() for kk,(xx,yy) in evals]
        cost["forward_examples"]+=sum(len(xx) for _,(xx,_) in evals)
        out=[]
        originals=[p.detach().clone() for p in params]
        for rate in rates:
            for p,g in zip(params,gs):
                if g is not None:p.add_(g,alpha=-rate)
            out.append([a-F.cross_entropy(v(xx,kk),yy).item() for a,(kk,(xx,yy)) in zip(base,evals)])
            for p,original in zip(params,originals):p.copy_(original)
            cost["forward_examples"]+=sum(len(xx) for _,(xx,_) in evals)
    return out

def active_params(model,k):
    return [p for n,p in model.named_parameters() if p.requires_grad and (not n.startswith("heads.") or n.startswith(f"heads.{k}."))]

def projected_parameter_jacobian(model,x,k,cost):
    # Fixed sampled coordinates per parameter tensor, including BN and head.
    # An approximation, NOT an exact full-network dense Jacobian.
    params=active_params(model,k);out=model(x,k)[0];rows=[]
    for j in range(len(out)):
        gs=torch.autograd.grad(out[j],params,retain_graph=j+1<len(out))
        rows.append(torch.cat([g.detach().flatten()[torch.linspace(0,g.numel()-1,min(8,g.numel()),device=g.device).round().long()] for g in gs]))
    cost["forward_examples"]+=1;cost["backward_examples"]+=len(out)
    return out.detach(),torch.stack(rows)

def hvp_summary(model,x,y,k,cost,args):
    # One full-network Hessian-vector product along gradient plus a seeded
    # Rademacher trace/Frobenius probe. These are directional/spectral moments,
    # not a complete signed eigenspectrum.
    params=active_params(model,k);loss=F.cross_entropy(model(x,k),y)
    g=torch.autograd.grad(loss,params,create_graph=True)
    gen=torch.Generator().manual_seed(seed(args.seed,"hessian_rademacher",k))
    v=[(torch.randint(2,p.shape,generator=gen,dtype=torch.int8).to(p)*2-1) for p in params]
    hv=torch.autograd.grad(g,params,grad_outputs=v,retain_graph=True)
    gg=[a.detach() for a in g]
    hg=torch.autograd.grad(g,params,grad_outputs=gg,retain_graph=True)
    dot=lambda a,b:sum((u*w).sum() for u,w in zip(a,b))
    # Two-step Lanczos Ritz approximation from the same Rademacher probe.
    vn=dot(v,v).sqrt();q=[u/vn for u in v];hq=[u/vn for u in hv]
    alpha=dot(q,hq);res=[a-alpha*b for a,b in zip(hq,q)]
    beta=dot(res,res).sqrt()
    if beta.item()>1e-12:
        q2=[a/beta for a in res]
        hq2=torch.autograd.grad(g,params,grad_outputs=q2)
        alpha2=dot(q2,hq2);ritz=torch.linalg.eigvalsh(torch.stack((alpha,beta,beta,alpha2)).reshape(2,2))
        cost["backward_examples"]+=len(x)
    else:ritz=torch.stack((alpha,alpha))
    cost["forward_examples"]+=len(x);cost["backward_examples"]+=3*len(x)
    return flat(dot(v,hv),dot(hv,hv),dot(gg,hg)/dot(gg,gg).clamp_min(1e-12),dot(gg,gg),dot(hg,hg)/dot(gg,gg).clamp_min(1e-12),ritz)

def hvp_spectral_hist(model,x,y,k,cost,args):
    """Two deterministic Rademacher stochastic Lanczos quadrature probes,
    up to four Krylov steps. Signed log-bin mass with Ritz spectral weights.
    Not the full Hessian eigenspectrum; one local example only.
    """
    params=active_params(model,k);loss=F.cross_entropy(model(x,k),y)
    g=torch.autograd.grad(loss,params,create_graph=True)
    dot=lambda a,b:sum((u*v).sum() for u,v in zip(a,b))
    gen=torch.Generator().manual_seed(seed(args.seed,"hessian_slq",k))
    masses=[];spectral_values=[];spectral_weights=[]
    for _ in range(2):
        q=[(torch.randint(2,p.shape,generator=gen,dtype=torch.int8).to(p)*2-1) for p in params]
        norm=dot(q,q).sqrt();q=[v/norm for v in q]
        basis=[];diagonal=[];off=[]
        for j in range(4):
            basis.append(q)
            h=torch.autograd.grad(g,params,grad_outputs=q,retain_graph=True)
            cost["backward_examples"]+=len(x)
            alpha=dot(q,h);diagonal.append(alpha)
            residual=[v-alpha*u for v,u in zip(h,q)]
            if j:
                residual=[v-off[-1]*u for v,u in zip(residual,basis[-2])]
            # Full reorthogonalization on this short Krylov basis.
            for u in basis:
                beta=dot(u,residual);residual=[a-beta*b for a,b in zip(residual,u)]
            beta=dot(residual,residual).sqrt()
            if j==3 or float(beta)<=1e-9:break
            off.append(beta);q=[v/beta for v in residual]
        T=torch.diag(torch.stack(diagonal).double())
        if off:
            e=torch.stack(off).double();T=T+torch.diag(e,1)+torch.diag(e,-1)
        values,vectors=torch.linalg.eigh(T);weights=vectors[0].square()
        spectral_values.append(values);spectral_weights.append(weights/2)
        z=values.sign()*torch.log1p(values.abs())
        bins=torch.bucketize(z.contiguous(),z.new_tensor([-2.,-1.,-.25,0.,.25,1.,2.]))
        masses.append(z.new_zeros(8).scatter_add_(0,bins,weights))
    cost["forward_examples"]+=len(x);cost["backward_examples"]+=len(x)
    if getattr(args,"sync_comparison","default") in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile"):
        v=torch.cat(spectral_values);w=torch.cat(spectral_weights);ix=v.argsort();v=v[ix];w=w[ix];c=(w/w.sum()).cumsum(0)
        grid=torch.linspace(0,1,getattr(args,"sync_research_quantiles",21),device=v.device,dtype=v.dtype)
        return v[torch.searchsorted(c.contiguous(),grid).clamp_max(len(v)-1)]
    return torch.stack(masses).mean(0)

def extract(ex,c,data,t,r,version,kind):
    name=kind.removeprefix("tier_a_ext_")
    if name not in AUDIT_NAMES:raise ValueError(name)
    start=time.monotonic();args=ex.args
    cost={"observation_round":r,"forward_examples":0,"backward_examples":0,"seconds":0.,
          "replay_loss_by_task":{},"replay_loss_change_by_task":{}}
    model=copy.deepcopy(c.model).eval()
    groups=replay_groups(ex,c,t,r);current=ex._probe(c,data,t,r)
    if current is not None:groups[t]=current
    replay_diagnostic(ex,c,model,{k:None for k in c.task_memories if k<t and c.task_memories[k]},cost,t)
    anchor=ex.anchor if ex.anchor is not None and getattr(ex,"tier_a_anchor_ready",False) else None
    d=max(2,min(8,args.sync_sketch_dim));C=c.classes_per_task
    # Exact fixed layout, independent of missing class/task support.
    sizes={"model_data_decomposition":7,"raw_input":7*d+45,"conditional_raw_input":7*d+45,
           "pca_residual":7,"reference_knn":7,"joint_mmd":4*d,"loss_conditioned_gradient":2*d,
           "paired_error_disagreement":4*C,"bidirectional_transfer":2,"calibration_errors":15,
           "gradient_loss_tail":5,"model_fisher":C*d+C*d*C*d,"raw_spatial":30,
           "robust_shape":8*d,"energy_concentration":5,"neural_information":2,
           "hsic":3,"distance_correlation":3,"copula":64,"cross_cumulants":5,"higher_information":4,
           "reference_density":7,"density_ratio":5,"mixture_occupancy":C,"density_conditioned_loss":2,
           "output_covariance":C+C*C,"boundary_sensitivity":7,"internal_intervention":4,
           "hessian_spectrum":7,"jacobian_spectrum":5,"gauss_newton":5,"neural_tangent":17,
           "natural_gradient":4,"learning_rate_response":3,"neural_collapse":4,
           "precision_structure":d*d,"activation_graph":d+4,"temporal_dependence":6,
           "drift_path":5,"input_attribution":21}
    labels=range(C) if name=="conditional_raw_input" else range(3) if name in ("loss_conditioned_gradient","density_conditioned_loss") else range(5) if name=="internal_intervention" else (None,*range(C)) if name=="calibration_errors" else (None,)
    metric={"joint_mmd":"bounded_l2","paired_error_disagreement":"unit_l1","model_fisher":"covmom",
            "output_covariance":"covmom","copula":"tv","mixture_occupancy":"tv"}.get(name,"relative")
    from .comparators import kernel_embedding,marginal_row_layout,marginal_rows,use_hist,use_time,path_values,WINDOW
    row_width,row_metric=marginal_row_layout(args)
    def histogram_rows(x):return marginal_rows(x,row_width)
    native_hist=use_hist(args,name,("raw_input","conditional_raw_input","pca_residual","reference_knn","robust_shape","reference_density","boundary_sensitivity","input_attribution"))
    if native_hist:
        sizes[name]=row_width*(3 if name in ("raw_input","conditional_raw_input","input_attribution") else d if name=="robust_shape" else 1);metric=row_metric
    if name=="neural_tangent" and getattr(args,"sync_comparison","default") in ("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann","shrinkage_bures"):sizes[name]=16;metric="comparison_psd"
    op=getattr(args,"sync_comparison","default")
    from .comparison_registry import CHANNEL_QUANTILE_OPS, CONDITIONAL_HIST_OPS, HIST_MOMENT_PAIRS, LOSS_GRADIENT_HIST_OPS, PSD_DISTANCE_OPS,TWELFTH_AUDIT_PAIRS
    quantile_ops=("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile")
    calibration_profile=name=="calibration_errors" and op=="profile_l1"
    calibration_mass=name=="calibration_errors" and op in TWELFTH_AUDIT_PAIRS[65] and not calibration_profile
    density_typed=name=="density_conditioned_loss" and op in (*TWELFTH_AUDIT_PAIRS[80],*HIST_MOMENT_PAIRS[80],*CONDITIONAL_HIST_OPS,*PSD_DISTANCE_OPS,"kuiper")
    if name=="loss_conditioned_gradient":
        if op in TWELFTH_AUDIT_PAIRS[62]:metric="moments"
        if op in (*LOSS_GRADIENT_HIST_OPS,*CHANNEL_QUANTILE_OPS):
            sizes[name]=row_width*d;metric=row_metric
        if op=="affine_invariant":sizes[name]=d+d*d;metric="covmom"
    if calibration_mass:sizes[name]=4;metric="tv"
    if calibration_profile:
        labels=tuple((label,j) for label in (None,*range(C)) for j in range(4));sizes[name]=1;metric="comparison_profile"
    if density_typed:
        if op in quantile_ops:sizes[name]=getattr(args,"sync_research_quantiles",21);metric="comparison_quantile_grid"
        elif op in ("gaussian_kl","gaussian_jeffreys","gaussian_ot","standardized_rms",*PSD_DISTANCE_OPS):metric="moments"
        else:sizes[name]=8;metric="comparison_hist"
    if name in ("hessian_spectrum","jacobian_spectrum") and op!="default":
        if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile"):sizes[name]=getattr(args,"sync_research_quantiles",21);metric="comparison_quantile_grid"
        else:sizes[name]=8;metric="comparison_hist"
    if name=="precision_structure" and op in ("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann","shrinkage_bures"):metric="comparison_psd"
    if name=="gauss_newton" and op in ("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann","shrinkage_bures"):
        sizes[name]=C*C;metric="comparison_psd"
    if name=="activation_graph":
        op=getattr(args,"sync_comparison","default")
        if op=="graph_diffusion":sizes[name]=d*d;metric="comparison_graph_diffusion"
        elif op=="graph_heat_trace":sizes[name]=5;metric="comparison_heat_trace"
    if use_time(args):sizes[name]=3*WINDOW;metric="comparison_path"
    from .comparison_registry import RFF_MMD_OPS
    rff=name=="joint_mmd" and op in RFF_MMD_OPS
    if rff:sizes[name]=(12 if op in ("multiscale_mmd","conditional_mmd") else 4)*d;metric="comparison_rff"
    # Model Fisher uses a zero-mean + second-moment layout: covariance == Fisher.
    layout=[];values=[];total=0;observations=0
    def put(k,label,v,n):
        nonlocal total
        size=sizes[name]
        layout.append((f"task_{k}:{label}","current" if k==t else "past",size,metric))
        if n:
            z=flat(v)
            if len(z)!=size or not torch.isfinite(z).all():raise ValueError("invalid audit descriptor "+name)
            values.extend([float(n),*z.tolist()]);total+=n
        else:values.extend([0.]*(size+1))
    for k in range(t+1):
        pair=groups.get(k);result={}
        # A paired public response is available even when no private replay
        # was sampled for this task, provided the common probe shape is known.
        if pair is None and name not in ("paired_error_disagreement","neural_tangent"):
            for label in labels:put(k,label,None,0)
            continue
        if pair is None:
            if current is None:
                for label in labels:put(k,label,None,0)
                continue
            pair=current
        x,y=pair;x,y=x[:32],y[:32];n=len(x)
        cost.setdefault("estimator_observations",{})[str(k)]={"consumed_after_cap":n,"internal_cap":32}
        if not n:
            for label in labels:put(k,label,None,0)
            continue
        ref_names=("model_data_decomposition","pca_residual","reference_knn","reference_density","density_ratio","mixture_occupancy","density_conditioned_loss","paired_error_disagreement","neural_tangent")
        if name in ref_names:
            rx,ry=reference(ex,c,k,x)
        if name in ("raw_input","conditional_raw_input"):
            z=project(x.flatten(1),d,args,"raw_input")
            for label in labels:
                a=z if label is None else z[y==label]
                if len(a):
                    pixels=x if label is None else x[y==label]
                    pixels=pixels.permute(0,2,3,1).reshape(-1,3)
                    # Fixed 8-bin per-channel mass, plus actual channel
                    # location/dispersion/quantiles; images are normalized.
                    edges=pixels.new_tensor([-2.,-1.,-.5,0.,.5,1.,2.])
                    hist=F.one_hot(torch.bucketize(pixels.contiguous(),edges),8).float().mean(0)
                    result[label]=(histogram_rows(pixels) if native_hist else flat(summary(a),summary(pixels),hist),len(a))
        elif name=="raw_spatial":
            # CIFAR RGB, spatial gradients and frequency energy.
            u=x;f=torch.fft.rfft2(u).abs().square()
            dh=(u[:,:,1:,:]-u[:,:,:-1,:]).abs().mean((0,2,3)) if u.shape[-2]>1 else u.new_zeros(3)
            dw=(u[:,:,:,1:]-u[:,:,:,:-1]).abs().mean((0,2,3)) if u.shape[-1]>1 else u.new_zeros(3)
            pix=u.permute(0,2,3,1).reshape(-1,3)
            # Color covariance and local texture statistics;
            # 3 fixed thresholded texture occupancies per RGB channel.
            tex=torch.stack(((u>u.mean((2,3),keepdim=True)).float().mean((0,2,3)),
                 (u.abs()>1).float().mean((0,2,3)),(u.abs()<.1).float().mean((0,2,3))))
            result[None]=(flat(u.mean((0,2,3)),dh,dw,f.mean((0,2,3)),cov(pix),tex),n)
        elif name=="model_data_decomposition":
            if anchor is not None:
                with torch.no_grad():
                    a=F.cross_entropy(anchor(rx,k),ry);b=F.cross_entropy(anchor(x,k),y)
                    cc=F.cross_entropy(model(rx,k),ry);dd=F.cross_entropy(model(x,k),y)
                result[None]=(flat(a,b,cc,dd,b-a,cc-a,dd-cc-b+a),n)
                cost["forward_examples"]+=2*(n+len(rx))
        elif name=="paired_error_disagreement":
            ix=torch.cat([j[torch.linspace(0,len(j)-1,4,device=x.device).round().long()]
                          for label in range(C) for j in [(ry==label).nonzero().flatten()]])
            with torch.no_grad():q=(model(rx[ix],k).argmax(1)==ry[ix]).float()
            result[None]=(q,len(ix.unique()));cost["forward_examples"]+=len(ix)
        elif name in ("bidirectional_transfer","learning_rate_response"):
            if n>=2:
                s=n//2;train=(x[:s],y[:s]);test=(x[s:],y[s:])
                if name=="learning_rate_response":
                    q=virtual(model,train,k,[(k,test)],[.001,.005,.01],cost)
                    result[None]=(flat(q),len(test[0]))
                elif k==t:
                    q=virtual(model,train,k,[(k,test)],[.005],cost)[0][0]
                    result[None]=(flat(q,q),len(test[0]))
                elif current is not None and len(current[0])>=2:
                    u,v=current;u,v=u[:16],v[:16];j=len(u)//2
                    a=virtual(model,(u[:j],v[:j]),t,[(k,test)],[.005],cost)[0][0]
                    b=virtual(model,train,k,[(t,(u[j:],v[j:]))],[.005],cost)[0][0]
                    result[None]=(flat(a,b),min(len(test[0]),len(u)-j))
        elif name=="hessian_spectrum":
            cost["estimator_observations"][str(k)].update(primary_observations=1,primary_internal_cap=1)
            result[None]=((hvp_spectral_hist(model,x[:1],y[:1],k,cost,args) if metric in ("comparison_hist","comparison_quantile_grid") else hvp_summary(model,x[:1],y[:1],k,cost,args)),1)
        elif name in ("gauss_newton","neural_tangent"):
            if name=="gauss_newton":
                logits,j=projected_parameter_jacobian(model,x[:1],k,cost)
                p=logits.softmax(0);h=torch.diag(p)-p[:,None]*p[None,:]
                # Nonzero spectrum of J^T H J via output-space factorization.
                e,u=torch.linalg.eigh(h);sq=(u*e.clamp_min(0).sqrt())@u.T
                G=sq@(j@j.T)@sq
                e=torch.linalg.eigvalsh(G).clamp_min(0)
                result[None]=(flat(G) if metric=="comparison_psd" else flat(e.sum(),e.max(),e.square().sum(),(e>1e-7).sum(),e.sum()/e.max().clamp_min(1e-12)),1)
            else:
                ix=torch.linspace(0,len(rx)-1,4,device=x.device).round().long();js=[]
                for i in ix:
                    params=active_params(model,k);out=model(rx[i:i+1],k)[0,ry[i]]
                    gs=torch.autograd.grad(out,params)
                    js.append(torch.cat([g.detach().flatten()[torch.linspace(0,g.numel()-1,min(8,g.numel()),device=g.device).round().long()] for g in gs]))
                    cost["forward_examples"]+=1;cost["backward_examples"]+=1
                j=torch.stack(js);g=j@j.T
                result[None]=(flat(g) if metric=="comparison_psd" else flat(g/g.norm().clamp_min(1e-12),g.trace()),4)
        elif name in ("boundary_sensitivity","jacobian_spectrum","input_attribution"):
            xx=x[:2].detach().requires_grad_(True);yy=y[:2];m=len(xx)
            cost["estimator_observations"][str(k)].update(primary_observations=m,primary_internal_cap=2)
            logits=model(xx,k);cost["forward_examples"]+=m
            if name=="boundary_sensitivity":
                alt=logits.detach().clone();alt.scatter_(1,yy[:,None],-torch.inf)
                margin=logits.gather(1,yy[:,None])[:,0]-logits.gather(1,alt.argmax(1)[:,None])[:,0]
                grad=torch.autograd.grad(margin.sum(),xx)[0].flatten(1).norm(dim=1)
                dist=margin/grad.clamp_min(1e-8)
                result[None]=(histogram_rows(dist[:,None]) if native_hist else summary(dist),m);cost["backward_examples"]+=m
            elif name=="jacobian_spectrum":
                j=torch.stack([torch.autograd.grad(logits[:,i].sum(),xx,retain_graph=i+1<C)[0].flatten(1) for i in range(C)],1)
                s=torch.linalg.svdvals(j);e=s.square();mass=e.sum(1)
                if metric=="comparison_hist":result[None]=(histogram_rows(s.reshape(-1,1)),m)
                elif metric=="comparison_quantile_grid":result[None]=(torch.quantile(s.flatten(),torch.linspace(0,1,getattr(args,"sync_research_quantiles",21),device=s.device)),m)
                else:result[None]=(flat(mass.mean(),s[:,0].mean(),s.sum(1).mean(),(mass/e[:,0].clamp_min(1e-12)).mean(),(s[:,0]/s[:,-1].clamp_min(1e-8)).mean()),m)
                cost["backward_examples"]+=m*C
            else:
                acc=torch.zeros_like(xx)
                for alpha in (.125,.375,.625,.875):
                    u=(xx.detach()*alpha).requires_grad_(True)
                    g=torch.autograd.grad(model(u,k).gather(1,yy[:,None]).sum(),u)[0];acc+=g
                q=(xx.detach()*acc/4).permute(0,2,3,1).reshape(-1,3)
                result[None]=(histogram_rows(q) if native_hist else summary(q),m);cost["forward_examples"]+=4*m;cost["backward_examples"]+=4*m
        elif name=="internal_intervention":
            # Channel/branch ablation on copied model, one layer at a time.
            with torch.no_grad():
                p=model(x,k);loss=F.cross_entropy(p,y)
                mods=[model.bn1,model.layer1[-1].bn2,model.layer2[-1].bn2,model.layer3[-1].bn2,model.layer4[-1].bn2]
                cost["forward_examples"]+=n
                for i,mod in enumerate(mods):
                    def mask(m,a,z):
                        v=z.clone();v[:,::4]=0;return v
                    hook=mod.register_forward_hook(mask)
                    try:q=model(x,k)
                    finally:hook.remove()
                    result[i]=(flat(F.cross_entropy(q,y)-loss,(q-p).square().mean(),(q.argmax(1)!=p.argmax(1)).float().mean(),(q.softmax(1)-p.softmax(1)).abs().mean()),n)
                    cost["forward_examples"]+=n
        else:
            h,logits,p,res,des,g,loss=native_head(model,x,y,k,c.batch_size,args,d);cost["forward_examples"]+=n
            z=project(h,d,args,"audit_features")
            if name in ref_names and anchor is not None:
                z=project(features(anchor,x,c.batch_size),d,args,"audit_frozen")
                rz=project(features(anchor,rx,c.batch_size),d,args,"audit_frozen")
                cost["forward_examples"]+=n+len(rx)
            elif name in ref_names:
                for label in labels:put(k,label,None,0)
                continue
            gn=g.norm(dim=1);an=z.norm(dim=1)
            if name=="pca_residual":
                mu=rz.mean(0);_,_,vh=torch.linalg.svd(rz-mu,full_matrices=False)
                basis=vh[:min(3,len(vh),max(1,d-1))];u=z-mu;err=(u-(u@basis.T)@basis).norm(dim=1)
                result[None]=(histogram_rows(err[:,None]) if native_hist else summary(err),n)
            elif name=="reference_knn":
                dist=torch.cdist(z,rz).topk(min(3,len(rz)),largest=False).values.mean(1)
                result[None]=(histogram_rows(dist[:,None]) if native_hist else summary(dist),n)
            elif name=="joint_mmd":
                joint=torch.cat((z,g,loss[:,None]),1)
                gen=torch.Generator().manual_seed(seed(args.seed,"joint_rff",d))
                w=torch.randn((joint.shape[1],4*d),generator=gen).to(joint)
                b=torch.rand(4*d,generator=gen).to(joint)*2*math.pi
                result[None]=(kernel_embedding(joint,seed(args.seed,"multi_joint",d),"joint",4*d,op) if rff else math.sqrt(2/(4*d))*torch.cos(joint@w+b).mean(0),n)
            elif name=="loss_conditioned_gradient":
                b=torch.bucketize(loss.contiguous(),loss.new_tensor([.5,1.5]))
                for label in labels:
                    a=g[b==label]
                    if not len(a):continue
                    if metric in ("comparison_hist","comparison_quantile_rows"):descriptor=histogram_rows(a)
                    elif metric=="covmom":descriptor=flat(a.mean(0),a.T@a/len(a))
                    else:descriptor=flat(a.mean(0),a.square().mean(0))
                    result[label]=(descriptor,len(a))
            elif name=="calibration_errors":
                for label in labels:
                    cls,j=label if calibration_profile else (label,None)
                    mask=torch.ones_like(y,dtype=torch.bool) if cls is None else y==cls
                    if not mask.any():continue
                    prob=p[mask];truth=y[mask];conf,pred=prob.max(1);ok=(pred==truth).float()
                    bins=torch.bucketize(conf,conf.new_tensor([.25,.5,.75]));vals=[]
                    if calibration_profile:
                        m=bins==j
                        if m.any():result[label]=((conf[m]-ok[m]).mean().reshape(1),int(m.sum()))
                    elif calibration_mass:result[label]=(torch.bincount(bins,minlength=4).float()/len(conf),len(conf))
                    else:
                        for i in range(4):
                            m=bins==i;vals.extend([m.float().mean(),(conf*m).mean(),(ok*m).mean()])
                        result[label]=(flat(vals,(prob-F.one_hot(truth,C)).square().sum(1).mean(),loss[mask].mean(),(1-ok).mean()),int(mask.sum()))
            elif name=="gradient_loss_tail":
                a=ranks(gn);b=ranks(loss);top=a>=.75;other=b>=.75
                result[None]=(flat(corr(a,b),(top&other).float().mean(),(top&other).sum()/top.sum().clamp_min(1),((a<=.25)&(b<=.25)).float().mean(),(gn*loss).mean()),n)
            elif name=="model_fisher":
                f=model_fisher(des,p);result[None]=(flat(torch.zeros(C*d),f),n)
            elif name=="robust_shape":
                med=z.median(0).values;mad=(z-med).abs().median(0).values
                q=torch.quantile(z,z.new_tensor([.1,.25,.5,.75,.9]),dim=0)
                sd=z.std(0,unbiased=False).clamp_min(1e-8);u=(z-z.mean(0))/sd
                result[None]=(histogram_rows(z) if native_hist else flat(med,mad,q[3]-q[1],q[0],q[4],u.pow(3).mean(0),u.pow(4).mean(0)-3,(q[3]+q[1]-2*q[2])/(q[3]-q[1]).clamp_min(1e-8)),n)
            elif name=="energy_concentration":
                a=h.square();w=a/a.sum(1,keepdim=True).clamp_min(1e-12);hhi=w.square().sum(1)
                sort=w.sort(1).values;idx=torch.arange(1,w.shape[1]+1,device=w.device)
                gini=(2*(sort*idx).sum(1)/w.shape[1]-(w.shape[1]+1)/w.shape[1]).clamp(0,1)
                result[None]=(flat(hhi.mean(),torch.where(hhi>0,1/hhi.clamp_min(1e-12),hhi).mean(),gini.mean(),w.topk(max(1,w.shape[1]//4),dim=1).values.sum(1).mean(),a.sum(1).mean()),n)
            elif name in ("neural_information","higher_information"):
                bits=torch.stack((z[:,0]>0,g[:,0]>0,loss>1),1);q=info(bits)
                result[None]=(q[:2] if name=="neural_information" else q[2:],n)
            elif name in ("hsic","distance_correlation"):
                inputs=(z,g,loss[:,None]);ks=[centered_kernel(a,name=="hsic") for a in inputs];q=[]
                for a,b in ((0,1),(0,2),(1,2)):
                    v=(ks[a]*ks[b]).sum()
                    if op=="distance_covariance_profile":q.append((v/(n*n)).clamp_min(0).sqrt())
                    else:q.append(v/max(1,(n-1)**2) if name=="hsic" else (v/(ks[a].norm()*ks[b].norm()).clamp_min(1e-12)).clamp(0,1).sqrt())
                result[None]=(flat(q),n)
            elif name=="copula":
                u=torch.stack((ranks(an),ranks(gn),ranks(loss)),1)
                b=(u*4).long().clamp(0,3)
                idx=b[:,0]+4*b[:,1]+16*b[:,2]
                result[None]=(torch.bincount(idx,minlength=64).float()/n,n)
            elif name=="cross_cumulants":
                a=an-an.mean();b=gn-gn.mean();cc=loss-loss.mean()
                result[None]=(flat((a*b*cc).mean(),(a*a*b).mean(),(a*b*b).mean(),(b*cc*cc).mean(),(a*a*b*b).mean()-a.square().mean()*b.square().mean()-2*(a*b).mean().square()),n)
            elif name=="reference_density":
                mu=rz.mean(0);var=rz.var(0,unbiased=False).clamp_min(1e-5)
                nll=.5*((z-mu).square()/var+var.log()+math.log(2*math.pi)).sum(1)
                result[None]=(histogram_rows(nll[:,None]) if native_hist else summary(nll),n)
            elif name=="density_ratio":
                # Held-out balanced domain classifier; fixed L2 ridge, no tuning
                # on the held-out rows. Logit estimates equal-prior log ratio.
                m=min(n,len(rz))//2
                if m:
                    a=torch.cat((rz[:m],z[:m]));mu=a.mean(0);sd=a.std(0,unbiased=False).clamp_min(1e-5)
                    a=(a-mu)/sd;yy=torch.cat((a.new_zeros(m),a.new_ones(m)));a=torch.cat((a,a.new_ones(len(a),1)),1);w=a.new_zeros(a.shape[1])
                    for _ in range(25):w-=.1*(a.T@(torch.sigmoid(a@w)-yy)/len(a)+.01*w)
                    b=torch.cat((rz[m:2*m],z[m:2*m]));b=(b-mu)/sd;b=torch.cat((b,b.new_ones(len(b),1)),1);l=b@w
                    truth=torch.cat((l.new_zeros(m),l.new_ones(m)))
                    auc=((l[m:,None]>l[None,:m]).float()+.5*(l[m:,None]==l[None,:m]).float()).mean()
                    result[None]=(flat(((l>0)==truth.bool()).float().mean(),auc,F.binary_cross_entropy_with_logits(l,truth),l[m:].mean(),l[m:].var(unbiased=False)),m)
            elif name in ("mixture_occupancy","density_conditioned_loss"):
                centers=torch.stack([rz[ry==i].mean(0) for i in range(C)])
                if name=="mixture_occupancy":result[None]=(torch.bincount(torch.cdist(z,centers).argmin(1),minlength=C).float()/n,n)
                else:
                    rd=torch.cdist(rz,centers).min(1).values;cut=torch.quantile(rd,rd.new_tensor([1/3,2/3]))
                    b=torch.bucketize(torch.cdist(z,centers).min(1).values,cut)
                    for label in labels:
                        a=loss[b==label]
                        if len(a):
                            q=torch.quantile(a,torch.linspace(0,1,sizes[name],device=a.device)) if metric=="comparison_quantile_grid" else histogram_rows(a[:,None]) if metric=="comparison_hist" else flat(a.mean(),a.square().mean())
                            result[label]=(q,len(a))
            elif name=="output_covariance":
                result[None]=(moments(logits-logits.mean(1,keepdim=True)),n)
            elif name=="natural_gradient":
                f=model_fisher(des,p);v=(res[:,:,None]*des[:,None,:]).mean(0).flatten()
                e,u=torch.linalg.eigh(f);e=e.clamp_min(0);q=u@((u.T@v)/(e+.01))
                result[None]=(flat((v*q).sum(),q.norm(),v.norm(),(v*q).sum()/(v.norm()*q.norm()).clamp_min(1e-12)),n)
            elif name=="neural_collapse":
                present=[i for i in range(C) if (y==i).any()]
                centers=torch.stack([h[y==i].mean(0) for i in present])
                mu=centers.mean(0);within=torch.stack([(h[y==i]-centers[j]).square().sum(1).mean() for j,i in enumerate(present)]).mean()
                between=(centers-mu).square().sum(1).mean()
                align=F.cosine_similarity(centers-mu,model.heads[k].weight.detach()[present],dim=1).mean()
                result[None]=(flat(within,between,between/(within+1e-8),align),n)
            elif name=="precision_structure":
                a=cov(z);a=a+.1*torch.eye(d,device=z.device)
                inv=torch.linalg.inv(a)
                if metric=="comparison_psd":result[None]=(inv,n)
                else:
                    pc=-inv/(inv.diag()[:,None]*inv.diag()[None,:]).sqrt()
                    pc.fill_diagonal_(1);result[None]=(pc,n)
            elif name=="activation_graph":
                a=cov(z);s=a.diag().clamp_min(1e-8).sqrt();w=(a/(s[:,None]*s[None,:])).abs();w.fill_diagonal_(0)
                degree=w.sum(1);lap=torch.diag(degree)-w;e=torch.linalg.eigvalsh(lap).clamp_min(0)
                if metric=="comparison_graph_diffusion":result[None]=(torch.linalg.matrix_exp(-lap).flatten(),n)
                elif metric=="comparison_heat_trace":
                    from .research_advanced import heat_trace
                    result[None]=(heat_trace(e),n)
                else:result[None]=(flat(e,degree.mean(),degree.var(unbiased=False),w.mean(),torch.trace(w@w@w)/6),n)
            elif name in ("temporal_dependence","drift_path"):
                # Checkpointable, observed-round-only history; no future inputs.
                hist=c.signal_history.setdefault(f"audit:{name}:{k}",[])
                q=flat(an.mean(),gn.mean(),loss.mean())
                if not hist or hist[-1][0]!=r:hist.append((r,q.tolist()))
                hist[:]=hist[-max(WINDOW,getattr(args,"sync_history",5)):]
                if use_time(args):
                    v=path_values(hist,r)
                    if v is not None:result[None]=(v,WINDOW)
                    for label in labels:
                        vv,nn=result.get(label,(None,0));put(k,label,vv,nn)
                    observations+=WINDOW if v is not None else 0
                    continue
                if len(hist)>=3:
                    u=torch.tensor([v for _,v in hist]);tt=torch.tensor([rr for rr,_ in hist])
                    delta=u[1:]-u[:-1];dt=(tt[1:]-tt[:-1]).clamp_min(1);steps=delta.norm(dim=1)/dt
                    if name=="temporal_dependence":
                        q=flat(*[corr(u[1:,j],u[:-1,j]) for j in range(3)],delta.square().mean(0))
                    else:
                        path=delta.norm(dim=1).sum();net=(u[-1]-u[0]).norm()
                        q=flat(path,net,net/path.clamp_min(1e-12),steps.var(unbiased=False),torch.cdist(u[-1:],u[:-1]).min())
                    result[None]=(q,n)
            else:raise ValueError(name)
        observations+=sum(v[1] for v in result.values()) if name in ("conditional_raw_input","loss_conditioned_gradient","density_conditioned_loss") else max((v[1] for v in result.values()),default=0)
        for label in labels:
            v,count=result.get(label,(None,0));put(k,label,v,count)
    cost["seconds"]=time.monotonic()-start
    if not total:return None,cost
    # Distinct sampled examples rather than the repeated support of every block.
    sample_count=observations
    return ex._vector(c,t,r,version,kind,make_layout(layout,f"audit_v2:{name}:{args.seed}:{d}"),values,max(1,sample_count),"tier_a"),cost
