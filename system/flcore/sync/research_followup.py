"""A188–A205: bounded, descriptive pre-admission pilots.
No live model mutation, raw sample transmission, or inferential guarantees.
Nonlinear M2 descriptors are support-weighted centroids, not pooled estimators.
"""
import math
import torch
import torch.nn.functional as F
from .extra_signals import features
from .expanded_signals import project
from .research_functional import public
from .signals import seed

NAMES=["conditional_neural_dependence","nonlinear_predictive_moments","curvature_adjusted_task_influence","task_gradient_subspace_interference","feature_task_specialization","feature_birth_death","subnetwork_sufficiency_frontier","sparse_reference_dictionary","conditional_residual_utilization","reference_kernel_stein","conformal_set_behavior","characteristic_function_features","regional_channel_covariance","haar_multiscale_energy","orientation_frequency_response","downsampling_phase_sensitivity","cross_stage_gain_curvature","fake_quantization_response"]
SIZES=dict(zip(NAMES,[4,4,3,3,3,1,6,5,8,3,6,16,0,36,8,4,6,12]))

def columns(h,d):
    return torch.linspace(0,h.shape[1]-1,min(d,h.shape[1]),device=h.device).round().long()

def entropy(p):
    return -(p*p.clamp_min(1e-12).log()).sum()

def binary_mi(a,b):
    p=torch.bincount(2*a.long()+b.long(),minlength=4).double().reshape(2,2)/len(a)
    return entropy(p.sum(0))+entropy(p.sum(1))-entropy(p)

def conditional_dependence(h,g,l,y):
    # Median rank discretization within class; not full continuous CMI.
    rows=[];weights=[]
    for k in y.unique():
        mask=y==k
        if int(mask.sum())<4:continue
        a,b,c=[v[mask] for v in (h,g,l)]
        if any(float(v.max()-v.min())<=1e-12 for v in (a,b,c)):continue
        a,b,c=[v>v.median() for v in (a,b,c)]
        rows.append(torch.stack([binary_mi(a,b),binary_mi(a,c),binary_mi(b,c)]))
        weights.append(int(mask.sum()))
    if not rows:return None
    w=torch.tensor(weights,dtype=torch.double,device=y.device)
    return torch.cat(((torch.stack(rows)*w[:,None]).sum(0)/w.sum(),w.sum().reshape(1)/len(y)))

def gain_geometry(h,head,y,idx):
    # Exact CE Hessian and per-example gradients in selected multiplicative
    # shared feature gains, baseline gains all one. Not full parameter Hessian.
    h=h.double();w=head.weight.detach().double()
    p=F.linear(h,w,head.bias.detach().double() if head.bias is not None else None).softmax(1)
    j=h[:,None,idx]*w[None,:,idx]
    e=p-F.one_hot(y,p.shape[1])
    g=torch.einsum("nc,ncd->nd",e,j)
    z=j-(p[:,:,None]*j).sum(1,keepdim=True)
    H=torch.einsum("nc,ncd,nce->de",p,z,z)/len(h)
    return g,H

def subspace_overlap(a,b):
    def basis(g):
        _,s,v=torch.linalg.svd(g-g.mean(0),full_matrices=False)
        rank=min(3,int((s>s.max().clamp_min(1e-12)*1e-6).sum()))
        return v[:rank].T if rank else None
    u,v=basis(a),basis(b)
    if u is None or v is None:return None
    return (u.T@v).square().sum()/max(u.shape[1],v.shape[1])

def stein_u(x):
    # IMQ kernel (1+||x-y||^2)^(-1/2), standard Gaussian score -x.
    # Unbiased squared KSD estimate may be negative.
    x=x.double();r2=(x[:,None]-x[None,:]).square().sum(-1);q=1+r2
    mat=(x@x.T)*q.rsqrt()-r2*q.pow(-1.5)+x.shape[1]*q.pow(-1.5)-3*r2*q.pow(-2.5)
    return (mat.sum()-mat.diag().sum())/(len(x)*(len(x)-1))

def conformal_threshold(scores,alpha):
    n=len(scores);k=math.ceil((n+1)*(1-alpha))
    return scores.sort().values[k-1] if k<=n else scores.new_tensor(float("inf"))

def haar_profile(x):
    rows=[]
    for _ in range(2):
        a,b,c,d=x[...,::2,::2],x[...,::2,1::2],x[...,1::2,::2],x[...,1::2,1::2]
        for u in ((a-b+c-d)/2,(a+b-c-d)/2,(a-b-c+d)/2):
            e=u.square().mean((-2,-1));rows.extend((e.mean(0),e.std(0,unbiased=False)))
        x=(a+b+c+d)/2
    return torch.cat(rows)

def fake_quant(x,bits,scale):
    levels=2**(bits-1)-1;step=scale.clamp_min(1e-8)/levels
    return (x/step).round().clamp(-levels,levels)*step

def sparse_codes(x,D,steps=20):
    a=x.new_zeros((len(x),len(D)))
    L=torch.linalg.matrix_norm(D@D.T,ord=2).clamp_min(1e-8)
    for _ in range(steps):a=(a-((a@D-x)@D.T+.02)/L).clamp_min(0)
    return a

def fit_dictionary(x):
    # Two deterministic nonnegative atoms; alternating projected updates.
    if len(x)<2:return None
    D=F.normalize(x[[0,len(x)-1]].clamp_min(0),dim=1)
    for _ in range(12):
        a=sparse_codes(x,D);L=torch.linalg.matrix_norm(a.T@a,ord=2).clamp_min(1e-8)
        D=F.normalize((D-(a.T@(a@D-x))/L).clamp_min(0),dim=1)
    return D if (D.norm(dim=1)>1e-8).all() else None

def maps(m,x,batch,cost):
    z=torch.cat([m.layer1(F.relu(m.bn1(m.conv1(v)))) for v in x.split(batch)])
    cost["forward_examples"]+=len(x);return z

def logits(m,x,k,batch,cost):
    p=torch.cat([m(v,k) for v in x.split(batch)])
    cost["forward_examples"]+=len(x);return p

def response(a,b,y):
    return torch.stack((F.cross_entropy(b,y)-F.cross_entropy(a,y),(a.softmax(1)-b.softmax(1)).abs().sum(1).mean()/2))

def shift(x):
    return F.pad(x,(1,0,0,0),mode="reflect")[...,:x.shape[-1]]

@torch.no_grad()
def extract(name,ex,c,m,groups,t,r,cost,put,d):
    i=NAMES.index(name);batch=c.batch_size;op=getattr(ex.args,"sync_comparison","default")
    ref=ex.anchor if getattr(ex,"tier_a_anchor_ready",False) else None
    if i==0 and getattr(ex.args,"sync_comparison","default")=="conditional_distance_covariance":
        for k in range(t+1):
            pair=groups.get(k);h=y=None
            if pair is not None:
                x,y=pair;h=features(m,x,batch);cost["forward_examples"]+=len(x)
                head=m.heads[k];p=head(h).softmax(1);loss=-p.gather(1,y[:,None]).clamp_min(1e-12).log().flatten()
                g,_=gain_geometry(h,head,y,columns(h,d));observables=(h.norm(dim=1),g.norm(dim=1),loss)
            for label in range(c.classes_per_task):
                n=int((y==label).sum()) if y is not None else 0;q=None
                if n>=4:
                    matrices=[]
                    for v in observables:
                        z=v[y==label].double();A=(z[:,None]-z[None,:]).abs()
                        matrices.append(A-A.mean(0)-A.mean(1,keepdim=True)+A.mean())
                    q=torch.stack([(matrices[a]*matrices[b]).mean().clamp_min(0).sqrt() for a,b in ((0,1),(0,2),(1,2))])
                put(f"task_{k}:class_{label}","current" if k==t else "past",3,"relative",q,n if q is not None else 0)
        return
    geometry={};activity={}
    if i in (2,3):
        for k,(x,y) in groups.items():
            if len(x)<2:continue
            h=features(m,x,batch);cost["forward_examples"]+=len(x)
            geometry[k]=gain_geometry(h,m.heads[k],y,columns(h,d))
    if i==4:
        for k in range(t+1):
            a=public(ex,c,k)
            if a is not None:
                h=features(m,a[0],batch);cost["forward_examples"]+=len(h)
                activity[k]=h[:,columns(h,d)].abs().mean(0)
    for k in range(t+1):
        group="current" if k==t else "past";key=f"task_{k}:pilot"
        pair=groups.get(k);anchor=public(ex,c,k) if ref is not None else None
        size=4*d*d if i==12 else SIZES[name];q=None;n=0
        if i==3 and op!="default":size=d*d
        if i==4 and op!="default":size=getattr(ex.args,"sync_research_quantiles",21) if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile") else 8
        if i==4:
            if len(activity)==t+1 and t>=1:
                a=torch.stack([activity[j] for j in range(t+1)]);good=a.sum(0)>1e-8
                if good.any():
                    p=a[:,good]/a[:,good].sum(0)
                    s=1+(p*p.clamp_min(1e-12).log()).sum(0)/math.log(t+1)
                    n=int(good.sum())
                    if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile"):q=torch.quantile(p[k],torch.linspace(0,1,size,device=p.device))
                    elif op!="default":
                        from .comparators import histogram_rows
                        q=histogram_rows((6*(p[k]-.5))[:,None])
                    else:q=torch.stack((p[k].mean(),(p[k]*s).mean(),s.mean()))
        elif i==5:
            event=None;transition=None
            if anchor is not None:
                h=features(m,anchor[0],batch);cost["forward_examples"]+=len(h)
                active=(h[:,columns(h,d)]>1e-6).float().mean(0)>=.5
                statekey=f"birth_death:{k}";old=c.signal_history.get(statekey)
                if old is not None and old["round"]==r:event=old.get("event");transition=old.get("transition")
                elif old is not None and old["round"]==r-1:
                    prev=torch.tensor(old["active"],device=h.device,dtype=torch.bool)
                    event=[float((~prev&active).float().mean()),float((prev&~active).float().mean())]
                    code=2*prev.long()+active.long();transition=(torch.bincount(code,minlength=4).float()/len(code)).cpu().tolist()
                c.signal_history[statekey]={"round":r,"active":active.cpu().tolist(),"event":event,"transition":transition}
                q=active.float().mean().reshape(1);n=len(active)
            if op!="default":
                put(key+":transition",group,4,"tv",transition,n if transition is not None else 0);continue
            put(key+":events",group,2,"relative",event,n if event is not None else 0)
        elif i in (2,3):
            if t in geometry and k in geometry:
                a,H=geometry[t];b,_=geometry[k];n=min(len(a),len(b))
                if i==2:
                    u=a.mean(0);v=b.mean(0);lam=.01*H.diag().mean().clamp_min(1e-6)+1e-4
                    step=torch.linalg.solve(H+lam*torch.eye(len(H),device=H.device,dtype=H.dtype),u)
                    q=torch.stack((-v@step,u@step,step.norm()))
                elif op!="default":
                    g=b-b.mean(0);rank=min(3,d-1)
                    _,s,v=torch.linalg.svd(g,full_matrices=False)
                    if int((s>s.max().clamp_min(1e-12)*1e-6).sum())>=rank:
                        u=v[:rank].T;q=(u@u.T).flatten();n=len(b)
                elif k!=t:
                    s=subspace_overlap(a,b)
                    if s is not None:q=torch.stack((s,(a-a.mean(0)).square().sum(1).mean(),(b-b.mean(0)).square().sum(1).mean()))
        elif pair is not None:
            x,y=pair;n=len(x)
            if i==13:q=haar_profile(x)
            elif i==12:
                z=maps(m,x,batch,cost);z=z[:,columns(z,d)]
                if n>=2:
                    hh,ww=z.shape[-2:];v=[]
                    for u in (slice(0,hh//2),slice(hh//2,hh)):
                        for w in (slice(0,ww//2),slice(ww//2,ww)):
                            a=z[...,u,w].mean((-2,-1));a=a-a.mean(0);v.append((a.T@a/(n-1)).flatten())
                    q=torch.cat(v)
            elif i==14:
                x=x[:8];y=y[:len(x)];n=len(x);a=logits(m,x,k,batch,cost);v=[]
                yy,xx=torch.meshgrid(torch.arange(x.shape[-2],device=x.device),torch.arange(x.shape[-1],device=x.device),indexing="ij")
                for angle in (0.,math.pi/2):
                    for freq in (2.,6.):
                        phase=2*math.pi*freq*(xx*math.cos(angle)/x.shape[-1]+yy*math.sin(angle)/x.shape[-2])
                        v.append(torch.stack([response(a,logits(m,x+.15*torch.sin(phase+p),k,batch,cost),y) for p in (0.,math.pi/2)]).mean(0))
                q=torch.cat(v)
            elif i==15:
                lo=F.avg_pool2d(F.pad(x,(1,1,1,1),mode="reflect"),3,stride=1)
                if op!="default":
                    rows=[]
                    for u in (x,lo):
                        base=logits(m,u,k,batch,cost)
                        pad=F.pad(u,(1,0,1,0),mode="reflect")
                        for dy,dx in ((0,0),(0,1),(1,0),(1,1)):
                            v=pad[...,1-dy:1-dy+u.shape[-2],1-dx:1-dx+u.shape[-1]]
                            rows.append(response(base,logits(m,v,k,batch,cost),y))
                    q=torch.stack(rows)
                else:q=torch.cat([response(logits(m,u,k,batch,cost),logits(m,shift(u),k,batch,cost),y) for u in (x,lo)])
            elif i==16:
                x=x[:4];y=y[:len(x)];n=len(x);eps=.03
                def evaluate(gains):
                    hooks=[getattr(m,"layer"+str(j)).register_forward_hook(lambda mod,args,out,g=g:out*g) for j,g in gains.items()]
                    try:return F.cross_entropy(logits(m,x,k,batch,cost).double(),y)
                    finally:
                        for hook in hooks:hook.remove()
                a=evaluate({});v=[]
                for j in (2,3,4):v.append((evaluate({j:1+eps})-2*a+evaluate({j:1-eps}))/eps**2)
                for j,l in ((2,3),(2,4),(3,4)):
                    v.append((evaluate({j:1+eps,l:1+eps})-evaluate({j:1+eps,l:1-eps})-evaluate({j:1-eps,l:1+eps})+evaluate({j:1-eps,l:1-eps}))/(4*eps**2))
                q=torch.stack(v)
            elif i==8:
                a=logits(m,x,k,batch,cost);loss=F.cross_entropy(a,y,reduction="none");v=[]
                for j in range(1,5):
                    hook=getattr(m,"layer"+str(j))[-1].register_forward_hook(lambda mod,args,out:F.relu(args[0]))
                    try:b=logits(m,x,k,batch,cost)
                    finally:hook.remove()
                    delta=F.cross_entropy(b,y,reduction="none")-loss
                    v.extend((torch.stack([delta[y==l].mean() for l in y.unique()]).mean(),delta.abs().mean()))
                q=torch.stack(v)
            elif i==0:
                h=features(m,x,batch);cost["forward_examples"]+=n
                head=m.heads[k];p=head(h).softmax(1);l=-p.gather(1,y[:,None]).clamp_min(1e-12).log().flatten()
                g,_=gain_geometry(h,head,y,columns(h,d))
                q=conditional_dependence(h.norm(dim=1),g.norm(dim=1),l,y)
            elif anchor is not None:
                rx,ry=anchor;encoder=ref if i in (9,11) else m
                h=features(encoder,x,batch);rh=features(encoder,rx,batch);cost["forward_examples"]+=n+len(rx)
                if i==1:
                    z=project(h,d,ex.args,"nonlinear_predictive");rz=project(rh,d,ex.args,"nonlinear_predictive")
                    mu=rz.mean(0);sd=rz.std(0,unbiased=False).clamp_min(.05)
                    z=((z-mu)/sd).cos();rz=((rz-mu)/sd).cos()
                    p=m.heads[k](h).softmax(1);rp=m.heads[k](rh).softmax(1)
                    e=F.one_hot(y,p.shape[1])-p;re=F.one_hot(ry,p.shape[1])-rp;vals=[]
                    conditional={}
                    for j in y.unique():
                        if (ry==j).any():
                            u=e[y==j].T@z[y==j]/(y==j).sum();v=re[ry==j].T@rz[ry==j]/(ry==j).sum()
                            vals.append((u-v).flatten());conditional[int(j)]=(vals[-1],min(int((y==j).sum()),int((ry==j).sum())))
                    if op!="default":q=conditional
                    elif vals:
                        a=torch.cat(vals);q=torch.stack((a.mean(),a.square().mean().sqrt(),a.abs().max(),a.new_tensor(len(vals)/p.shape[1])))
                elif i==6:
                    head=m.heads[k];a=head(h);v=[]
                    order=(head.weight.abs().mean(0)*rh.abs().mean(0)).argsort(descending=True,stable=True)
                    rng=torch.Generator().manual_seed(seed(ex.args.seed,"sufficiency",k));random=torch.randperm(h.shape[1],generator=rng).to(h.device)
                    for frac in (.25,.5,.75):
                        for ids in (order,random):
                            mask=torch.zeros_like(h[0]);mask[ids[:max(1,int(h.shape[1]*frac))]]=1
                            v.append(F.cross_entropy(head(h*mask),y)-F.cross_entropy(a,y))
                    q=torch.stack(v)
                elif i==7:
                    from .shift_signals import split_ref
                    base=features(ref,rx,batch);cost["forward_examples"]+=len(rx)
                    fit,_,cal,_=split_ref(base,ry)
                    if len(fit)>=2 and len(cal)>=2:
                        scale=fit.square().mean().sqrt().clamp_min(.05);D=fit_dictionary(fit/scale)
                        if D is not None:
                            a=sparse_codes(h/scale,D);b=sparse_codes(cal/scale,D)
                            if op!="default":
                                # Dictionary is fit on shared frozen reference, so
                                # atom identity is common across client reports.
                                q=torch.cat((a,(h/scale-a@D).square().mean(1,keepdim=True)),1).T
                            else:q=torch.cat((a.mean(0)-b.mean(0),(a>1e-6).float().mean(0)-(b>1e-6).float().mean(0),((h/scale-a@D).square().mean()-(cal/scale-b@D).square().mean()).reshape(1)))
                elif i in (9,11):
                    from .shift_signals import split_ref
                    a=project(h,d,ex.args,"stein_cf").double();b=project(rh,d,ex.args,"stein_cf").double()
                    fit,_,cal,_=split_ref(b,ry)
                    if len(fit)>=2 and len(cal)>=2:
                        mu=fit.mean(0);sd=fit.std(0,unbiased=False).clamp_min(.05)
                        a=(a-mu)/sd;b=(cal-mu)/sd
                        if i==9 and len(a)>=2:
                            u,v=stein_u(a),stein_u(b);q=torch.stack((u,v,u-v))
                        elif i==11:
                            rng=torch.Generator().manual_seed(seed(ex.args.seed,"cf_frequencies"))
                            w=torch.randn(a.shape[1],8,generator=rng,dtype=a.dtype).to(a.device)/math.sqrt(a.shape[1])
                            u,v=a@w,b@w
                            q=torch.cat((u.cos().mean(0)-v.cos().mean(0),u.sin().mean(0)-v.sin().mean(0)))
                            if getattr(ex.args,"sync_comparison","default")=="characteristic_weighted_l2":
                                weight=1/(1+w.square().sum(0));weight=weight/weight.mean();q=q*weight.sqrt().repeat(2)
                elif i==10:
                    p=m.heads[k](h).softmax(1);rp=m.heads[k](rh).softmax(1)
                    s=1-rp.gather(1,ry[:,None]).flatten();v=[]
                    for alpha in ((.1,.2,.3) if op!="default" else (.1,.2)):
                        sets=1-p<=conformal_threshold(s,alpha)
                        v.extend((sets.gather(1,y[:,None]).float().mean(),sets.float().mean(),(1-p.gather(1,y[:,None])).mean()))
                    q=torch.stack(v)
                elif i==17:
                    head=m.heads[k];a=head(h);v=[]
                    for bits in (4,8):
                        for b in (head(fake_quant(h,bits,rh.abs().amax())),F.linear(h,fake_quant(head.weight,bits,head.weight.abs().amax(1,keepdim=True)),head.bias)):
                            v.extend((*response(a,b,y),(a-b).square().mean().sqrt()))
                    q=torch.stack(v)
        if op!="default" and i==1:
            for j in range(c.classes_per_task):
                v,s=(q or {}).get(j,(None,0))
                put(f"task_{k}:class_{j}:cross_moment",group,d*c.classes_per_task,"comparison_profile",v,s)
        elif op!="default" and i==8:
            for j,tag in enumerate(("signed_class_balanced","absolute_effect")):
                put(key+":"+tag,group,4,"comparison_profile",q[j::2] if q is not None else None,n if q is not None else 0)
        elif op!="default" and i==7:
            width=getattr(ex.args,"sync_research_quantiles",21)
            for j,tag in enumerate(("atom0","atom1","reconstruction_error")):
                v=q[j] if q is not None else None
                put(key+":"+tag,group,width,"comparison_quantile_grid",torch.quantile(v,torch.linspace(0,1,width,device=v.device,dtype=v.dtype)) if v is not None else None,n if v is not None else 0)
        elif op!="default" and i==16:
            for j,tag in enumerate(("diagonal_curvature","mixed_curvature")):
                put(key+":"+tag,group,3,"comparison_profile",q[3*j:3*j+3] if q is not None else None,n if q is not None else 0)
        elif op!="default" and i==3:put(key,group,size,"comparison_psd",q,n if q is not None else 0)
        elif op!="default" and i==4:put(key,group,size,"comparison_quantile_grid" if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile") else "comparison_hist",q,n if q is not None else 0)
        elif op!="default" and i==10:
            for j,tag in enumerate(("coverage","relative_set_size")):put(key+":"+tag,group,3,"comparison_profile",q[j::3] if q is not None else None,n if q is not None else 0)
        elif op!="default" and i in (6,14,15,17):
            # Fixed intervention and response units, never mixed on a curve.
            shapes={6:(3,2),14:(2,2,2),15:(2,4,2),17:(2,2,3)}
            shape=shapes[i];v=q.reshape(shape) if q is not None else None
            if i==6:profiles=[(tag,3,None if v is None else v[:,j]) for j,tag in enumerate(("ranked","random"))]
            elif i in (14,15):
                profiles=[(f"{a}:{tag}",shape[1],None if v is None else v[a,:,j]) for a in range(2) for j,tag in enumerate(("loss","tv"))]
            else:profiles=[(f"{a}:{tag}",2,None if v is None else v[:,a,j]) for a in range(2) for j,tag in enumerate(("loss","tv","logit_rms"))]
            for tag,width,v in profiles:put(key+":"+tag,group,width,"comparison_profile",v,n if v is not None else 0)
        elif i==12 and getattr(ex.args,"sync_comparison","default")!="default":
            for region in range(4):
                put(key+f":region{region}",group,d*d,"comparison_psd",None if q is None else q[region*d*d:(region+1)*d*d],n if q is not None else 0)
        else:put(key,group,size,"relative",q,n if q is not None else 0)
