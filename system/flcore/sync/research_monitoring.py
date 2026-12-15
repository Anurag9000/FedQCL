"""Delayed-label and bounded acquisition methodology pilots.

Training labels remain available to SGD. The simulated monitoring interface
queues labels with prediction-time scores and releases them only at the
declared observation lag. This is not delayed supervised training.
"""
import math
import numpy as np
import torch
import torch.nn.functional as F
from .signals import seed
from .extra_signals import features
from .expanded_signals import project
from .research_functional import public
from .research_remaining import relative,stage_transport
from .research_advanced import persistence_profile
from .audit_signals import hvp_summary

NAMES=["label_availability_monitor","multiscale_observation_monitor","diagnostic_escalation"]

def compact_quantiles(v,resolution,capacity,seed_value):
    from .quantile_compactor import compact_numpy
    if len(v)<=capacity:return torch.quantile(v,torch.linspace(0,1,resolution,device=v.device)),len(v)
    q,n=compact_numpy(v.detach().cpu().numpy(),resolution,capacity,seed_value)
    return torch.as_tensor(q,device=v.device,dtype=v.dtype),n

def release(history,r,task,delay,prob,y):
    # Keep a bounded sealed queue; no label statistic until reveal round.
    if history.get("task")!=task:history.clear();history.update(task=task,rows=[])
    rows=history["rows"]
    if not rows or rows[-1]["round"]!=r:
        rows.append({"round":r,"prob":prob.detach().cpu(),"sealed_labels":y.detach().cpu()})
    ready=[a for a in rows if a["round"]+delay<=r and not a.get("released")]
    for a in ready:a["released"]=True
    history["rows"]=[a for a in rows if not a.get("released") or a["round"]==r]
    return ready

def label_monitor(ex,c,ref,pair,t,r,cost,put):
    mode=getattr(ex.args,"sync_monitor_mode","hybrid");delay=getattr(ex.args,"sync_label_delay",2)
    q=None;n=0;z=None;m=0
    if pair is not None and ref is not None:
        x,y=pair;h=features(ref,x,c.batch_size);p=ref.heads[t](h).softmax(1);cost["forward_examples"]+=len(x)
        if mode!="delayed":
            ent=-(p*p.clamp_min(1e-12).log()).sum(1);q=torch.stack((ent.mean(),p.max(1).values.mean(),h.norm(dim=1).mean()));n=len(p)
        if mode!="label_free":
            history=c.signal_history.setdefault("label_availability",{})
            ready=release(history,r,t,delay,p,y)
            if ready:
                p=torch.cat([a["prob"] for a in ready]);labels=torch.cat([a["sealed_labels"] for a in ready])
                nll=-p.gather(1,labels[:,None]).clamp_min(1e-12).log().flatten()
                z=torch.stack((nll.mean(),(p.argmax(1)!=labels).float().mean(),nll.std(unbiased=False)));m=len(p)
                cost["label_observation_rounds"]=[a["round"] for a in ready];cost["label_release_round"]=r
            cost["label_queue_samples"]=sum(len(a["prob"]) for a in history["rows"] if not a.get("released"))
    if mode!="delayed":put("unlabeled","current",3,"relative",q,n)
    if mode!="label_free":put("released_supervision","current",3,"relative",z,m)

def multiscale(ex,c,ref,pair,anchor,t,r,cost,put,d):
    mode=getattr(ex.args,"sync_monitor_window","adaptive");q=None;n=0
    if pair is not None and anchor is not None:
        x,y=pair;rx,ry=anchor
        h=project(features(ref,x,c.batch_size),d,ex.args,"multiscale_window");a=project(features(ref,rx,c.batch_size),d,ex.args,"multiscale_window")
        cost["forward_examples"]+=len(x)+len(rx)
        key=f"multiscale_window:{t}";hist=c.signal_history.setdefault(key,[])
        if hist and hist[-1]["round"]<r-1:hist.clear()
        if not hist or hist[-1]["round"]!=r:hist.append({"round":r,"sum":h.sum(0).cpu(),"n":len(h)})
        del hist[:-4]
        def mean(k):
            rows=hist[-k:];return sum(a["sum"].to(h) for a in rows)/sum(a["n"] for a in rows)
        short,long=mean(2),mean(4);refmean=a.mean(0)
        # Same per-round observation cap, same descriptor size. Adaptive
        # window choice is descriptive, not post-selection inference.
        chosen=2 if mode=="short" else 4 if mode=="long" else 2 if relative(short,refmean)>relative(long,refmean)+.05 else 4
        q=mean(chosen)-refmean;n=sum(a["n"] for a in hist[-chosen:])
        cost["monitor_window_rounds"]=[a["round"] for a in hist[-chosen:]];cost["monitor_window_state_values"]=sum(len(a["sum"])+2 for a in hist)
    put("rolling_feature_mean","current",d,"relative",q,n)

def escalate(ex,c,ref,pair,anchor,t,r,cost,put,d):
    mode=getattr(ex.args,"sync_diagnostic_escalation","gated");q=None;n=0
    if pair is not None and anchor is not None:
        x,y=pair;rx,ry=anchor
        n=min(len(x),len(rx),24)
        if n>=8:
            m=n//2
            a=x[:m].mean((1,2,3));b=rx[:m].mean((1,2,3));gate=float((a.mean()-b.mean()).abs()/(b.std(unbiased=False)+.05))
            xx=x[m:n];yy=y[m:n];rr=rx[m:n];ry=ry[m:n]
            cheap=float(relative(xx.mean((0,2,3)),rr.mean((0,2,3))))
            scores=[cheap];active=mode=="full" or (mode=="gated" and gate>1.)
            if active:
                with torch.enable_grad():
                    a=hvp_summary(ref,xx[:1],yy[:1],t,cost,ex.args);b=hvp_summary(ref,rr[:1],ry[:1],t,cost,ex.args)
                scores.append(float(relative(a,b)))
                make=lambda:torch.Generator().manual_seed(seed(ex.args.seed,t,"escalation_jvp"))
                a=stage_transport(ref,xx,t,cost,make(),True);b=stage_transport(ref,rr,t,cost,make(),True)
                if a is not None and b is not None:scores.append(float(relative(a,b)))
                a=persistence_profile(features(ref,xx,c.batch_size));b=persistence_profile(features(ref,rr,c.batch_size));cost["forward_examples"]+=2*len(xx)
                if a is not None and b is not None:scores.append(float(relative(torch.as_tensor(a),torch.as_tensor(b))))
            # A policy-specific scalar, not an estimate of identical fixed
            # multichannel quantity across acquisition depths.
            q=[sum(scores)/len(scores)];cost["diagnostic_gate"]=gate;cost["diagnostic_channels"]=len(scores);n=len(xx)
    put("escalated_discrepancy","current",1,"relative",q,n if q is not None else 0)

@torch.no_grad()
def extract(name,ex,c,m,groups,t,r,cost,put,d):
    ref=ex.anchor if getattr(ex,"tier_a_anchor_ready",False) else None
    pair=groups.get(t);anchor=public(ex,c,t) if ref is not None else None
    if name==NAMES[0]:label_monitor(ex,c,ref,pair,t,r,cost,put)
    elif name==NAMES[1]:multiscale(ex,c,ref,pair,anchor,t,r,cost,put,d)
    elif name==NAMES[2]:escalate(ex,c,ref,pair,anchor,t,r,cost,put,d)
    else:raise ValueError(name)
