"""Reference-standardized fusion pilot; not a calibrated significance test."""
import torch
import torch.nn.functional as F
from .extra_signals import features
from .signals import seed
from .research_functional import public

def raw(x):
    z=x.flatten(1)
    return torch.stack((z.mean(1),z.std(1,unbiased=False)),1)

def discrepancy(a,b):
    sd=b.std(0,unbiased=False).clamp_min(.05)
    z=torch.cat(((a.mean(0)-b.mean(0)).abs()/sd,(a.std(0,unbiased=False)-b.std(0,unbiased=False)).abs()/sd))
    return float((z/(1+z)).mean())

def combine(v,method):
    if method=="mean":return sum(v)/len(v)
    if method=="max":return max(v)
    if method=="top2":return sum(sorted(v,reverse=True)[:2])/min(2,len(v))
    raise ValueError(method)

@torch.no_grad()
def extract(ex,c,groups,t,r,cost,put):
    mode=getattr(ex.args,"sync_shift_acquisition","adaptive")
    method=getattr(ex.args,"sync_shift_fusion","mean")
    ref=ex.anchor if getattr(ex,"tier_a_anchor_ready",False) else None
    for k in range(t+1):
        pair=groups.get(k);anchor=public(ex,c,k) if ref is not None else None
        group="current" if k==t else "past";val=None;n=0
        if pair is not None and anchor is not None:
            x,y=pair;rx,ry=anchor
            if len(x)>=4 and len(rx)>=2:
                gen=torch.Generator().manual_seed(seed(ex.args.seed,c.id,k,r,"fusion"))
                ix=torch.randperm(len(x),generator=gen).to(x.device);cut=max(2,len(x)//3)
                pilot=x[ix[:cut]];x=x[ix[cut:]];y=y[ix[cut:]]
                gate=discrepancy(raw(pilot),raw(rx))
                depth={"cheap":0,"medium":1,"full":2}.get(mode)
                if mode=="adaptive":depth=0 if gate<.15 else 1 if gate<.35 else 2
                if mode=="random":depth=int(torch.randint(0,3,(1,),generator=gen).item())
                if depth is None:raise ValueError(mode)
                scores=[discrepancy(raw(x),raw(rx))]
                n=len(x)
                if depth>=1:
                    h=features(ref,x,c.batch_size);rh=features(ref,rx,c.batch_size)
                    p=ref.heads[k](h).softmax(-1);rp=ref.heads[k](rh).softmax(-1)
                    cost["forward_examples"]+=n+len(rx)
                    ent=lambda z:-(z*z.clamp_min(1e-12).log()).sum(1)
                    scores.extend((discrepancy(h.norm(dim=1,keepdim=True),rh.norm(dim=1,keepdim=True)),discrepancy(ent(p)[:,None],ent(rp)[:,None])))
                if depth>=2:
                    e=p-F.one_hot(y,c.classes_per_task);re=rp-F.one_hot(ry,c.classes_per_task)
                    gn=lambda a,b:(a.square().sum(1)+1).sqrt()*b.norm(dim=1)
                    scores.append(discrepancy(gn(h,e)[:,None],gn(rh,re)[:,None]))
                    trans=lambda z:F.pad(z,(1,0,0,0),mode="reflect")[...,:z.shape[-1]]
                    pp=ref.heads[k](features(ref,trans(x),c.batch_size)).softmax(-1)
                    rpp=ref.heads[k](features(ref,trans(rx),c.batch_size)).softmax(-1)
                    cost["forward_examples"]+=n+len(rx)
                    scores.append(discrepancy((p-pp).abs().sum(1,keepdim=True)/2,(rp-rpp).abs().sum(1,keepdim=True)/2))
                val=[combine(scores,method)]
                cost.setdefault("fusion_acquisition",{})[str(k)]={"depth":depth,"gate":gate,"pilot":cut,"evaluation":n,"channel_scores":scores}
        # The scalar summarizes acquired channels only; different depths
        # intentionally estimate different ensembles, not imputed zeros.
        put(f"task_{k}",group,1,"unit_l1",val,n)
