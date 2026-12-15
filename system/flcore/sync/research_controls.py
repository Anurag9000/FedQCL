"""Offline same-state diagnostics, never inputs to the admission controller."""
import copy,time
import torch
import torch.nn.functional as F
from .extra_signals import features
from .research_functional import public
from .research_remaining import relative
from .signals import seed

def forward_transfer_audit(server,initial,ex,clients,datasets,t,r,lr):
    start=time.monotonic();device=next(server.parameters()).device;classes=clients[0].classes_per_task
    trained=copy.deepcopy(server).eval();scratch=copy.deepcopy(initial).to(device).eval()
    trained.heads[t].load_state_dict(scratch.heads[t].state_dict())
    data=[]
    for i in sorted(datasets):
        rows=datasets[i];g=torch.Generator().manual_seed(seed(ex.args.seed,i,t,"forward_transfer"))
        data.extend(rows[j] for j in torch.randperm(len(rows),generator=g)[:16].tolist())
    if not data:raise ValueError("missing forward-transfer observations")
    x=torch.stack([a for a,b in data]).to(device);y=torch.as_tensor([int(b)%classes for a,b in data],device=device)
    ax,ay=public(ex,clients[0],t);ax=ax.to(device);ay=ay.to(device)
    batch=max(1,min(16,len(x)));rows={}
    # Interleave clients by deterministic shuffle; same order in both arms.
    g=torch.Generator().manual_seed(seed(ex.args.seed,t,"forward_transfer_order"))
    order=torch.randperm(len(x),generator=g).to(device);x=x[order];y=y[order]
    for name,m in (("trained",trained),("scratch",scratch)):
        optim=torch.optim.SGD(m.parameters(),lr=lr)
        values=[]
        def score(step):
            with torch.no_grad():
                p=torch.cat([m(v,t) for v in ax.split(clients[0].batch_size)])
                return {"step":step,"accuracy":float((p.argmax(1)==ay).float().mean()),"loss":float(F.cross_entropy(p,ay))}
        values.append(score(0))
        for j in range(3):
            idx=torch.arange(j*batch,(j+1)*batch,device=device)%len(x)
            optim.zero_grad();F.cross_entropy(m(x[idx],t),y[idx]).backward();optim.step()
            values.append(score(j+1))
        rows[name]=values
    return {"round":r,"task":t,"adaptation_samples":len(x),"step_batch":batch,"evaluation_samples":len(ax),"learning_rate":lr,
            "trained":rows["trained"],"scratch":rows["scratch"],"seconds":time.monotonic()-start,
            "semantics":"Identical original task head; eval-mode BN, 3 isolated SGD steps on revealed current-task samples, public held-out anchors; no test use."}

FEATURES=("raw_mean","raw_contrast","frozen_feature_discrepancy","entropy","nll","head_gradient_norm","margin","perturbation_exceedance")
@torch.no_grad()
def co_measure(initial,ex,clients,datasets,t,r):
    begin=time.monotonic();device=clients[0].device;ref=copy.deepcopy(initial).to(device).eval()
    ax,ay=public(ex,clients[0],t);ax=ax.to(device)
    # Split within each class, not a split based on the measured outcomes.
    fit=torch.zeros(len(ax),dtype=torch.bool,device=device)
    for k in ay.unique():fit[(ay==k).nonzero().flatten()[::2]]=True
    cal=~fit
    if fit.sum()<2 or cal.sum()<2:raise ValueError("insufficient audit anchors")
    frozen=features(ref,ax,clients[0].batch_size);mu=frozen[fit].mean(0);out={}
    for c in clients:
        if c.id not in datasets:continue
        pair=ex._probe(c,datasets[c.id],t,r)
        if pair is None:raise ValueError("missing co-measurement")
        x,y=pair;x=x[:32];y=y[:len(x)]
        m=copy.deepcopy(c.model).eval()
        h=features(m,x,c.batch_size);z=features(ref,x,c.batch_size)
        p=m.heads[t](h).softmax(1);ent=-(p*p.clamp_min(1e-12).log()).sum(1)
        nll=-p.gather(1,y[:,None]).clamp_min(1e-12).log().flatten()
        grad=(p-F.one_hot(y,p.shape[1])).norm(dim=1)*(h.square().sum(1)+1).sqrt()
        logits=m.heads[t](h);wrong=logits.clone();wrong.scatter_(1,y[:,None],-torch.inf)
        margin=logits.gather(1,y[:,None]).flatten()-wrong.max(1).values
        anchor_h=features(m,ax,c.batch_size)
        threshold=torch.quantile(torch.cdist(anchor_h[cal],anchor_h[fit]).min(1).values,.95)
        before=torch.cdist(h,anchor_h[fit]).min(1).values
        patched=h.clone();patched[:,::4]=0
        after=torch.cdist(patched,anchor_h[fit]).min(1).values
        exc=(after>threshold).float().mean()-(before>threshold).float().mean()
        vals=[float(x.mean()),float(x.flatten(1).std(1,unbiased=False).mean()),float(relative(z.mean(0),mu)),float(ent.mean()),float(nll.mean()),float(grad.mean()),float(margin.mean()),float(exc)]
        out[str(c.id)]={"samples":len(x),"features":dict(zip(FEATURES,vals)),"source_round":r,
                        "intervention_audit":{"threshold":float(threshold),"original_exceedance":float((before>threshold).float().mean()),"patched_exceedance":float((after>threshold).float().mean()),
                        "paired_loss_change":float(F.cross_entropy(m.heads[t](patched),y)-F.cross_entropy(logits,y))}}
    return {"round":r,"task":t,"clients":out,"feature_order":list(FEATURES),"seconds":time.monotonic()-begin,
            "semantics":"Initial frozen sentinel and copied current models; observed data and reserved anchors only. Fixed channel removal compared to reference-neighbor support, not proof of manifold membership."}
