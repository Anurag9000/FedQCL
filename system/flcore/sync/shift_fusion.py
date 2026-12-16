"""Reference-standardized fusion pilot; not a calibrated significance test."""
import torch
import torch.nn.functional as F
from .extra_signals import features
from .signals import seed
from .research_functional import public

def raw(x):
    z=x.flatten(1)
    # Include channel and local spatial dependence in the cheap gate.
    # Adjacent differences detect some texture/edge changes missed by mean/SD.
    g=x.mean(1);dx=(g[:,:,1:]-g[:,:,:-1]).abs().mean((1,2));dy=(g[:,1:,:]-g[:,:-1,:]).abs().mean((1,2))
    rgb=x.mean((2,3));center=x-rgb[:,:,None,None]
    corr=(center[:,0]*center[:,1]).mean((1,2))/(center[:,0].square().mean((1,2))*center[:,1].square().mean((1,2))).clamp_min(1e-8).sqrt()
    return torch.cat((torch.stack((z.mean(1),z.std(1,unbiased=False),dx,dy,corr),1),rgb),1)

def discrepancy(a,b):
    sd=b.std(0,unbiased=False).clamp_min(.05)
    z=torch.cat(((a.mean(0)-b.mean(0)).abs()/sd,(a.std(0,unbiased=False)-b.std(0,unbiased=False)).abs()/sd))
    return float((z/(1+z)).mean())

def combine(v,method,fit=None):
    if method=="mean":return sum(v)/len(v)
    if method=="max":return max(v)
    if method=="top2":return sum(sorted(v,reverse=True)[:2])/min(2,len(v))
    if method in ("redundancy","rank_mean"):
        if fit is None:raise ValueError("fusion fit required")
        q=torch.as_tensor(fit,dtype=torch.float64);v=torch.as_tensor(v,dtype=torch.float64)
        if q.ndim!=2 or q.shape[1]!=len(v) or len(q)<2:raise ValueError("invalid fusion fit")
        if method=="rank_mean":
            return float(((1+(q<v).sum(0)+.5*(q==v).sum(0))/(len(q)+2)).mean())
        x=q-q.mean(0);x=x/x.norm(dim=0).clamp_min(1e-12)
        corr=(x.T@x).abs();corr.fill_diagonal_(0.)
        weights=1/(1+corr.sum(0));return float((weights*v).sum()/weights.sum())
    raise ValueError(method)

@torch.no_grad()
def extract(ex,c,groups,t,r,cost,put):
    mode=getattr(ex.args,"sync_shift_acquisition","adaptive")
    method=getattr(ex.args,"sync_shift_fusion","mean")
    ref=ex.anchor if getattr(ex,"tier_a_anchor_ready",False) else None
    for k in range(t+1):
        pair=groups.get(k);anchor=public(ex,c,k) if ref is not None else None
        group="current" if k==t else "past";prefix={};prefix_receipts={};n=0
        if pair is not None and anchor is not None:
            x,y=pair;rx,ry=anchor
            if len(x)>=4 and len(rx)>=2:
                gen=torch.Generator().manual_seed(seed(ex.args.seed,c.id,k,r,"fusion"))
                ix=torch.randperm(len(x),generator=gen).to(x.device);cut=max(2,len(x)//3)
                pilot=x[ix[:cut]];x=x[ix[cut:]];y=y[ix[cut:]]
                # A fixed class-stratified reference fit/holdout split is
                # shared across clients and rounds; local pilot never enters evaluation.
                aa=[];bb=[]
                for label in ry.unique(sorted=True):
                    ids=(ry==label).nonzero().flatten();h=len(ids)//2
                    aa.extend(ids[:h].tolist());bb.extend(ids[h:].tolist())
                if not aa or not bb:
                    for j in range(3):put(f"task_{k}:fusion_{j}",group,1,"unit_l1" if j==0 else "optional_unit_l1",None,0)
                    continue
                a=torch.as_tensor(aa,device=rx.device);b=torch.as_tensor(bb,device=rx.device)
                gate=discrepancy(raw(pilot),raw(rx[a]))
                depth={"cheap":0,"medium":1,"full":2}.get(mode)
                rh_cached=None;gain_proxy=None
                ent=lambda z:-(z*z.clamp_min(1e-12).log()).sum(1)
                if mode=="cost_gain":
                    # Predeclared gain-per-forward-cost proxy, not learned VOI.
                    # Only pilot observations inform acquisition, never evaluation.
                    half=len(pilot)//2
                    uncertainty=abs(discrepancy(raw(pilot[:half]),raw(rx[a]))-discrepancy(raw(pilot[half:]),raw(rx[a])))
                    depth=0
                    if gate>=.10 or uncertainty>=.05:
                        hp=features(ref,pilot,c.batch_size);rh_cached=features(ref,rx,c.batch_size)
                        cost["forward_examples"]+=len(pilot)+len(rx)
                        pp=ref.heads[k](hp).softmax(-1);rp0=ref.heads[k](rh_cached).softmax(-1)
                        mg=.5*(discrepancy(hp.norm(dim=1,keepdim=True),rh_cached[a].norm(dim=1,keepdim=True))+discrepancy(ent(pp)[:,None],ent(rp0[a])[:,None]))
                        gain_proxy=(abs(mg-gate)+uncertainty)/(1+(len(x)+len(rx))/(len(pilot)+len(rx)))
                        depth=2 if gain_proxy>=.075 else 1
                    if float(torch.rand((),generator=gen))<.10:depth=2
                if mode=="adaptive":
                    depth=0 if gate<.15 else 1 if gate<.35 else 2
                    # Independent deterministic exploration prevents a raw
                    # gate from permanently suppressing expensive signals.
                    if float(torch.rand((),generator=gen))<.2:depth=2
                if mode=="random":depth=int(torch.randint(0,3,(1,),generator=gen).item())
                if depth is None:raise ValueError(mode)
                scores=[discrepancy(raw(x),raw(rx))]
                n=len(x)
                if depth>=1:
                    h=features(ref,x,c.batch_size);rh=rh_cached if rh_cached is not None else features(ref,rx,c.batch_size)
                    p=ref.heads[k](h).softmax(-1);rp=ref.heads[k](rh).softmax(-1)
                    cost["forward_examples"]+=n+(0 if rh_cached is not None else len(rx))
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
                # Compare acquired score against depth-matched empirical
                # reference resamples; each pseudo-window uses the same
                # channels and fusion rule. Overlapping resamples are a
                # descriptive calibration, NOT exchangeable p-values.
                channels=[(raw(x),raw(rx))]
                if depth>=1:channels.extend(((h.norm(dim=1,keepdim=True),rh.norm(dim=1,keepdim=True)),(ent(p)[:,None],ent(rp)[:,None])))
                if depth>=2:channels.extend(((gn(h,e)[:,None],gn(rh,re)[:,None]),((p-pp).abs().sum(1,keepdim=True)/2,(rp-rpp).abs().sum(1,keepdim=True)/2)))
                # Observed and pseudo-windows use the SAME reference fit.
                scores=[discrepancy(local,z[a]) for local,z in channels]
                fit=None
                if method in ("redundancy","rank_mean"):
                    fit=[]
                    for _ in range(16):
                        ii=b[torch.randint(len(b),(n,),generator=gen).to(b.device)]
                        fit.append([discrepancy(z[ii],z[a]) for _,z in channels])
                null_rows=[]
                for _ in range(16):
                    ii=b[torch.randint(len(b),(n,),generator=gen).to(b.device)]
                    null_rows.append([discrepancy(z[ii],z[a]) for _,z in channels])
                # Nested, named ensembles; fit and null draws are shared.
                # Each prefix is calibrated against exactly its own channels.
                for j,width in enumerate((1,3,5)):
                    if width>len(scores):break
                    subfit=[v[:width] for v in fit] if fit is not None else None
                    observed=combine(scores[:width],method,subfit)
                    null=[combine(v[:width],method,subfit) for v in null_rows]
                    prefix[j]=(1+sum(v<observed for v in null)+.5*sum(v==observed for v in null))/(len(null)+2)
                    prefix_receipts[j]={"raw":observed,"reference_resamples":null,"rank":prefix[j],"incremental_rank":prefix[j]-prefix[j-1] if j else None}
                cost.setdefault("fusion_acquisition",{})[str(k)]={"depth":depth,"gate":gate,"pilot":cut,"evaluation":n,"channel_scores":scores,"raw_fused_score":observed,"reference_resample_scores":null,"depth_adjusted_score":prefix[depth],"prefix_scores":prefix,"prefix_receipts":prefix_receipts,"prefix_channels":{"0":["raw"],"1":["raw","feature_norm","entropy"],"2":["raw","feature_norm","entropy","gradient_norm","translation"]}}
                if mode=="cost_gain":cost["fusion_acquisition"][str(k)]["gain_proxy"]=gain_proxy
                if fit is not None:cost["fusion_acquisition"][str(k)]["fusion_fit_scores"]=fit
        for j in range(3):
            value=prefix.get(j)
            put(f"task_{k}:fusion_{j}",group,1,"unit_l1" if j==0 else "optional_unit_l1",[value] if value is not None else None,n if value is not None else 0)
