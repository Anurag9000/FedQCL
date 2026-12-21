"""A34–A55: layer-resolved observables for the actual ResNet18 graph.

Fixed coordinate sampling is deterministic, not data-dependent. Private
tensors are reduced locally. Backward probes use at most eight examples per
task; all conv/BN layers and eight residual blocks are instrumented. No
optimizer step, running-stat update or model mutation is performed.
"""
import copy, math, time
import torch
from torch import nn
import torch.nn.functional as F
from .signals import seed
from .tier_a_signals import replay_groups,replay_diagnostic,public_inputs
from .tier_a_reports import make_layout
from .expanded_signals import flat,quant,cov
from .expanded_registry import LAYER_NAMES

ENHANCED=("preactivation","batchnorm_shift","residual_paths","coactivation","robust_quantiles",
          "activation_gram","gradient_covariance","fisher_structure","anchor_similarity")
PARAM=("layer_parameter_gradients","gradient_weight","gradient_sparsity","gradient_covariance","fisher_structure")
ERROR=("layer_error","preactivation_joint","gradient_propagation","gradient_activation","input_sensitivity")

def index(n,d,device):
    return torch.linspace(0,n-1,min(n,d),device=device).round().long()

def channels(x,d):
    return x.index_select(1,index(x.shape[1],d,x.device))

def rows(x,d):
    # Keep spatial positions and actual channel coordinates separate.
    return channels(x,d).flatten(2).transpose(1,2).reshape(-1,min(x.shape[1],d))

def summary(z):
    return flat(z.mean(0),z.square().mean(0),quant(z))

def gram(z,center=False):
    if center:z=z-z.mean(0)
    return z.T@z/max(1,len(z))

def norms(x):
    return x.flatten(1).norm(dim=1)

def gram_pair(x,y):
    a=x-x.mean(0);b=y-y.mean(0)
    aa=a@a.T;bb=b@b.T
    den=aa.norm()*bb.norm()
    return ((aa*bb).sum()/den).clamp(0,1) if den>0 else None

def trace(model,x,k):
    """Forward hooks expose conv/BN and block tensors without replacing forward."""
    out={};inp={};handles=[]
    for name,m in model.named_modules():
        if isinstance(m,(nn.Conv2d,nn.BatchNorm2d,nn.AdaptiveAvgPool2d)) or (hasattr(m,"conv1") and hasattr(m,"bn2") and hasattr(m,"downsample")):
            def hook(mod,args,y,name=name):
                inp[name]=args[0];out[name]=y
            handles.append(m.register_forward_hook(hook))
    try:logits=model(x,k)
    finally:
        for h in handles:h.remove()
    return logits,inp,out

def relu_nodes(model,inp,out):
    nodes={"bn1":out["bn1"]}
    for name,m in model.named_modules():
        if hasattr(m,"downsample") and hasattr(m,"bn2"):
            nodes[name+".bn1"]=out[name+".bn1"]
            skip=inp[name] if m.downsample is None else out[name+".downsample.1"]
            nodes[name+".sum"]=out[name+".bn2"]+skip
    return nodes

def synapses(m,x,d):
    # Exact contributions to selected convolution output coordinates.
    # At most four fixed spatial positions and d filters per observation.
    u=F.unfold(x,m.kernel_size,dilation=m.dilation,padding=m.padding,stride=m.stride)
    u=u.index_select(2,index(u.shape[2],4,u.device))
    w=m.weight.detach().flatten(1).index_select(0,index(m.out_channels,d,u.device))
    # n, sampled filter, incoming synapse, spatial position
    return u[:,None,:,:]*w[None,:,:,None]

def extract(ex,c,data,t,r,version,kind):
    name=kind.removeprefix("tier_a_ext_")
    if name not in (*LAYER_NAMES,*ENHANCED):raise ValueError(name)
    start=time.monotonic()
    cost={"observation_round":r,"forward_examples":0,"backward_examples":0,"seconds":0.,
          "replay_loss_by_task":{},"replay_loss_change_by_task":{}}
    model=copy.deepcopy(c.model).eval()
    replay_diagnostic(ex,c,model,{k:None for k in c.task_memories if k<t and c.task_memories[k]},cost,t)
    groups=replay_groups(ex,c,t,r);current=ex._probe(c,data,t,r)
    if current is not None:groups[t]=current
    d=max(2,min(8,ex.args.sync_sketch_dim)); C=c.classes_per_task
    conv={n:m for n,m in model.named_modules() if isinstance(m,nn.Conv2d)}
    bn={n:m for n,m in model.named_modules() if isinstance(m,nn.BatchNorm2d)}
    blocks={n:m for n,m in model.named_modules() if hasattr(m,"downsample") and hasattr(m,"bn2")}
    relus={"bn1":min(model.bn1.num_features,d)}
    for n,m in blocks.items():
        relus[n+".bn1"]=min(m.bn1.num_features,d);relus[n+".sum"]=min(m.bn2.num_features,d)
    layerdims={n:min(m.out_channels,d) for n,m in conv.items()}
    bndims={n:min(m.num_features,d) for n,m in bn.items()}
    from .comparators import marginal_row_layout,marginal_rows,use_hist
    row_width,row_metric=marginal_row_layout(ex.args)
    def histogram_rows(x):return marginal_rows(x,row_width)
    native_hist=use_hist(ex.args,name,("preactivation","conditional_preactivation","neuron_divergence","robust_quantiles","layer_error","synaptic_contributions","gradient_activation","layer_parameter_gradients","gradient_weight","spatial_features","input_sensitivity"))
    psd_view=getattr(ex.args,"sync_comparison","default") in ("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann","shrinkage_bures")
    op=getattr(ex.args,"sync_comparison","default")
    from .comparison_registry import PROBABILITY,CHI_OPERATORS,INFORMATION_OPERATORS
    grid_view=op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile")
    grid_width=getattr(ex.args,"sync_research_quantiles",21)
    spectrum_mass=name=="activation_spectrum" and op in (*PROBABILITY,*CHI_OPERATORS,*INFORMATION_OPERATORS)
    spectrum_grid=name=="activation_spectrum" and grid_view
    robust_grid=name=="robust_quantiles" and grid_view
    # A stable block schema is constructed independently of sample availability.
    spec=[]
    def add(n,size,metric="relative"):spec.append((n,size,metric))
    parameters=dict(model.named_parameters())
    if name in PARAM:
        for n,m in parameters.items():
            p=min(4*d,m.numel())
            add(n, p+p*p if name=="gradient_covariance" else p*p if name=="fisher_structure" else (row_width if native_hist else 7)*p if name in ("layer_parameter_gradients","gradient_weight") else 5,"covmom" if name=="gradient_covariance" else "comparison_psd" if name=="fisher_structure" and psd_view else row_metric if native_hist else "relative")
    elif name in ("layer_error","preactivation_joint","gradient_activation","gradient_propagation"):
        for n,p in relus.items():add(n,(row_width if native_hist else 7)*p if name=="layer_error" else 3*p+9*p*p if name=="preactivation_joint" else (row_width if native_hist else 7)*p if name=="gradient_activation" else 4,"covmom" if name=="preactivation_joint" else row_metric if native_hist else "relative")
    elif name in ("synaptic_contributions","synaptic_utilization"):
        for n,p in layerdims.items():add(n,(row_width if native_hist else 7)*p if name=="synaptic_contributions" else 4*p,row_metric if native_hist else "relative")
    elif name in ("preactivation","conditional_preactivation","relu_boundaries","neuron_divergence","coactivation","activation_patterns","robust_quantiles","activation_spectrum","spatial_features","spatial_gram","spatial_frequency","activation_gram"):
        nodes={**layerdims,**relus} if name in ("preactivation","conditional_preactivation","neuron_divergence") else relus
        for n,p in nodes.items():
            for label in range(C) if name in ("conditional_preactivation","activation_gram") else (None,):
                size={"preactivation":9*p,"conditional_preactivation":9*p,"relu_boundaries":4*p,
                      "neuron_divergence":8*p,"coactivation":p+p*p,"activation_patterns":2**p,
                      "robust_quantiles":5*p,"activation_spectrum":p+3,"spatial_features":4*p,
                      "spatial_gram":p*p,"spatial_frequency":5*p,"activation_gram":p+p*p}[name]
                if robust_grid:
                    for j in range(p):add(n+f":quantile_{j}",grid_width,"comparison_quantile_grid")
                    continue
                if spectrum_mass:add(n,p,"tv");continue
                if spectrum_grid:add(n,grid_width,"comparison_quantile_grid");continue
                if native_hist:size=row_width*p
                if psd_view and name=="coactivation":size=p*p
                add(n if label is None else f"{n}:class{label}",size,row_metric if native_hist else "tv" if name in ("neuron_divergence","activation_patterns") else "covmom" if name=="activation_gram" else "comparison_psd" if psd_view and name in ("coactivation","spatial_gram") else "relative")
    elif name in ("batchnorm_shift","normalization_transform"):
        for n,p in bndims.items():add(n,4*p if name=="batchnorm_shift" else 6*p)
    elif name=="residual_paths":
        for n in blocks:add(n,5)
    elif name in ("cross_layer_transform","cross_layer_similarity"):
        for a,b in zip(relus,list(relus)[1:]):add(a+"->"+b,3 if name=="cross_layer_transform" else 1)
    elif name=="pooling_response":add("avgpool",4*min(model.layer4[-1].bn2.num_features,d))
    elif name=="input_sensitivity":add("input",(2*row_width if native_hist else 14)*min(model.conv1.in_channels,d),row_metric if native_hist else "relative")
    elif name=="anchor_similarity":
        for n in relus:add(n,16*16,"cka");add(n+":geometry",10)
    else:raise ValueError(name)
    layout=[];values=[];support_total=0
    def put(k,n,size,metric,v,count):
        nonlocal support_total
        layout.append((f"task_{k}:{n}","current" if k==t else "past",size,metric))
        if count:
            v=torch.as_tensor(v).detach().cpu().flatten()
            if len(v)!=size or not torch.isfinite(v).all():raise ValueError("invalid layer descriptor "+name+":"+n)
            values.extend([float(count),*v.tolist()]);support_total+=count
        else:values.extend([0.]*(size+1))
    for k in range(t+1):
        pair=groups.get(k); result={}
        if name=="anchor_similarity":
            if (getattr(ex.args,"dataset_manifest",None) or {}).get("public_probe_per_class"):
                x=public_inputs(ex,c,k)
            elif current is not None:
                gen=torch.Generator().manual_seed(seed(ex.args.seed,"layer_public",k))
                x=torch.randn((16,*current[0].shape[1:]),generator=gen).to(c.device)
            else:x=None
            if x is not None and len(x):
                x=x[torch.linspace(0,len(x)-1,16,device=x.device).round().long()]
                with torch.no_grad():
                    _,ii,oo=trace(model,x,k);nnn=relu_nodes(model,ii,oo)
                    anchor=None
                    if ex.anchor is not None and getattr(ex,"tier_a_anchor_ready",False):
                        _,ai,ao=trace(ex.anchor,x,k);anchor=relu_nodes(ex.anchor,ai,ao);cost["forward_examples"]+=len(x)
                    for n,z in nnn.items():
                        z=z.relu().mean((2,3)).cpu();zz=z-z.mean(0);g=zz@zz.T
                        if g.norm()>0:result[n]=(g/g.norm(),len(x))
                        if anchor is not None:
                            from .representation import measures
                            q=measures(z.numpy(),anchor[n].relu().mean((2,3)).cpu().numpy(),rank=4)
                            if q is not None:result[n+":geometry"]=(q,len(x))
                cost["forward_examples"]+=len(x)
        elif pair is not None:
            x,y=pair
            # Deterministic bounded private probe. Current and replay support
            # are counted using actual examples, not spatial pseudo-replicates.
            limit=8 if name in (*PARAM,*ERROR) else 32
            x,y=x[:limit],y[:limit]
            nobs=len(x)
            cost.setdefault("estimator_observations",{})[str(k)]={"consumed_after_cap":nobs,"internal_cap":limit}
            if name in ("activation_gram","robust_quantiles"):
                if ex.anchor is None or not getattr(ex,"tier_a_anchor_ready",False):nobs=0
                active=ex.anchor
            else:active=model
            if nobs==1 and name=="gradient_covariance":nobs=0
            if nobs and name in PARAM:
                active_parameters={n:m for n,m in parameters.items() if m.requires_grad and (not n.startswith("heads.") or n.startswith(f"heads.{k}."))}
                samples={n:[] for n in active_parameters}
                for xx,yy in zip(x,y):
                    loss=F.cross_entropy(model(xx[None],k),yy[None])
                    gradients=torch.autograd.grad(loss,list(active_parameters.values()))
                    for (n,m),g in zip(active_parameters.items(),gradients):
                        if name=="gradient_weight":g=g*m.detach()
                        v=g.detach().flatten();samples[n].append(v[index(len(v),4*d,v.device)].cpu())
                    cost["forward_examples"]+=1;cost["backward_examples"]+=1
                for n,vs in samples.items():
                    z=torch.stack(vs);p=z.shape[1]
                    if name=="gradient_covariance":
                        q=flat(z.mean(0),gram(z))
                    elif name=="fisher_structure":q=gram(z)
                    elif name=="gradient_sparsity":
                        v=z.abs();mass=v.sum(1);top=v.topk(max(1,p//4),dim=1).values.sum(1)
                        q=flat((v<1e-8).float().mean(),v.mean(),v.square().mean(),(top/mass.clamp_min(1e-12)).mean(),torch.where(v.norm(dim=1)>0,(math.sqrt(p)-mass/v.norm(dim=1).clamp_min(1e-12))/max(math.sqrt(p)-1,1e-12),torch.zeros_like(mass)).mean())
                    else:q=histogram_rows(z) if native_hist else summary(z)
                    result[n]=(q,nobs)
            elif nobs:
                x=x.detach().requires_grad_(name in ERROR)
                with torch.set_grad_enabled(name in ERROR):
                    logits,ii,oo=trace(active,x,k);nodes=relu_nodes(active,ii,oo)
                    cost["forward_examples"]+=nobs
                    errors={}
                    if name in ERROR:
                        loss=F.cross_entropy(logits,y,reduction="sum")
                        if name=="input_sensitivity":
                            g=torch.autograd.grad(loss,x,retain_graph=True)[0]
                            j=torch.autograd.grad(logits.gather(1,y[:,None]).sum(),x)[0]
                            result["input"]=(flat(histogram_rows(rows(g,d)),histogram_rows(rows(j,d))) if native_hist else flat(summary(rows(g,d)),summary(rows(j,d))),nobs)
                            cost["backward_examples"]+=2*nobs
                        else:
                            # BN2 derivative is exactly the pre-sum ReLU error
                            # because residual addition has identity derivative.
                            targets=[oo[n[:-4]+".bn2"] if n.endswith(".sum") else oo[n] for n in nodes]
                            gs=torch.autograd.grad(loss,targets)
                            errors=dict(zip(nodes,gs));cost["backward_examples"]+=nobs
                with torch.no_grad():
                    if name in ("layer_error","preactivation_joint","gradient_activation","gradient_propagation"):
                        prev=None
                        for n,z in nodes.items():
                            a=rows(z,d);b=rows(errors[n],d)
                            if name=="layer_error":q=histogram_rows(b) if native_hist else summary(b)
                            elif name=="gradient_activation":q=histogram_rows(a.relu()*b) if native_hist else summary(a.relu()*b)
                            elif name=="preactivation_joint":
                                joint=torch.cat((a,a.relu(),b),1);q=flat(joint.mean(0),gram(joint))
                            else:
                                e=errors[n].flatten(1).norm(dim=1);gain=e/(prev.clamp_min(1e-12)) if prev is not None else torch.ones_like(e)
                                q=flat(e.mean(),e.square().mean(),gain.mean(),(b.abs()<1e-8).float().mean());prev=e
                            result[n]=(q,nobs)
                    elif name in ("synaptic_contributions","synaptic_utilization"):
                        for n,m in conv.items():
                            a=synapses(m,ii[n],d)
                            if name=="synaptic_contributions":
                                z=a.permute(0,2,3,1).reshape(-1,a.shape[1]);q=histogram_rows(z) if native_hist else summary(z)
                            else:
                                v=a.abs().sum(2);cancel=1-a.sum(2).abs()/v.clamp_min(1e-12)
                                cancel=torch.where(v>0,cancel,torch.zeros_like(cancel))
                                q=flat((a.abs()>1e-8).float().mean((0,2,3)),cancel.mean((0,2)),(a.abs().amax(2)/v.clamp_min(1e-12)).mean((0,2)),v.mean((0,2)))
                            result[n]=(q,nobs)
                    elif name in ("batchnorm_shift","normalization_transform"):
                        for n,m in bn.items():
                            a=rows(ii[n],d);b=rows(oo[n],d);ix=index(m.num_features,d,m.running_mean.device)
                            if name=="batchnorm_shift":
                                mu=m.running_mean[ix];var=m.running_var[ix]
                                q=flat((a.mean(0)-mu)/(var+m.eps).sqrt(),(a.var(0,unbiased=False)+m.eps)/(var+m.eps),a.mean(0),a.var(0,unbiased=False))
                            else:q=flat(a.mean(0),a.var(0,unbiased=False),b.mean(0),b.var(0,unbiased=False),(a<0).float().mean(0),(b<0).float().mean(0))
                            result[n]=(q,nobs)
                    elif name=="residual_paths":
                        for n,m in blocks.items():
                            a=oo[n+".bn2"];b=ii[n] if m.downsample is None else oo[n+".downsample.1"]
                            na,nb=norms(a),norms(b);cos=F.cosine_similarity(a.flatten(1),b.flatten(1))
                            q=flat((na/nb.clamp_min(1e-12)).mean(),cos.mean(),(norms(a+b)/(na+nb).clamp_min(1e-12)).mean(),(na.square()/(na.square()+nb.square()).clamp_min(1e-12)).mean(),norms(oo[n]).mean())
                            result[n]=(q,nobs)
                    elif name in ("cross_layer_transform","cross_layer_similarity"):
                        for a,b in zip(nodes,list(nodes)[1:]):
                            u=nodes[a].relu().mean((2,3));v=nodes[b].relu().mean((2,3));key=a+"->"+b
                            if name=="cross_layer_transform":
                                q=flat((norms(v)/norms(u).clamp_min(1e-12)).mean(),v.var(0,unbiased=False).mean(),(v==0).float().mean());result[key]=(q,nobs)
                            elif nobs>=2:
                                q=gram_pair(u,v)
                                if q is not None:result[key]=(q,nobs)
                    elif name=="pooling_response":
                        z=channels(ii["avgpool"],d).flatten(2);a=z.mean(-1);b=z.amax(-1)
                        result["avgpool"]=(flat(a.mean(0),b.mean(0),(a/b.abs().clamp_min(1e-12)).mean(0),z.var(-1,unbiased=False).mean(0)),nobs)
                    elif name!="input_sensitivity":
                        tensors={**{n:oo[n] for n in conv},**nodes} if name in ("preactivation","conditional_preactivation","neuron_divergence") else nodes
                        for n,z in tensors.items():
                            for label in range(C) if name in ("conditional_preactivation","activation_gram") else (None,):
                                zz=z if label is None else z[y==label];count=len(zz)
                                if not count:continue
                                key=n if label is None else f"{n}:class{label}"
                                a=rows(zz,d);p=a.shape[1]
                                if native_hist:
                                    q=histogram_rows(a.relu() if name in ("robust_quantiles","spatial_features") else a)
                                elif name in ("preactivation","conditional_preactivation"):q=flat(summary(a),(a<0).float().mean(0),(a.abs()<.1).float().mean(0))
                                elif name=="relu_boundaries":q=flat((a>0).float().mean(0),(a.abs()<.1).float().mean(0),a.abs().mean(0),(a<-.1).float().mean(0))
                                elif name=="neuron_divergence":
                                    edges=torch.tensor([-2.,-1.,-.1,0.,.1,1.,2.],device=a.device)
                                    q=F.one_hot(torch.bucketize(a.contiguous(),edges),8).float().mean(0).flatten()
                                elif name=="coactivation":
                                    f=(a>0).float();q=gram(f) if psd_view else flat(f.mean(0),gram(f))
                                elif name=="activation_patterns":
                                    code=((a>0).long()*(2**torch.arange(p,device=a.device))).sum(1)
                                    q=torch.bincount(code,minlength=2**p).float()/len(code)
                                elif name=="robust_quantiles":
                                    if robust_grid:
                                        for j in range(p):
                                            q=torch.quantile(a[:,j].relu(),torch.linspace(0,1,grid_width,device=a.device))
                                            result[key+f":quantile_{j}"]=(q,count)
                                        continue
                                    q=quant(a.relu())
                                elif name=="activation_spectrum":
                                    eig=torch.linalg.eigvalsh(cov(a.relu())).clamp_min(0);w=eig/eig.sum().clamp_min(1e-12)
                                    if spectrum_mass:
                                        if eig.sum()<=0:continue
                                        q=w
                                    elif spectrum_grid:q=torch.quantile(eig,torch.linspace(0,1,grid_width,device=eig.device))
                                    else:q=flat(w,eig.sum(),torch.where(eig.sum()>0,torch.exp(-(w*w.clamp_min(1e-12).log()).sum()),eig.sum()),eig.sum()/eig.max().clamp_min(1e-12))
                                elif name=="spatial_features":
                                    u=channels(zz.relu(),d).flatten(2)
                                    q=flat(u.mean(-1).mean(0),u.var(-1,unbiased=False).mean(0),u.amax(-1).mean(0),(u==0).float().mean((0,2)))
                                elif name=="spatial_gram":
                                    u=channels(zz.relu(),d).flatten(2);q=(u@u.transpose(1,2)/u.shape[-1]).mean(0)
                                elif name=="activation_gram":q=flat(a.relu().mean(0),gram(a.relu()))
                                elif name=="spatial_frequency":
                                    u=channels(zz.relu(),d);f=torch.fft.rfft2(u).abs().square()
                                    h,w=u.shape[-2:];fy=torch.fft.fftfreq(h,device=u.device).abs()[:,None];fx=torch.fft.rfftfreq(w,device=u.device)[None,:]
                                    low=(fy.square()+fx.square())<=.25**2
                                    multiplicity=torch.full((f.shape[-1],),2.,device=u.device);multiplicity[0]=1
                                    if w%2==0:multiplicity[-1]=1
                                    f=f*multiplicity
                                    energy=f.sum((-2,-1)).clamp_min(1e-12)
                                    lo=(f*low).sum((-2,-1))/energy
                                    # Haar-like finite differences on adjacent pixels.
                                    dh=(u[...,1:,:]-u[...,:-1,:]).square().mean((-2,-1)) if h>1 else torch.zeros_like(lo)
                                    dw=(u[...,:,1:]-u[...,:,:-1]).square().mean((-2,-1)) if w>1 else torch.zeros_like(lo)
                                    hh=(u[...,1:,1:]-u[...,1:,:-1]-u[...,:-1,1:]+u[...,:-1,:-1]).square().mean((-2,-1)) if h>1 and w>1 else torch.zeros_like(lo)
                                    hi=torch.where(energy>1e-12,1-lo,torch.zeros_like(lo))
                                    q=flat(lo.mean(0),hi.mean(0),dh.mean(0),dw.mean(0),hh.mean(0))
                                else:raise ValueError(name)
                                result[key]=(q,count)
        for key,size,metric in spec:
            v,count=result.get(key,(None,0));put(k,key,size,metric,v,count)
    cost["seconds"]=time.monotonic()-start
    if not support_total:return None,cost
    return ex._vector(c,t,r,version,kind,make_layout(layout,f"layer_observatory_v3:{name}:{ex.args.seed}:{d}"),values,max(1,sum(min(8 if name in (*PARAM,*ERROR) else 32,len(xx)) for xx,yy in groups.values())),"tier_a"),cost
