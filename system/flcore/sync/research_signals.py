"""Pre-admission research reports; bounded, deterministic, no raw samples on wire.

All nonlinear M2 reports are support-weighted descriptor centroids, not exact
pooled estimators. Fixed public anchors are reserved training-domain probes, not
validation/test samples. No mutation of the live training model or optimizer.
"""
import copy, math, time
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
        put(key,group,8,"tv" if op=="default" else "comparison_hist",
            histogram_rows(v[:,None]) if v is not None and len(v) else None,
            len(v) if v is not None else 0)
    def vec(key,group,size,v,n):
        put(key,group,size,"relative",v,n)
    d=max(2,min(16,ex.args.sync_sketch_dim))
    parameter_names=("weight_distribution","weight_spectrum","filter_coherence","reference_weight_displacement")
    if name in parameter_names:
        reference=dict(ex.anchor.named_parameters()) if ex.anchor is not None and getattr(ex,"tier_a_anchor_ready",False) else {}
        with torch.no_grad():
            for key,p in model.named_parameters():
                if not key.endswith("weight") or p.ndim<2:continue
                if key.startswith("heads."):
                    task=int(key.split(".")[1])
                    if task>t:continue
                    group="past" if task<t else "current"
                else:group="current"
                m=p.detach().float().reshape(p.shape[0],-1)
                if name=="weight_distribution":
                    flat=m.flatten();hist(key,group,flat[fixed_indices(len(flat),4096,flat.device)])
                elif name=="weight_spectrum":
                    rows=m[fixed_indices(len(m),16,m.device)]
                    hist(key,group,torch.linalg.svdvals(rows)/math.sqrt(m.shape[1]))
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
    elif name in ("anchor_forgetting_events","anchor_retention"):
        for k in range(t+1):
            group="current" if k==t else "past"; key=f"task_{k}"
            # The manifest defines ordered class-balanced anchors. An unavailable
            # public-probe configuration is an explicit missing report.
            if not (getattr(ex.args,"dataset_manifest",None) or {}).get("public_probe_per_class"):
                vec(key,group,3,None,0);continue
            x=public_inputs(ex,c,k)
            C=c.classes_per_task
            y=torch.arange(C,device=x.device).repeat_interleave(len(x)//C)
            if len(y)!=len(x):raise ValueError("public anchor label layout")
            with torch.no_grad():p=torch.cat([model(xx,k) for xx in x.split(c.batch_size)])
            cost["forward_examples"]+=len(x)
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
            hist_names=("population_activity","true_class_margin","neighborhood_purity","twonn_geometry","spatial_autocorrelation")
            size={"class_selectivity":d,"directional_gradient_concentration":1,"gradient_noise_ratio":3,
                  "kernel_target_alignment":1,"brightness_response":6}.get(name)
            if pair is None:
                if name in hist_names:hist(key,group,None)
                elif name=="relu_hurdle":
                    put(key+"_zero",group,1,"unit_l1");put(key+"_positive",group,8,"tv")
                else:vec(key,group,size,None,0)
                continue
            x,y=pair;n=len(x);q=None
            if name=="spatial_autocorrelation":
                with torch.no_grad():
                    z=torch.cat([model.layer1(F.relu(model.bn1(model.conv1(xx)))) for xx in x.split(c.batch_size)])
                q=moran(z[:,fixed_indices(z.shape[1],d,z.device)])
                cost["forward_examples"]+=n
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
                    put(key+"_zero",group,1,"unit_l1",(a<=0).float().mean(),n)
                    positive=a[a>0]
                    put(key+"_positive",group,8,"tv",histogram_rows(positive[:,None]) if len(positive) else None,len(positive))
                    continue
                elif name=="directional_gradient_concentration":q=directional_concentration(g)
                elif name=="gradient_noise_ratio":q=noise_components(g)
                elif name=="kernel_target_alignment":q=target_alignment(h,y)
                elif name=="neighborhood_purity":q=neighbor_purity(h,y)
                elif name=="twonn_geometry":q=twonn_logratio(h)
                else:raise ValueError(name)
            if name in hist_names:hist(key,group,q)
            else:vec(key,group,size,q,n if q is not None else 0)
    cost["seconds"]=time.monotonic()-start
    if not total:return None,cost
    return ex._vector(c,t,r,version,kind,make_layout(layout,f"research_v1:{name}:{ex.args.seed}:{d}"),values,total,"tier_a"),cost
