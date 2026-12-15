"""Actual completed local-training update probes, never look-ahead candidate training."""
import copy,math,time
import torch
import torch.nn.functional as F
from .tier_a_signals import public_inputs

CACHED_NAMES=("completed_update_allocation","completed_update_turning","completed_update_function")
CACHED_KINDS=tuple("tier_a_ext_"+x for x in CACHED_NAMES)

def stage_key(key):
    words=key.split(".")
    return ".".join(words[:2]) if words[0]=="heads" else words[0]

def stage_keys(model,t):
    return sorted({stage_key(k) for k,_ in model.named_parameters()
                   if not k.startswith("heads.") or int(k.split(".")[1])<=t})

def anchor_predictions(ex,c,t):
    if not (getattr(ex.args,"dataset_manifest",None) or {}).get("public_probe_per_class"):
        return {}
    m=copy.deepcopy(c.model).eval();out={}
    with torch.no_grad():
        for k in range(t+1):
            x=public_inputs(ex,c,k)
            out[k]=torch.cat([m(xx,k) for xx in x.split(c.batch_size)]).cpu()
    return out

def capture(ex,c,t,kind,cost):
    begin=time.monotonic()
    start=ex.snapshot(c)
    preds=anchor_predictions(ex,c,t) if kind==CACHED_KINDS[2] else {}
    cost["forward_examples"]+=sum(len(v) for v in preds.values())
    cost["update_cache_seconds"]=time.monotonic()-begin
    return start,preds

def complete(ex,c,start_data,t,r,version,kind,cost):
    begin=time.monotonic()
    start,pre=start_data
    key="research_completed_update"
    previous=c.signal_history.get(key)
    norms={};base={};deltas=[]
    for name,p in c.model.named_parameters():
        if name.startswith("heads.") and int(name.split(".")[1])>t:continue
        a=start[name];delta=p.detach().cpu()-a
        g=stage_key(name)
        norms[g]=norms.get(g,0.)+float(delta.double().square().sum())
        base[g]=base.get(g,0.)+float(a.double().square().sum())
        if kind==CACHED_KINDS[1]:deltas.append((name,delta))
    mass=sum(norms.values());norm=math.sqrt(mass)
    cache={"round":r,"task":t,"start_version":version,"samples":c.current_samples,
           "norm":norm,"blocks":{}}
    if kind==CACHED_KINDS[0]:
        cache["blocks"]={g:[math.sqrt(v)/(math.sqrt(base[g])+1e-12),v/mass if mass else 0.]
                         for g,v in norms.items()}
    elif kind==CACHED_KINDS[1]:
        sketch=torch.tensor(ex.sketch(deltas),dtype=torch.float64)
        cache["sketch"]=sketch
        if previous and previous["task"]==t and 0<r-previous["round"]<=ex.args.sync_bank_age:
            old=previous.get("sketch")
            if old is not None and old.norm()>0 and sketch.norm()>0:
                cache["blocks"]["turning"]=[float(F.cosine_similarity(old[None],sketch[None])[0]),
                                            abs(math.log(float(sketch.norm()/old.norm())))]
    else:
        post=anchor_predictions(ex,c,t);cost["forward_examples"]+=sum(len(v) for v in post.values())
        for k,p in pre.items():
            if k not in post:continue
            q=post[k];y=torch.arange(c.classes_per_task).repeat_interleave(len(p)//c.classes_per_task)
            if len(y)!=len(p):raise ValueError("public anchor label layout")
            rms=float((p.softmax(-1)-q.softmax(-1)).square().sum(1).mean().sqrt())
            improvement=float(F.cross_entropy(p,y)-F.cross_entropy(q,y))
            cache["blocks"][str(k)]=[rms,improvement]
            if norm>1e-12:cache["blocks"][str(k)+"_efficiency"]=[rms/norm]
    c.signal_history[key]=cache
    elapsed=time.monotonic()-begin
    cost["update_cache_seconds"]=cost.get("update_cache_seconds",0.)+elapsed
    cost["seconds"]+=cost["update_cache_seconds"]

def usable_cache(ex,c,t,r):
    cache=c.signal_history.get("research_completed_update")
    if cache is None or cache["task"]!=t or not 1<=r-cache["round"]<=ex.args.sync_bank_age:return None
    return cache
