"""Bounded functional research probes A145–A163.

All evaluation is on local observed samples or reserved public probes; copied
models run in eval mode (BN buffers fixed during virtual gradient steps).
Missing prerequisites yield unsupported blocks. No raw samples leave the client.
"""
import copy,math
import torch
import torch.nn.functional as F
from .extra_signals import features
from .expanded_signals import project
from .tier_a_signals import public_inputs
from .signals import seed

NAMES=["replay_aware_virtual_utility","backbone_head_plasticity","batchnorm_state_substitution","conv_bn_folded_drift","restricted_model_stitching","persistent_example_difficulty","temporal_activation_turnover","feature_equivariance","activation_region_crossing","intervention_dose_response","attribution_faithfulness","functional_low_rank_sensitivity","batch_order_sensitivity","historical_update_influence","class_adjusted_covariance","robust_projection_outlyingness","spatial_occlusion_interaction","backbone_classifier_compatibility","last_download_interpolation"]
SIZES={
    "replay_aware_virtual_utility":3,"backbone_head_plasticity":3,
    "batchnorm_state_substitution":3,"restricted_model_stitching":4,
    "persistent_example_difficulty":3,"temporal_activation_turnover":3,
    "feature_equivariance":2,"activation_region_crossing":3,
    "intervention_dose_response":6,"attribution_faithfulness":3,
    "functional_low_rank_sensitivity":4,"batch_order_sensitivity":3,
    "historical_update_influence":3,"robust_projection_outlyingness":3,
    "spatial_occlusion_interaction":3,"backbone_classifier_compatibility":4,
    "last_download_interpolation":4,
}

def pred(m,x,k,batch,cost):
    with torch.no_grad():p=torch.cat([m(xx,k) for xx in x.split(batch)])
    cost["forward_examples"]+=len(x)
    return p

def loss(m,pair,k,batch,cost):
    x,y=pair
    return F.cross_entropy(pred(m,x,k,batch,cost),y)

def split_groups(groups):
    train={};test={}
    for k,(x,y) in groups.items():
        n=len(x)//2
        if n>=2:train[k]=(x[:n],y[:n]);test[k]=(x[n:],y[n:])
    return train,test

def er_step(m,train,t,batch,cost,lr,part="all"):
    m.zero_grad(set_to_none=True)
    past=sum(len(y) for k,(x,y) in train.items() if k!=t)
    for k,(x,y) in train.items():
        n=len(y) if k==t else past
        for xx,yy in zip(x.split(batch),y.split(batch)):
            (F.cross_entropy(m(xx,k),yy,reduction="sum")/n).backward()
        cost["forward_examples"]+=len(y);cost["backward_examples"]+=len(y)
    with torch.no_grad():
        for key,p in m.named_parameters():
            if p.grad is not None and (part=="all" or (key.startswith("heads.")==(part=="head"))):
                p.add_(p.grad,alpha=-lr)
    m.zero_grad(set_to_none=True)

def virtual_models(name,m,train,t,c,ex,cost):
    if t not in train:return []
    lr=float(getattr(ex.args,"local_learning_rate",.005))
    if name=="batch_order_sensitivity":
        # Every branch receives exactly the same two disjoint current/replay
        # minibatches, merely in opposite order; no live optimizer is touched.
        a,b=split_groups(train)
        if t not in a:return []
        models=[]
        for order in ((a,b),(b,a)):
            q=copy.deepcopy(m)
            for chunk in order:er_step(q,chunk,t,c.batch_size,cost,lr)
            models.append(q)
        return models
    parts=("all",) if name=="replay_aware_virtual_utility" else ("backbone","head")
    models=[]
    for part in parts:
        q=copy.deepcopy(m);er_step(q,train,t,c.batch_size,cost,lr,part)
        models.append(q)
    return models

def stage(m,x):
    return m.layer1(F.relu(m.bn1(m.conv1(x))))

def stage2(m,x):
    return m.layer2(stage(m,x))

def downstream(m,z,k):
    return m.heads[k](m.avgpool(m.layer4(m.layer3(z))).flatten(1))

def choose(n,cap,device):
    return torch.linspace(0,n-1,min(n,cap),device=device).round().long()

def public(ex,c,k):
    if not (getattr(ex.args,"dataset_manifest",None) or {}).get("public_probe_per_class"):return None
    x=public_inputs(ex,c,k)
    y=torch.arange(c.classes_per_task,device=x.device).repeat_interleave(len(x)//c.classes_per_task)
    return x,y

def folded(conv,bn):
    scale=bn.weight/(bn.running_var+bn.eps).sqrt()
    bias=conv.bias if conv.bias is not None else torch.zeros_like(scale)
    return conv.weight*scale[:,None,None,None],bn.bias+scale*(bias-bn.running_mean)

def folded_blocks(m,separate=False):
    modules=dict(m.named_modules())
    for key,conv in modules.items():
        if not isinstance(conv,torch.nn.Conv2d):continue
        if key.endswith("conv1"):bnkey=key[:-5]+"bn1"
        elif key.endswith("conv2"):bnkey=key[:-5]+"bn2"
        elif key.endswith("downsample.0"):bnkey=key[:-1]+"1"
        else:raise ValueError("unknown ResNet convolution")
        w,b=folded(conv,modules[bnkey])
        w=w.detach().flatten()*math.sqrt(conv.weight[0].numel())
        b=b.detach()
        w,b=w[choose(len(w),128,w.device)],b[choose(len(b),16,b.device)]
        if separate:
            yield key+":weight",w
            yield key+":bias",b
        else:yield key,torch.cat((w,b))

def cache_download(c,round_id=None,version=None):
    if getattr(getattr(c,"research_args",None),"sync_signal",None)=="tier_a_ext_last_download_interpolation":
        c.signal_history["last_download_state"]={k:v.detach().cpu().clone() for k,v in c.model.state_dict().items()}
        c.signal_history["last_download_provenance"]={"round":round_id,"version":version}

def cache_influence(ex,c,start,t,r):
    # Only actual completed local parameter deltas; no server look-ahead.
    ds=((k,p.detach().cpu()-start[k]) for k,p in c.model.named_parameters() if not k.startswith("heads."))
    v=torch.tensor(ex.sketch(ds),dtype=torch.float64)
    hist=c.signal_history.setdefault("influence_updates",[])
    hist.append({"round":r,"task":t,"delta":v})
    hist[:]=hist[-3:]

def extract(name,ex,c,m,groups,t,r,cost,put,dim):
    ref=ex.anchor if ex.anchor is not None and getattr(ex,"tier_a_anchor_ready",False) else None
    op=getattr(ex.args,"sync_comparison","default")
    from .distribution_views import put_distribution
    def emit(k,size,q,n):
        group="current" if k==t else "past"
        if op!="default" and name in ("persistent_example_difficulty","activation_region_crossing","attribution_faithfulness","functional_low_rank_sensitivity","last_download_interpolation"):
            if name=="persistent_example_difficulty":
                put_distribution(put,f"task_{k}:difficulty",group,q,op,ex.args,cost=cost)
            elif name=="activation_region_crossing":put(f"task_{k}:transition",group,16,"comparison_probability_rows",q,n if q is not None else 0)
            elif name=="last_download_interpolation":put(f"task_{k}:curve",group,5,"comparison_profile",q,n if q is not None else 0)
            elif name=="attribution_faithfulness":
                for j,tag in enumerate(("ranked","random","low")):put(f"task_{k}:{tag}",group,3,"comparison_profile",q[3*j:3*j+3] if q is not None else None,n if q is not None else 0)
            else:
                for j,tag in enumerate(("loss","tv")):put(f"task_{k}:{tag}",group,4,"comparison_profile",q[j::2] if q is not None else None,n if q is not None else 0)
            return
        if name=="intervention_dose_response" and getattr(ex.args,"sync_comparison","default") in ("profile_l1","profile_slope"):
            for j,tag in enumerate(("loss_delta","prediction_tv")):
                put(f"task_{k}:{tag}","current" if k==t else "past",3,"comparison_profile",q[j::2] if q is not None else None,n if q is not None else 0)
            return
        put(f"task_{k}","current" if k==t else "past",size,"comparison_psd" if name=="class_adjusted_covariance" and getattr(ex.args,"sync_comparison","default")!="default" else "relative",q,n if q is not None else 0)
    if name=="conv_bn_folded_drift":
        with torch.no_grad():
            for key,v in folded_blocks(m,separate=op in ("canberra","bray_curtis")):
                put(key,"current",len(v),"relative",v,1)
        return
    if name=="class_adjusted_covariance":
        # Fixed class-indexed matrices: do not average different class sets
        # before comparing clients. Each class receives equal outer weight.
        metric="comparison_psd" if getattr(ex.args,"sync_comparison","default")!="default" else "relative"
        for k in range(t+1):
            pair=groups.get(k);h=y=None
            if pair is not None:
                x,y=pair;h=project(features(m,x,c.batch_size),dim,ex.args,"within_class_cov")
                cost["forward_examples"]+=len(x)
            for label in range(c.classes_per_task):
                n=int((y==label).sum()) if y is not None else 0
                q=None
                if n>=2:
                    z=h[y==label];z=z-z.mean(0);q=(z.T@z/(n-1)).flatten()
                put(f"task_{k}:class_{label}","current" if k==t else "past",dim*dim,metric,q,n if q is not None else 0)
        return
    size=SIZES[name]
    models=[];evals=groups
    if name in ("replay_aware_virtual_utility","backbone_head_plasticity","batch_order_sensitivity"):
        train,evals=split_groups(groups)
        models=virtual_models(name,m,train,t,c,ex,cost)
    for k in range(t+1):
        pair=evals.get(k);q=None;n=0
        if name in ("persistent_example_difficulty","temporal_activation_turnover"):
            pair=public(ex,c,k)
        if pair is None:emit(k,size,None,0);continue
        x,y=pair;n=len(x);batch=c.batch_size
        if name in ("replay_aware_virtual_utility","backbone_head_plasticity","batch_order_sensitivity"):
            if models:
                old=loss(m,pair,k,batch,cost)
                new=[loss(v,pair,k,batch,cost) for v in models]
                if name=="replay_aware_virtual_utility":q=[old,new[0],old-new[0]]
                else:q=[old-new[0],old-new[1],new[0]-new[1]]
        elif name=="batchnorm_state_substitution":
            if ref is not None:
                tmp=copy.deepcopy(m)
                refbuf=dict(ref.named_buffers())
                with torch.no_grad():
                    for key,v in tmp.named_buffers():
                        if key.endswith(("running_mean","running_var")):v.copy_(refbuf[key].to(v))
                a=pred(m,x,k,batch,cost);b=pred(tmp,x,k,batch,cost)
                q=[F.cross_entropy(b,y)-F.cross_entropy(a,y),
                   (a.softmax(-1)-b.softmax(-1)).abs().sum(1).mean()/2,
                   (a.argmax(1)!=b.argmax(1)).float().mean()]
        elif name=="restricted_model_stitching":
            if ref is not None and n>=4:
                mid=n//2
                with torch.no_grad():
                    a=stage2(ref,x[:mid]);b=stage2(m,x[:mid])
                    cost["forward_examples"]+=2*mid
                    mu=a.mean((0,2,3),keepdim=True);nu=b.mean((0,2,3),keepdim=True)
                    v=(a-mu).square().mean((0,2,3),keepdim=True)
                    slope=((a-mu)*(b-nu)).mean((0,2,3),keepdim=True)/(v+.01)
                    slope=slope.clamp(-2,2)
                    z=stage2(ref,x[mid:]);local=stage2(m,x[mid:]);yy=y[mid:]
                    base=downstream(m,local,k);raw=downstream(m,z,k);adapt=downstream(m,(z-mu)*slope+nu,k)
                    cost["forward_examples"]+=5*len(yy) # two prefixes, three suffixes
                    l0=F.cross_entropy(base,yy);l1=F.cross_entropy(raw,yy);l2=F.cross_entropy(adapt,yy)
                    q=[l0,l1-l0,l2-l0,l1-l2];n=len(yy)
        elif name=="persistent_example_difficulty":
            v=F.cross_entropy(pred(m,x,k,batch,cost),y,reduction="none").detach().cpu()
            tag=f"difficulty:{k}";old=c.signal_history.get(tag)
            if old is None:old={"round":r-1,"sum":torch.zeros_like(v),"count":0}
            if r>old["round"]:
                old["sum"]+=v;old["count"]+=1;old["round"]=r;c.signal_history[tag]=old
            avg=old["sum"]/old["count"]
            q=avg if op!="default" else [avg.mean(),avg.std(unbiased=False),old["sum"].mean()]
        elif name=="temporal_activation_turnover":
            with torch.no_grad():
                z=m.bn1(m.conv1(x))[:,::8,::4,::4].detach().cpu()
            cost["forward_examples"]+=n
            tag=f"turnover:{k}";old=c.signal_history.get(tag)
            if old and r==old["round"]+1:
                a=old["value"];keep=(a.abs()>.01)&(z.abs()>.01)
                if keep.any():
                    q=[((a>0)&(z<0)&keep).sum()/keep.sum(),((a<0)&(z>0)&keep).sum()/keep.sum(),keep.float().mean()]
            if old is None or r>old["round"]:c.signal_history[tag]={"round":r,"value":z}
        elif name=="feature_equivariance":
            with torch.no_grad():
                a=stage(m,x);b=stage(m,F.pad(x,(1,0,0,0),mode="reflect")[...,:x.shape[-1]])
                # Compare shifted spatial coordinates away from image borders.
                u=a[...,4:-4,4:-5];v=b[...,4:-4,5:-4]
                diff=(u-v).flatten(1).norm(dim=1)/(u.flatten(1).norm(dim=1)+v.flatten(1).norm(dim=1)+1e-12)
                q=[diff.mean(),diff.std(unbiased=False)]
            cost["forward_examples"]+=2*n
        elif name=="activation_region_crossing":
            with torch.no_grad():
                zs=[m.bn1(m.conv1(x+delta))[:,::8,::4,::4] for delta in (-.25,-.125,0.,.125,.25)]
                v=torch.stack(zs)
                transitions=((v[1:]>0)!=(v[:-1]>0)).float()
                if op!="default":
                    codes=2*(v[:-1]>0).long()+(v[1:]>0).long()
                    q=torch.cat([torch.bincount(z.flatten(),minlength=4).float()/z.numel() for z in codes])
                else:q=[transitions.mean(),transitions.sum(0).mean(),(transitions.sum(0)>0).float().mean()]
            cost["forward_examples"]+=5*n
        elif name=="intervention_dose_response":
            a=pred(m,x,k,batch,cost);l0=F.cross_entropy(a,y);q=[]
            for dose in (.25,.5,.75):
                def mask(mod,inp,out):
                    z=out.clone();z[:,::4]*=1-dose;return z
                hook=m.layer2[-1].bn2.register_forward_hook(mask)
                try:b=pred(m,x,k,batch,cost)
                finally:hook.remove()
                q.extend([F.cross_entropy(b,y)-l0,(a.softmax(-1)-b.softmax(-1)).abs().sum(1).mean()/2])
        elif name=="attribution_faithfulness":
            xx=x[:min(n,8)].detach().requires_grad_(True);yy=y[:len(xx)]
            p=m(xx,k);g=torch.autograd.grad(p.gather(1,yy[:,None]).sum(),xx)[0]
            cost["forward_examples"]+=len(xx);cost["backward_examples"]+=len(xx)
            scores=g.abs().sum(1).flatten(1);count=max(1,scores.shape[1]//10)
            rng=torch.Generator().manual_seed(seed(ex.args.seed,"faithfulness",c.id,k,r))
            random=torch.rand(scores.shape,generator=rng).to(scores.device)
            q=[];base=F.cross_entropy(p.detach(),yy)
            for z in (scores,random,-scores):
                for dose in ((.05,.1,.2) if op!="default" else (.1,)):
                    count=max(1,int(scores.shape[1]*dose))
                    ix=z.topk(count,dim=1).indices
                    masked=xx.detach().clone().flatten(2)
                    masked.scatter_(2,ix[:,None,:].expand(-1,masked.shape[1],-1),0.)
                    q.append(F.cross_entropy(pred(m,masked.reshape_as(xx),k,batch,cost),yy)-base)
            n=len(xx)
        elif name=="functional_low_rank_sensitivity":
            tmp=copy.deepcopy(m);w=tmp.layer1[0].conv1.weight
            with torch.no_grad():
                matrix=w.flatten(1);u,s,v=torch.linalg.svd(matrix,full_matrices=False)
                a=pred(m,x,k,batch,cost);l0=F.cross_entropy(a,y);q=[]
                for rank in ((8,16,32,48) if op!="default" else (16,32)):
                    rank=min(rank,len(s));w.copy_(((u[:,:rank]*s[:rank])@v[:rank]).reshape_as(w))
                    b=pred(tmp,x,k,batch,cost)
                    q.extend([F.cross_entropy(b,y)-l0,(a.softmax(-1)-b.softmax(-1)).abs().sum(1).mean()/2])
        elif name=="historical_update_influence":
            hist=[v for v in c.signal_history.get("influence_updates",[]) if 0<r-v["round"]<=max(1,ex.args.sync_bank_age)]
            if hist:
                cost["influence_source_rounds"]=[v["round"] for v in hist]
                m.zero_grad(set_to_none=True)
                for xx,yy in zip(x.split(batch),y.split(batch)):
                    (F.cross_entropy(m(xx,k),yy,reduction="sum")/n).backward()
                cost["forward_examples"]+=n;cost["backward_examples"]+=n
                g=torch.tensor(ex.sketch((key,p.grad) for key,p in m.named_parameters() if p.grad is not None and not key.startswith("heads.")),dtype=torch.float64)
                vals=[-float(torch.dot(g,v["delta"])) for v in hist]
                norms=[-float(F.cosine_similarity(g[None],v["delta"][None])[0]) for v in hist]
                q=[sum(vals)/len(vals),sum(norms)/len(norms),norms[-1]]
                m.zero_grad(set_to_none=True)
        elif name=="robust_projection_outlyingness":
            anchor=public(ex,c,k)
            if ref is not None and anchor is not None and len(anchor[0])>=4:
                a=project(features(ref,anchor[0],batch),dim,ex.args,"robust_depth")
                b=project(features(ref,x,batch),dim,ex.args,"robust_depth")
                cost["forward_examples"]+=len(a)+n
                med=a.median(0).values;mad=(a-med).abs().median(0).values
                keep=mad>1e-6
                if keep.any():
                    z=((b[:,keep]-med[keep]).abs()/(1.4826*mad[keep])).max(1).values.clamp_max(100)
                    q=[z.mean(),z.median(),torch.quantile(z,.9)]
        elif name=="spatial_occlusion_interaction":
            l0=loss(m,pair,k,batch,cost);delta=[]
            for masks in ((0,),(1,),(0,1)):
                z=x.clone()
                for j in masks:
                    start=4 if j==0 else 20;z[...,start:start+8,start:start+8]=0
                delta.append(loss(m,(z,y),k,batch,cost)-l0)
            q=[delta[0],delta[1],delta[2]-delta[0]-delta[1]]
        elif name=="backbone_classifier_compatibility":
            if ref is not None:
                h=features(m,x,batch);a=features(ref,x,batch);cost["forward_examples"]+=2*n
                with torch.no_grad():
                    q=[F.cross_entropy(head(z),y) for z in (h,a) for head in (m.heads[k],ref.heads[k])]
        elif name=="last_download_interpolation":
            state=c.signal_history.get("last_download_state")
            if state is not None:
                source=c.signal_history.get("last_download_provenance",{})
                cost["last_download_round"]=source.get("round");cost["last_download_version"]=source.get("version")
                cost["cached_reference_bytes"]=sum(v.numel()*v.element_size() for v in state.values())
                local=m.state_dict();tmp=copy.deepcopy(m);ls=[]
                for a in (0.,.25,.5,.75,1.):
                    tmp.load_state_dict({key:(state[key].to(v)*(1-a)+v*a) if v.is_floating_point() else v for key,v in local.items()})
                    ls.append(loss(tmp,pair,k,batch,cost))
                excess=torch.stack([v-(1-a)*ls[0]-a*ls[-1] for a,v in zip((.25,.5,.75),ls[1:-1])])
                q=ls if op!="default" else [ls[0],ls[-1],excess.max().clamp_min(0),excess.mean()]
        else:raise ValueError(name)
        if q is not None and isinstance(q,list):q=torch.stack([torch.as_tensor(v).detach().cpu().reshape(()) for v in q])
        emit(k,size,q,n)
