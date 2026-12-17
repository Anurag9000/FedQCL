"""A240–A254: bounded, provenance-aware continual-learning probes.

All virtual updates and interventions use copied eval models. No raw anchors
or private samples are transmitted. Unsupported strata are explicit.
"""
import copy,math,time
import numpy as np
import torch
import torch.nn.functional as F
from .extra_signals import features
from .expanded_signals import project
from .research_functional import public,loss,er_step
from .research_followup import columns,binary_mi
from .research_remaining import relative,corr,split
from .signals import seed

NAMES=["feature_lineage","feature_differentiation","module_formation_stability","task_interference_matrix","backbone_curvature_influence","checkpoint_tracin","feature_necessity_frontier","circuit_transferability","kronecker_separability","backbone_curvature_alignment","empirical_model_fisher_gap","confusion_label_shift","calibration_slope_intercept","conditional_conformal_coverage","conditional_activation_gradient_information"]
SIZES=(5,3,4,0,4,3,6,0,2,4,4,4,4,0,3)

def normalized_columns(a):
    a=a.double()-a.double().mean(0)
    return F.normalize(a,dim=0),a.norm(dim=0)>1e-10

def lineage(a,b,ae,be,profile=False):
    from scipy.optimize import linear_sum_assignment
    u,valid=normalized_columns(a);v,other=normalized_columns(b)
    ia=valid.nonzero().flatten();ib=other.nonzero().flatten()
    if len(ia)<2 or len(ib)<2:return None
    M=u[:,ia].T@v[:,ib];i,j=linear_sum_assignment(-M.cpu().numpy())
    i=ia[i];j=ib[j]
    x,live_x=normalized_columns(ae);y,live_y=normalized_columns(be)
    keep=live_x[i]&live_y[j];i=i[keep];j=j[keep]
    if not len(i):return None
    held=(x[:,i]*y[:,j]).sum(0).clamp(-1,1)
    if profile:return held
    # Candidate split/merge, not uniquely identifiable feature ancestry.
    return torch.stack((held.mean(),(held>.8).double().mean(),(M>.8).sum(1).gt(1).double().mean(),(M>.8).sum(0).gt(1).double().mean(),held.new_tensor(len(i)/max(a.shape[1],b.shape[1]))))

def differentiation(a,b,ae,be,profile=False):
    u,valid=normalized_columns(a);v,lv=normalized_columns(ae);w,lw=normalized_columns(be)
    C=u.T@u;mask=torch.triu(valid[:,None]&valid[None,:],1)
    if not mask.any():return None
    ij=mask.nonzero();q=C[mask];ix=q.argsort(descending=True,stable=True)[:max(1,len(q)//10)];i,j=ij[ix].T
    keep=lv[i]&lv[j]&lw[i]&lw[j];i=i[keep];j=j[keep]
    if not len(i):return None
    x=(v[:,i]*v[:,j]).sum(0);y=(w[:,i]*w[:,j]).sum(0)
    return y-x if profile else torch.stack((x.mean(),y.mean(),(y-x).mean()))

def community(a):
    # Deterministic connected communities of a fixed correlation graph;
    # no arbitrary changing clustering resolution.
    u,live=normalized_columns(a);w=(u.T@u)>.65;w.fill_diagonal_(False)
    n=len(w);parent=list(range(n))
    def root(i):
        while parent[i]!=i:i=parent[i]
        return i
    for i,j in torch.triu(w,1).nonzero().tolist():parent[root(i)]=root(j)
    z=torch.tensor([root(i) for i in range(n)],device=a.device)
    return z[:,None]==z[None,:],w

def community_change(a,b,profile=False):
    A,X=community(a);B,Y=community(b);ix=torch.triu_indices(len(A),len(A),1,device=a.device)
    x=A[ix[0],ix[1]];y=B[ix[0],ix[1]]
    if profile:return torch.stack((y.double()-x.double(),Y[ix[0],ix[1]].double()-X[ix[0],ix[1]].double()))
    return torch.stack((x.double().mean(),y.double().mean(),(x!=y).double().mean(),(X!=Y).double().mean()))

def shared_params(m):
    # Full last residual stage, restricted Krylov subspace; earlier stages
    # are frozen coordinates, not a claim of complete backbone influence.
    return list(m.layer4.parameters())

def gradients(m,pair,k,params,cost,create=False):
    x,y=pair;ix=torch.linspace(0,len(x)-1,min(2,len(x)),device=x.device).round().long();x=x[ix];y=y[ix]
    g=torch.autograd.grad(F.cross_entropy(m(x,k),y),params,create_graph=create)
    cost["forward_examples"]+=len(x);cost["backward_examples"]+=len(x)
    return g

def dot(a,b):return sum((x*y).sum() for x,y in zip(a,b))
def norm(a):return dot(a,a).sqrt()
def scale(a,v):return [x*v for x in a]

def krylov(m,train,k,evaluation,j,cost,mode):
    params=shared_params(m)
    with torch.enable_grad():
        g=gradients(m,train,k,params,cost,True)
        u=[x.detach() for x in g];v=[x.detach() for x in gradients(m,evaluation,j,params,cost)]
        ng=norm(u)
        if ng<1e-10:return None
        basis=[];H=[];q=scale(u,1/ng)
        for _ in range(4):
            basis.append(q)
            h=[x.detach() for x in torch.autograd.grad(g,params,grad_outputs=q,retain_graph=True)]
            cost["backward_examples"]+=min(2,len(train[0]));H.append(h)
            z=h
            for b in basis:z=[x-dot(z,b)*y for x,y in zip(z,b)]
            nz=norm(z)
            if nz<1e-8:break
            q=scale(z,1/nz)
        K=torch.stack([torch.stack([dot(a,b) for b in H]) for a in basis]).double();K=(K+K.T)/2
        e,Q=torch.linalg.eigh(K);a=torch.stack([dot(b,u) for b in basis]).double()
        b=torch.stack([dot(q,v) for q in basis]).double()
        if mode=="alignment":
            power=(Q.T@a).square()/ng.double().square()
            return torch.stack((power[e>1e-8].sum(),power[e<-1e-8].sum(),e.min(),e.max()))
        # Shift above negative curvature; solve projected symmetric system.
        damping=max(.01,float(-e.min())+.01)
        z=torch.linalg.solve(K+damping*torch.eye(len(K),device=K.device),a)
        approx=[sum(z[i].to(p)*basis[i][j] for i in range(len(z))) for j,p in enumerate(params)]
        hv=torch.autograd.grad(g,params,grad_outputs=approx)
        cost["backward_examples"]+=min(2,len(train[0]))
        residual=norm([x+damping*y-w for x,y,w in zip(hv,approx,u)])/ng
        return torch.stack((-(b@z),residual.double(),e.new_tensor(damping),e.new_tensor(len(z))))

def anchor_split(pair):
    x,y=pair;a=[];b=[]
    for label in y.unique():
        ix=(y==label).nonzero().flatten();a.extend(ix[::2].tolist());b.extend(ix[1::2].tolist())
    if min(len(a),len(b))<2:return None
    return (x[a],y[a]),(x[b],y[b])

def tracin_capture(ex,c,t,r,cost):
    # Actual post-local-training, pre-download checkpoint. Fixed disjoint
    # public-anchor halves per task. This is a bounded anchor-pair TracIn
    # approximation in fixed last-stage parameter coordinates.
    begin=time.monotonic();m=copy.deepcopy(c.model).eval()
    params=shared_params(m);rows={}
    with torch.enable_grad():
        for k in range(t+1):
            a=public(ex,c,k)
            if a is None:continue
            halves=anchor_split(a)
            if halves is None:continue
            x,y=halves
            u=gradients(m,x,k,params,cost);v=gradients(m,y,k,params,cost)
            rows[k]=float(dot(u,v))*float(getattr(ex.args,"local_learning_rate",.005))
    hist=c.signal_history.setdefault("tracin_completed",[])
    hist.append({"round":r,"task":t,"values":rows})
    del hist[:-max(1,int(getattr(ex.args,"sync_bank_age",5)))]
    cost["tracin_capture_seconds"]=time.monotonic()-begin;cost["seconds"]+=cost["tracin_capture_seconds"]

def necessity(m,h,y,k,gen):
    n=len(h)//2
    if n<2 or len(h)-n<2:return None
    p=m.heads[k];rank=(h[:n].abs().mean(0)*p.weight.abs().mean(0)).argsort(descending=True,stable=True)
    random=torch.randperm(h.shape[1],generator=gen).to(h.device)
    base=F.cross_entropy(p(h[n:]),y[n:]);out=[]
    for fraction in (.1,.25,.5):
        j=max(1,int(fraction*h.shape[1]))
        for ix in (rank[:j],random[:j]):
            v=h[n:].clone();v[:,ix]=0;out.append(F.cross_entropy(p(v),y[n:])-base)
    return torch.stack(out)

def kronecker(w):
    # W[o,i,u,v] -> rearranged W[(o,i),(u,v)]; best rank-one
    # factor corresponds to channel mixing times shared spatial filter.
    a=w.detach().double().reshape(w.shape[0]*w.shape[1],-1)
    gram=a.T@a;e=torch.linalg.eigvalsh(gram).clamp_min(0);total=e.sum()
    if total<=1e-15:return None
    return torch.stack(((1-e[-1]/total).clamp_min(0).sqrt(),e[-1].sqrt()))

def fisher_gap(h,p,y,matrices=False):
    h=h.double();p=p.double();e=F.one_hot(y,p.shape[1]).double()-p
    g=(e[:,:,None]*h[:,None,:]).flatten(1);E=g.T@g/len(h)
    C=torch.diag_embed(p)-p[:,:,None]*p[:,None,:]
    M=torch.einsum("nij,nab->iajb",C,h[:,:,None]*h[:,None,:]).reshape(E.shape)/len(h)
    return (E,M) if matrices else torch.stack((relative(E,M),E.trace(),M.trace(),(E-M).norm()))

def label_shift(conf,freq):
    # Minimize squared moment discrepancy plus ridge to uniform simplex.
    # Soft prediction class-conditional means, no access to current labels.
    from scipy.optimize import minimize
    C=np.asarray(conf,dtype=float);f=np.asarray(freq,dtype=float);n=len(f);prior=np.full(n,1/n)
    objective=lambda x:float(np.sum((C@x-f)**2)+.01*np.sum((x-prior)**2))
    z=minimize(objective,prior,method="SLSQP",bounds=[(0,1)]*n,constraints=[{"type":"eq","fun":lambda x:x.sum()-1}],options={"ftol":1e-10,"maxiter":100})
    if not z.success:return None
    s=np.linalg.svd(C,compute_uv=False)
    return z.x,np.linalg.norm(C@z.x-f),float(s[-1]),float(s[0]/max(s[-1],1e-8))

def calibration(p,y,rp,ry,profile=False):
    def vals(p,y):
        conf,pred=p.max(1);return torch.logit(conf.clamp(1e-5,1-1e-5)).double(),(pred==y).double()
    a,b=vals(rp,ry);x,z=vals(p,y)
    if len(a)<4 or b.min()==b.max():return None
    X=torch.stack((torch.ones_like(a),a),1);w=X.new_tensor([0.,1.])
    for _ in range(12):
        q=(X@w).sigmoid();g=X.T@(q-b)/len(a)+.02*(w-X.new_tensor([0.,1.]))
        H=(X.T*(q*(1-q)))@X/len(a)+.02*torch.eye(2,device=X.device)
        w=w-torch.linalg.solve(H,g)
    Z=torch.stack((torch.ones_like(x),x),1);q=(Z@w).sigmoid()
    if profile:
        grid=x.new_tensor([.1,.3,.5,.7,.9])
        curve=(w[0]+w[1]*torch.logit(grid)).sigmoid()
        if profile=="local":
            # Anchor-fitted calibration and genuinely held-out local
            # outcomes are distinct estimands. Do not mix their support.
            return curve,(q-z).mean(),((q-z)**2).mean()
        return curve
    return torch.stack((w[0],w[1],(q-z).mean(),((q-z)**2).mean()))

def conditional_info(a,g,l,y):
    # Within label, fixed reference-independent median bins; then loss
    # strata. Reports discrete CMI and support, not continuous CMI.
    out=[];mass=0
    for label in y.unique():
        mask=y==label
        if mask.sum()<8:continue
        aa=a[mask]>a[mask].median();gg=g[mask]>g[mask].median();ll=l[mask]>l[mask].median()
        for z in (False,True):
            m=ll==z;n=int(m.sum())
            if n<4:continue
            out.append((n,binary_mi(aa[m],gg[m])));mass+=n
    if not mass:return None
    mi=sum(n*v for n,v in out)/mass
    return torch.stack((mi,mi.new_tensor(mass/len(y)),mi.new_tensor(len(out))))

@torch.no_grad()
def extract(name,ex,c,m,groups,t,r,cost,put,d):
    i=NAMES.index(name);ref=ex.anchor if getattr(ex,"tier_a_anchor_ready",False) else None;op=getattr(ex.args,"sync_comparison","default")
    if i==8:
        for stage in range(1,5):
            for j,b in enumerate(getattr(m,"layer"+str(stage))):
                for key in ("conv1","conv2"):
                    w=getattr(b,key).weight;q=kronecker(w);put(f"stage{stage}:{j}:{key}","current",2,"relative",q,w.shape[0] if q is not None else 0)
        return
    if i==3:
        # Complete observed task-pair grid, fixed support masks. Train and
        # evaluate disjoint local halves; one SGD step per source task.
        train={};test={}
        for k,pair in groups.items():
            x,y=pair;n=len(x)//2
            if n>=2:train[k]=(x[:min(n,4)],y[:min(n,4)]);test[k]=(x[n:n+4],y[n:n+4])
        baseline={k:loss(m,p,k,c.batch_size,cost) for k,p in test.items()}
        for a in range(t+1):
            v=None
            if a in train:
                v=copy.deepcopy(m)
                with torch.enable_grad():er_step(v,{a:train[a]},a,c.batch_size,cost,float(getattr(ex.args,"local_learning_rate",.005)))
            for b in range(t+1):
                q=[float(loss(v,test[b],b,c.batch_size,cost)-baseline[b])] if v is not None and b in test else None
                put(f"source{a}:target{b}","current" if b==t else "past",1,"comparison_profile" if op!="default" else "relative",q,len(test[b][0]) if q is not None else 0)
        return
    if i==7:
        # Source-specific pilot head-weight activation ranking. Test all
        # target tasks on held-out data; matched random channel restoration.
        hs={}
        for k,(x,y) in groups.items():
            h=features(m,x,c.batch_size);cost["forward_examples"]+=len(x)
            if len(h)>=4:hs[k]=(h,y)
        for a in range(t+1):
            rank=None
            if a in hs:
                h,y=hs[a];rank=(h[:len(h)//2].abs().mean(0)*m.heads[a].weight.abs().mean(0)).argsort(descending=True,stable=True)
            for b in range(t+1):
                q=None
                if rank is not None and b in hs:
                    h,y=hs[b];h=h[len(h)//2:];y=y[-len(h):];head=m.heads[b];base=F.cross_entropy(head(h),y)
                    gen=torch.Generator().manual_seed(seed(ex.args.seed,a,b,"circuit_control"))
                    random=torch.randperm(h.shape[1],generator=gen).to(h.device);n=max(1,h.shape[1]//4);vals=[]
                    for ix in (rank[:n],random[:n]):
                        z=h.clone();z[:,ix]=0;vals.append(F.cross_entropy(head(z),y)-base)
                    q=torch.stack(vals)
                put(f"source{a}:target{b}","current" if b==t else "past",2,"comparison_profile" if op!="default" else "relative",q,len(h) if q is not None else 0)
        return
    for k in range(t+1):
        group="current" if k==t else "past";pair=groups.get(k);anchor=public(ex,c,k) if ref is not None else None
        q=None;n=0;gen=torch.Generator().manual_seed(seed(ex.args.seed,c.id,k,r,name))
        if i==5:
            hist=[v for v in c.signal_history.get("tracin_completed",[]) if v["round"]<r and k in v["values"]]
            # Zero historical support is explicit; current fixed-pair
            # contribution is separate and never presented as completed history.
            if anchor is not None:
                halves=anchor_split(anchor)
                if halves:
                    with torch.enable_grad():
                        u=gradients(m,halves[0],k,shared_params(m),cost);v=gradients(m,halves[1],k,shared_params(m),cost)
                    current=float(dot(u,v))*float(getattr(ex.args,"local_learning_rate",.005))
                    q=[sum(v["values"][k] for v in hist),len(hist),current];n=len(anchor[0])
                    cost.setdefault("tracin_source_rounds",{})[str(k)]=[v["round"] for v in hist]
        elif i in (0,1,2) and anchor is not None:
            x,y=anchor;halves=anchor_split(anchor)
            if halves:
                train,test=halves
                a=features(ref,train[0],c.batch_size);b=features(m,train[0],c.batch_size);ae=features(ref,test[0],c.batch_size);be=features(m,test[0],c.batch_size)
                cost["forward_examples"]+=2*len(x);ix=columns(a,32);a,b,ae,be=[v[:,ix] for v in (a,b,ae,be)]
                key=f"lineage:{name}:{k}";old=c.signal_history.get(key)
                # Use previous observed anchor state only when consecutive;
                # otherwise use original bootstrap reference.
                if old and old["round"]==r-1:a,ae=old["fit"].to(b),old["eval"].to(be)
                if i==0:q=lineage(a,b,ae,be,op!="default")
                elif i==1:q=differentiation(a,b,ae,be,op!="default")
                else:q=community_change(ae,be,op!="default")
                c.signal_history[key]={"round":r,"fit":b.cpu(),"eval":be.cpu()};n=len(x)
        elif pair is not None:
            x,y=pair;n=len(x)
            if i in (4,9) and n>=4:
                q=krylov(m,(x[:2],y[:2]),k,(x[2:4],y[2:4]),k,cost,"alignment" if i==9 else "influence");n=4
            else:
                encoder=ref if i==11 and ref is not None else m
                h=features(encoder,x,c.batch_size);cost["forward_examples"]+=n;p=encoder.heads[k](h).softmax(1)
                if i==6:q=necessity(m,h,y,k,gen)
                elif i==10:q=fisher_gap(project(torch.cat((h,torch.ones_like(h[:,:1])),1),min(d,8),ex.args,"fisher_gap"),p,y,op!="default")
                elif i==14:
                    g=(p-F.one_hot(y,p.shape[1])).norm(dim=1)*(h.square().sum(1)+1).sqrt();l=-p.gather(1,y[:,None]).clamp_min(1e-12).log().flatten()
                    q=conditional_info(h.norm(dim=1),g,l,y)
                elif anchor is not None and i in (11,12,13):
                    rx,ry=anchor;rh=features(encoder,rx,c.batch_size);cost["forward_examples"]+=len(rx);rp=encoder.heads[k](rh).softmax(1)
                    if i==11:
                        if len(ry.unique())==p.shape[1]:
                            C=torch.stack([rp[ry==j].mean(0) for j in range(p.shape[1])],1).cpu().numpy()
                            z=label_shift(C,p.mean(0).cpu().numpy())
                            if z is not None:
                                prior,res,smin,cond=z;q=[*prior,res,smin,math.log1p(cond)]
                    elif i==12:
                        q=calibration(p,y,rp,ry,"local" if op=="profile_l1" else op!="default")
                        calibration_support=len(ry)
                    else:
                        # Marginal threshold; per-class empirical coverage
                        # is descriptive, missing classes get support zero.
                        if op!="default":
                            scores=1-rp.gather(1,ry[:,None]).flatten()
                            sets=[]
                            for alpha in (.1,.2,.3):
                                rank=math.ceil((len(scores)+1)*(1-alpha))
                                threshold=float(scores.sort().values[rank-1]) if rank<=len(scores) else 1.
                                sets.append(1-p<=threshold)
                            cut=rp.max(1).values.median();confidence=p.max(1).values
                            masks=[(f"class{label}",y==label) for label in range(p.shape[1])]+[("difficulty_low",confidence<=cut),("difficulty_high",confidence>cut)]
                            for tag,mask in masks:
                                support=int(mask.sum())
                                coverage=torch.stack([v[mask,y[mask]].float().mean() for v in sets]) if support else None
                                width=torch.stack([v[mask].float().mean() for v in sets]) if support else None
                                put(f"task_{k}:{tag}:coverage",group,3,"comparison_profile",coverage,support)
                                put(f"task_{k}:{tag}:relative_size",group,3,"comparison_profile",width,support)
                            continue
                        for alpha in (.1,.2):
                            scores=1-rp.gather(1,ry[:,None]).flatten();rank=math.ceil((len(scores)+1)*(1-alpha));threshold=float(scores.sort().values[rank-1]) if rank<=len(scores) else 1.
                            sets=(1-p)<=threshold
                            for label in range(p.shape[1]):
                                mask=y==label;v=None
                                if mask.any():v=torch.stack((sets[mask,label].float().mean(),sets[mask].float().mean()))
                                put(f"task_{k}:alpha{alpha}:class{label}",group,2,"relative",v,int(mask.sum()))
                            # Difficulty is stratified by frozen reference confidence,
                            # not selected after inspecting local labels or coverage.
                            cut=rp.max(1).values.median();confidence=p.max(1).values
                            for tag,mask in (("low",confidence<=cut),("high",confidence>cut)):
                                v=torch.stack((sets[mask,y[mask]].float().mean(),sets[mask].float().mean())) if mask.any() else None
                                put(f"task_{k}:alpha{alpha}:difficulty_{tag}",group,2,"relative",v,int(mask.sum()))
                        continue
        if i in (0,1) and op!="default":
            from .distribution_views import put_distribution
            put_distribution(put,f"task_{k}:heldout_correlation",group,q,op,ex.args)
        elif i==2 and op!="default":
            for j,tag in enumerate(("community_change","edge_change")):
                put(f"task_{k}:{tag}",group,496,"comparison_profile",q[j] if q is not None else None,n if q is not None else 0)
        elif i==12 and op!="default":
            curve=q[0] if q is not None and op=="profile_l1" else q
            put(f"task_{k}:calibration_curve",group,5,"comparison_profile",curve,calibration_support if q is not None else 0)
            if op=="profile_l1":
                for j,tag in enumerate(("calibration_signed_residual","calibration_squared_residual"),1):
                    put(f"task_{k}:{tag}",group,1,"comparison_profile",q[j] if q is not None else None,n if q is not None else 0)
        elif i==13 and op!="default":
            for tag in [f"class{label}" for label in range(c.classes_per_task)]+["difficulty_low","difficulty_high"]:
                for metric in ("coverage","relative_size"):put(f"task_{k}:{tag}:{metric}",group,3,"comparison_profile",None,0)
        elif i==6 and op!="default":
            for j,tag in enumerate(("ranked","random")):put(f"task_{k}:{tag}",group,3,"comparison_profile",q[j::2] if q is not None else None,n if q is not None else 0)
        elif i==10 and op!="default":
            width=(min(d,8)*c.classes_per_task)**2
            for j,tag in enumerate(("empirical_fisher","model_fisher")):put(f"task_{k}:{tag}",group,width,"comparison_psd",q[j].flatten() if q is not None else None,n if q is not None else 0)
        elif i==13:
            for alpha in (.1,.2):
                for label in range(c.classes_per_task):put(f"task_{k}:alpha{alpha}:class{label}",group,2,"relative",None,0)
                for tag in ("low","high"):put(f"task_{k}:alpha{alpha}:difficulty_{tag}",group,2,"relative",None,0)
        elif i==11 and getattr(ex.args,"sync_comparison","default")!="default":
            put(f"task_{k}:prior",group,c.classes_per_task,"tv",q[:c.classes_per_task] if q is not None else None,n if q is not None else 0)
        else:put(f"task_{k}:final",group,c.classes_per_task+3 if i==11 else SIZES[i],"relative",q,n if q is not None else 0)
