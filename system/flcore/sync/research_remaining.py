"""A211–A239 bounded ResNet-18 research probes.
Local observations and reserved anchors only; copied eval-mode models.
Reports contain descriptors, not samples. Nonlinear M2 pooling is a centroid.
All finite-sample measures are descriptive unless separately calibrated.
"""
import math
import numpy as np
import torch
import torch.nn.functional as F
from .extra_signals import features
from .expanded_signals import project
from .research_functional import public,folded
from .research_followup import columns,gain_geometry
from .research_advanced import persistence_curves, rips_bars
from .comparison_registry import PERSISTENCE_CURVE_METRICS
from .graph_statistics import pairwise
from .signals import seed

NAMES=["gauge_canonicalized_drift","singular_vector_leverage","weight_orthogonality_defect","layer_jacobian_transport","restricted_dynamical_isometry","head_parameter_sharpness","searched_decision_boundary","downstream_compensation","pathway_restoration","stimulus_noise_correlation","discrete_pid_imin","local_tangent_geometry","geodesic_distortion","activation_effective_resistance","conditional_domain_classifier","weight_sign_magnitude_coupling","rate_matched_synchrony","reference_partial_transport","reference_gromov_wasserstein","median_of_means_location","huber_reference_location","adaptive_covariance_shrinkage","conditional_permutation_dependence","heldout_projection_drift","bootstrap_descriptor_uncertainty","temporal_extreme_clustering","heldout_regularized_cca","conditional_residual_dependence","persistence_image_profile"]
SIZES=(2,4,2,8,4,3,3,4,3,3,4,4,3,3,3,5,3,3,3,3,3,4,3,3,4,3,3,3,128)

def relative(a,b):
    return (a-b).norm()/(a.norm()+b.norm()).clamp_min(1e-12)

def summary(a):
    return torch.stack((a.mean(),a.std(unbiased=False),a.max()))

def canonical(block):
    # Valid internal gauge only: folded conv1+BN1 -> ReLU -> conv2.
    w,b=folded(block.conv1,block.bn1)
    incoming=torch.cat((w.flatten(1),b[:,None]),1)
    scale=incoming.norm(dim=1)
    # Dead incoming channels contribute zero for every input.
    safe=scale.clamp_min(1e-12)
    outgoing=block.conv2.weight.detach()*scale[None,:,None,None]
    return incoming/safe[:,None],outgoing

def leverage(w,profile=False):
    u,s,v=torch.linalg.svd(w.double(),full_matrices=False)
    rank=min(3,int((s>s.max().clamp_min(1e-12)*1e-6).sum()))
    if not rank:return None
    a=u[:,:rank].square().sum(1)/rank;b=v[:rank].square().sum(0)/rank
    return (a,b) if profile else torch.stack((a.max(),a.square().sum(),b.max(),b.square().sum()))

def orthogonality(w):
    good=w.norm(dim=1)>1e-12
    if good.sum()<2:return None
    a=F.normalize(w[good],dim=1);g=a@a.T
    return torch.stack(((g-torch.eye(len(g),device=g.device)).norm()/math.sqrt(len(g)),good.float().mean()))

def sign_profile(w):
    w=w.flatten();a=w[w>0];b=-w[w<0]
    if not len(a) or not len(b):return None
    q=w.new_tensor([.25,.5,.75])
    return torch.cat((torch.quantile(a,q)-torch.quantile(b,q),torch.stack(((w>0).float().mean(),(w==0).float().mean()))))

def stage_transport(m,x,k,cost,gen,isometry,profile=False):
    # Four orthonormal Rademacher/normal directions in the selected input
    # tangent subspace. JVP uses autodiff; no full Jacobian materialization.
    x=x[:1].detach()
    if not len(x):return None
    def forward(v):
        z=F.relu(m.bn1(m.conv1(v)));out=[]
        for j in range(1,5):
            z=getattr(m,"layer"+str(j))(z);out.append(z.flatten())
        return tuple(out)
    directions=torch.linalg.qr(torch.randn(x.numel(),4,generator=gen).to(x),mode="reduced")[0].T
    values=[]
    with torch.enable_grad():
        for v in directions:
            _,j=torch.autograd.functional.jvp(forward,x,v.reshape_as(x),create_graph=False)
            values.append(j)
            cost["forward_examples"]+=1;cost["backward_examples"]+=2
    mats=[torch.stack([row[j] for row in values]) for j in range(4)]
    if isometry:
        s=torch.linalg.eigvalsh(mats[-1].double()@mats[-1].double().T).clamp_min(0).sqrt()
        if profile:return s
        live=s>1e-8
        return torch.stack((s.mean(),s.max(),live.double().mean(),s[live].log().square().mean() if live.any() else s.new_tensor(0.)))
    # Direct stage JVPs use independent orthonormal directions in each
    # actual stage-input space, in addition to the composed input JVPs.
    gain=torch.stack([a.square().sum()/len(a) for a in mats]).sqrt()
    z=F.relu(m.bn1(m.conv1(x))).detach();cost["forward_examples"]+=1
    local=[]
    for j in range(1,5):
        layer=getattr(m,"layer"+str(j))
        directions=torch.linalg.qr(torch.randn(z.numel(),4,generator=gen).to(z),mode="reduced")[0].T
        row=[]
        with torch.enable_grad():
            for v in directions:
                _,u=torch.autograd.functional.jvp(layer,z,v.reshape_as(z),create_graph=False)
                row.append(u.square().sum());cost["forward_examples"]+=1;cost["backward_examples"]+=2
        local.append(torch.stack(row).mean().sqrt())
        z=layer(z).detach();cost["forward_examples"]+=1
    return torch.cat((gain,torch.stack(local)))

def head_sharpness(h,head,y,cost):
    # Euclidean task-head parameter ball, bias included, three ascent steps.
    w=head.weight.detach();b=head.bias.detach()
    theta=torch.cat((w,b[:,None]),1)
    rho=.03*theta.norm().clamp_min(1e-6)
    z=torch.cat((h,torch.ones_like(h[:,:1])),1)
    loss=lambda q:F.cross_entropy(z@q.T,y)
    base=loss(theta);delta=torch.zeros_like(theta);best=base
    with torch.enable_grad():
        for _ in range(3):
            delta=delta.detach().requires_grad_(True)
            v=loss(theta+delta);g=torch.autograd.grad(v,delta)[0]
            delta=(delta.detach()+rho/2*g/g.norm().clamp_min(1e-12))
            delta=delta*torch.clamp(rho/delta.norm().clamp_min(1e-12),max=1.)
            best=torch.maximum(best,loss(theta+delta).detach())
            cost["backward_examples"]+=len(h);cost["forward_examples"]+=2*len(h)
    return torch.stack((best-base,rho,delta.norm()))

def search_outcome_mass(survival):
    """Five mutually exclusive outcomes: first observed crossing at each
    of four attempted radii, or no crossing by the final attempted radius.
    These are algorithm-specific search outcomes, not exact boundary radii.
    """
    if survival is None:return None
    import torch
    return torch.cat((1-survival[:1],survival[:-1]-survival[1:],survival[-1:]))

def boundary(m,x,y,k,cost,profile=False):
    # Search only initially correctly classified examples; unsuccessful
    # searches are right-censored at maximum searched radius, not zero.
    x=x[:4];y=y[:len(x)];base=m(x,k);cost["forward_examples"]+=len(x)
    good=base.argmax(1)==y
    cost.setdefault("boundary_support",{})[str(k)]={"attempted":len(x),"initial_correct":int(good.sum())}
    if not good.any():return (None,0) if profile else None
    x=x[good];y=y[good];n=len(x);maxrho=.5*math.sqrt(x[0].numel())
    found=torch.full((n,),maxrho,device=x.device);hit=torch.zeros(n,dtype=torch.bool,device=x.device)
    survival=[]
    with torch.enable_grad():
        for frac in (.125,.25,.5,1.):
            rho=maxrho*frac;delta=torch.zeros_like(x)
            for _ in range(3):
                delta=delta.detach().requires_grad_(True)
                p=m(x+delta,k);g=torch.autograd.grad(F.cross_entropy(p,y),delta)[0]
                shape=(n,1,1,1)
                delta=delta.detach()+rho/2*g/g.flatten(1).norm(dim=1).clamp_min(1e-12).reshape(shape)
                delta=delta*torch.clamp(rho/delta.flatten(1).norm(dim=1).clamp_min(1e-12),max=1.).reshape(shape)
                cost["forward_examples"]+=n;cost["backward_examples"]+=n
            with torch.no_grad():
                crossed=m(x+delta,k).argmax(1)!=y;cost["forward_examples"]+=n
                found=torch.where(crossed,torch.minimum(found,delta.flatten(1).norm(dim=1)),found);hit|=crossed
                survival.append((~hit).float().mean())
    if profile:return torch.stack(survival),n
    return torch.stack((found.mean()/maxrho,hit.float().mean(),good.float().mean()))

def stages(m,x,k,cost,ablate=False,restore=None):
    z=F.relu(m.bn1(m.conv1(x)));out=[]
    for j in range(1,5):
        z=getattr(m,"layer"+str(j))(z)
        if j==1 and ablate:z=z.clone();z[:,::4]=0
        if j==4 and restore is not None:
            target,idx=restore;z=z.clone();z[:,idx]=target[:,idx]
        out.append(z)
    cost["forward_examples"]+=len(x)
    return out,m.heads[k](m.avgpool(z).flatten(1))

def compensation(m,x,y,k,cost,restore,gen):
    x=x[:8];y=y[:len(x)]
    clean,p=stages(m,x,k,cost);bad,b=stages(m,x,k,cost,True)
    if not restore:
        return torch.stack([relative(a,z) for a,z in zip(clean,bad)])
    mid=len(x)//2
    if mid<2 or len(x)-mid<2:return None
    rank=(clean[-1][:mid]-bad[-1][:mid]).square().mean((0,2,3)).argsort(descending=True,stable=True)
    n=max(1,len(rank)//4);random=torch.randperm(len(rank),generator=gen).to(x.device)
    base=F.cross_entropy(b[mid:],y[mid:]);cleanloss=F.cross_entropy(p[mid:],y[mid:])
    out=[]
    for idx in (rank[:n],random[:n]):
        # Restoration intervenes only on selected channels on held-out rows.
        _,v=stages(m,x[mid:],k,cost,True,(clean[-1][mid:],idx))
        out.append(base-F.cross_entropy(v,y[mid:]))
    return torch.stack((base-cleanloss,*out))

def views(x):
    # Deterministic matched stimulus views, no augmentation RNG dependence.
    return (x,x.flip(-1),F.pad(x,(1,0,0,0),mode="reflect")[...,:x.shape[-1]],x+.05)

def pid(a,b,y):
    # Williams-Beer I_min on discrete sources/target; not unique PID.
    a=a.long();b=b.long();y=y.long()
    def specific(z,label):
        p=torch.bincount(z[y==label],minlength=int(z.max())+1).double();p=p/p.sum()
        q=torch.bincount(z,minlength=len(p)).double();q=q/q.sum()
        return (p*(p.clamp_min(1e-12).log()-q.clamp_min(1e-12).log())).sum()
    A=B=J=R=0.
    for label in y.unique():
        weight=float((y==label).float().mean())
        u,v,w=[float(specific(z,label)) for z in (a,b,2*a+b)]
        A+=weight*u;B+=weight*v;J+=weight*w;R+=weight*min(u,v)
    return np.maximum(0.,[R,A-R,B-R,J-A-B+R])

def tangent_geometry(h,profile=False):
    if len(h)<8:return None
    h=h[:24].double();dist=torch.cdist(h,h);dist.fill_diagonal_(float("inf"))
    ix=dist.argsort(dim=1,stable=True)[:,:5];bases=[];ranks=[];anis=[]
    for row in ix:
        a=h[row]-h[row].mean(0);_,s,v=torch.linalg.svd(a,full_matrices=False)
        rank=min(2,int((s>s.max().clamp_min(1e-12)*1e-6).sum()))
        if rank<2:return None
        bases.append(v[:2]);ranks.append(s.square().sum()/s[0].square());anis.append(s[1]/s[0])
    overlap=torch.stack([(bases[i]@bases[int(j[0])].T).square().sum()/2 for i,j in enumerate(ix)])
    if profile:return torch.stack((torch.stack(ranks),torch.stack(anis),overlap))
    return torch.stack((torch.stack(ranks).mean(),torch.stack(anis).mean(),overlap.mean(),overlap.std(unbiased=False)))

def geodesic(h):
    from scipy.sparse.csgraph import shortest_path
    from scipy.sparse import csr_matrix
    a=pairwise(h[:24].double().cpu().numpy());n=len(a)
    if n<8:return None
    b=a.copy();np.fill_diagonal(b,np.inf)
    edge=np.zeros_like(a,dtype=bool)
    for i in range(n):edge[i,np.argsort(b[i],kind="stable")[:4]]=True
    edge|=edge.T
    ii,jj=np.nonzero(edge);g=csr_matrix((np.maximum(a[ii,jj],1e-12),(ii,jj)),shape=(n,n))
    d=shortest_path(g,directed=False);mask=np.triu(np.ones_like(a,bool),1)&(a>1e-10);good=mask&np.isfinite(d)
    if not good.any():return None
    ratio=d[good]/a[good]
    return [ratio.mean(),np.quantile(ratio,.9),good.sum()/max(1,mask.sum())]

def resistance(z,matrix=False):
    if len(z)<4:return None
    z=z.double()-z.double().mean(0);u=F.normalize(z,dim=0)
    w=(u.T@u).abs();w.fill_diagonal_(0.)
    # Fixed weak complete-graph connection avoids arbitrary disconnected infinities.
    w=w+.01*(1-torch.eye(len(w),device=w.device));L=torch.diag(w.sum(1))-w
    p=torch.linalg.pinv(L,hermitian=True);r=(p.diag()[:,None]+p.diag()[None,:]-2*p).clamp_min(0)
    if matrix:return r.flatten()
    ix=torch.triu_indices(len(w),len(w),1,device=w.device)
    return summary(r[ix[0],ix[1]])

def split(x,y,gen):
    # Stratified independent local/reference discovery/evaluation indices.
    a=[];b=[]
    for label in y.unique():
        ix=(y==label).nonzero().flatten();ix=ix[torch.randperm(len(ix),generator=gen).to(ix.device)];m=len(ix)//2
        a.extend(ix[:m].tolist());b.extend(ix[m:].tolist())
    return torch.tensor(a,dtype=torch.long,device=x.device),torch.tensor(b,dtype=torch.long,device=x.device)

def conditional_classifier(z,y,ref,ry,gen):
    vals=[]
    for label in y.unique():
        a=z[y==label];b=ref[ry==label];n=min(len(a),len(b))
        if n<4:continue
        a=a[torch.randperm(len(a),generator=gen)[:n].to(a.device)]
        b=b[torch.randperm(len(b),generator=gen)[:n].to(b.device)];m=n//2
        train=torch.cat((a[:m],b[:m])).double();mu=train.mean(0);sd=train.std(0,unbiased=False).clamp_min(.05)
        design=lambda x:torch.cat(((x.double()-mu)/sd,torch.ones_like(x[:,:1],dtype=torch.double)),1)
        X=design(train);target=X.new_tensor([1.]*m+[-1.]*m)
        w=torch.linalg.solve(X.T@X+.5*torch.eye(X.shape[1],device=X.device),X.T@target)
        p=design(a[m:])@w;q=design(b[m:])@w
        auc=((p[:,None]>q).double()+.5*(p[:,None]==q)).mean()
        acc=((p>0).double().mean()+(q<=0).double().mean())/2
        vals.append(torch.stack((auc,acc)))
    if not vals:return None
    v=torch.stack(vals)
    return torch.cat((v.mean(0),v.new_tensor([len(vals)/max(1,len(y.unique()))])))

def partial_transport(a,b,fraction):
    from scipy.optimize import linprog
    C=np.sqrt(((a[:,None]-b[None,:])**2).sum(2));m,n=C.shape
    A=np.zeros((m+n,m*n))
    for i in range(m):A[i,i*n:(i+1)*n]=1
    for j in range(n):A[m+j,j::n]=1
    r=linprog(C.ravel(),A_ub=A,b_ub=np.r_[np.full(m,1/m),np.full(n,1/n)],A_eq=np.ones((1,m*n)),b_eq=[fraction],bounds=(0,None),method="highs")
    if not r.success:raise ArithmeticError("partial transport failed")
    return r.fun/fraction

def gw(a,b):
    # Squared-loss GW, uniform equal sizes, deterministic Frank-Wolfe with
    # exact line search; local optimum, no global optimality claim.
    from scipy.optimize import linear_sum_assignment
    A=pairwise(a);B=pairwise(b);n=len(A)
    const=(A*A).mean()+(B*B).mean()
    objective=lambda T:max(0.,float(const-2*np.sum((A@T@B)*T)))
    best=float("inf")
    for start in (np.ones((n,n))/n**2,np.eye(n)/n,np.eye(n)[:,::-1]/n):
        T=start.copy()
        for _ in range(20):
            G=-4*A@T@B;ii,jj=linear_sum_assignment(G);S=np.zeros_like(T);S[ii,jj]=1/n
            D=S-T;linear=float(np.sum(G*D));quad=float(-2*np.sum((A@D@B)*D))
            alpha=min((0.,1.,float(np.clip(-linear/(2*quad),0,1)) if quad>1e-15 else 0.),key=lambda v:linear*v+quad*v*v)
            if alpha<1e-8:break
            T=T+alpha*D
        best=min(best,objective(T))
    return math.sqrt(best)

def mom(z,gen):
    if len(z)<6:return None
    ix=torch.randperm(len(z),generator=gen).to(z.device)
    return torch.stack([v.mean(0) for v in torch.tensor_split(z[ix],3)]).median(0).values

def huber(z):
    mu=z.median(0).values
    for _ in range(20):
        w=(1.345/(z-mu).abs().clamp_min(1e-8)).clamp_max(1.)
        mu=(w*z).sum(0)/w.sum(0).clamp_min(1e-8)
    return mu

def oas(z):
    z=z.double()-z.double().mean(0);n,p=z.shape
    S=z.T@z/n;mu=S.trace()/p;alpha=S.square().mean()
    den=(n+1)*(alpha-mu.square()/p)
    shrink=torch.where(den>1e-15,((alpha+mu.square())/den.clamp_min(1e-15)).clamp(0,1),torch.ones_like(den))
    return (1-shrink)*S+shrink*mu*torch.eye(p,device=z.device),shrink

def rank(a):
    return ((a[:,None]>a[None,:]).double()+.5*(a[:,None]==a[None,:])).mean(1)

def corr(a,b):
    a=a-a.mean();b=b-b.mean();return (a*b).sum()/(a.norm()*b.norm()).clamp_min(1e-12)

def conditional_permutation(a,b,y,gen):
    rows=[]
    for label in y.unique():
        x=rank(a[y==label]);z=rank(b[y==label])
        if len(x)<4:continue
        obs=corr(x,z).square();null=torch.stack([corr(x,z[torch.randperm(len(z),generator=gen).to(z.device)]).square() for _ in range(16)])
        rows.append(torch.stack((obs,null.mean(),obs-null.mean())))
    return torch.stack(rows).mean(0) if rows else None

def cca(a,b,ra,rb,profile=False):
    # Fit canonical directions on paired reserved reference views; evaluate
    # on different local paired views, with fixed ridge and no local tuning.
    if min(len(a),len(ra))<4:return None
    x,y=ra.double(),rb.double();m=len(x);u,v=x.mean(0),y.mean(0);x=x-u;y=y-v
    def white(z):
        e,Q=torch.linalg.eigh(z.T@z/m+.1*torch.eye(z.shape[1],device=z.device))
        return (Q/e.sqrt())@Q.T
    A,B=white(x),white(y);U,s,V=torch.linalg.svd(A@(x.T@y/m)@B)
    k=min(4,len(s)) if profile else 2
    x=(a.double()-u)@A@U[:,:k];y=(b.double()-v)@B@V[:k].T
    if profile:
        if ((x-x.mean(0)).norm(dim=0)<=1e-12).any() or ((y-y.mean(0)).norm(dim=0)<=1e-12).any():return None
        return torch.cat((s[:k],torch.stack([corr(x[:,j],y[:,j]) for j in range(k)])))
    return torch.stack((s[:2].mean(),corr(x[:,0],y[:,0]),corr(x[:,1],y[:,1])))

def persistence_image(h):
    if len(h)<8:return None
    h=h[:16].double();h=h-h.mean(0);scale=h.square().sum(1).mean().sqrt()
    if scale<=1e-12:return None
    bars=rips_bars(pairwise((h/scale).cpu().numpy()));grid=np.linspace(0,4,8);a,b=np.meshgrid(grid,grid,indexing="ij");out=[]
    for k in (0,1):
        z=np.zeros_like(a)
        for birth,death in bars[k]:
            life=death-birth;z+=life*np.exp(-((a-birth)**2+(b-life)**2)/(2*.35**2))
        out.extend((z/len(h)).flatten())
    return out

@torch.no_grad()
def extract(name,ex,c,m,groups,t,r,cost,put,d):
    i=NAMES.index(name);ref=ex.anchor if getattr(ex,"tier_a_anchor_ready",False) else None;op=getattr(ex.args,"sync_comparison","default")
    if i in (0,1,2,15):
        for stage in range(1,5):
            for j,block in enumerate(getattr(m,"layer"+str(stage))):
                key=f"stage_{stage}:block_{j}";q=None;n=0
                if i==0:
                    if ref is not None:
                        a,b=canonical(block);u,v=canonical(getattr(ref,"layer"+str(stage))[j])
                        q=torch.stack((relative(a,u),relative(b,v),relative(block.conv1.weight,getattr(ref,"layer"+str(stage))[j].conv1.weight)));n=a.shape[0]
                    # Only first two components canonical; raw displacement is
                    # an audit diagnostic, not part of the selection distance.
                    if q is not None:cost.setdefault("gauge_raw_displacement",{})[key]=float(q[-1]);q=q[:2]
                else:
                    w=block.conv1.weight.detach().flatten(1);w=w[columns(w.T,16)]
                    n=len(w)
                    q=leverage(w,op!="default") if i==1 else orthogonality(w) if i==2 else sign_profile(w)
                if i==1 and op!="default":
                    width=getattr(ex.args,"sync_research_quantiles",21)
                    for j,tag in enumerate(("left","right")):
                        v=q[j] if q is not None else None
                        put(key+":"+tag,"current",width,"comparison_quantile_grid",torch.quantile(v,torch.linspace(0,1,width,device=v.device,dtype=v.dtype)) if v is not None else None,len(v) if v is not None else 0)
                elif i==15 and op!="default":
                    values=w.flatten()
                    if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile"):
                        from .distribution_views import put_distribution
                        for tag,v in (("positive",values[values>0]),("negative",-values[values<0])):
                            put_distribution(put,key+":"+tag,"current",v,op,ex.args,cost=cost)
                    else:
                        mass=torch.stack(((values<0).float().mean(),(values==0).float().mean(),(values>0).float().mean()))
                        put(key+":sign_mass","current",3,"tv",mass,len(values))
                else:put(key,"current",SIZES[i],"relative",q,n if q is not None else 0)
        return
    for k in range(t+1):
        group="current" if k==t else "past";q=None;n=0;pair=groups.get(k)
        anchor=public(ex,c,k) if ref is not None else None
        gen=torch.Generator().manual_seed(seed(ex.args.seed,c.id,k,r,name))
        if pair is not None and (i not in (14,17,18,19,20,21,23,24,25,26,27) or ref is not None):
            x,y=pair;n=len(x)
            if i in (3,4):
                fixed=torch.Generator().manual_seed(seed(ex.args.seed,k,"stage_jvp"))
                q=stage_transport(m,x,k,cost,fixed,i==4,i==4 and op!="default");n=1
            elif i==6:
                if op!="default":q,n=boundary(m,x,y,k,cost,True)
                else:q=boundary(m,x,y,k,cost);n=min(n,4)
            elif i in (7,8):
                q=compensation(m,x,y,k,cost,i==8,gen);n=min(n,8)
                consumed=n;n=n-n//2 if i==8 else n
                cost.setdefault("estimator_observations",{})[str(k)]={"consumed_after_cap":consumed,"evaluation":n,"internal_cap":8}
            else:
                encoder=ref if i in (14,17,18,19,20,21,23,24,25,26,27) and ref is not None else m
                h=features(encoder,x,c.batch_size);cost["forward_examples"]+=n
                z=project(h,d,ex.args,"remaining_features")
                p=m.heads[k](h).softmax(1) if encoder is m else encoder.heads[k](h).softmax(1)
                g=(p-F.one_hot(y,p.shape[1])).norm(dim=1)*(h.square().sum(1)+1).sqrt()
                loss=-p.gather(1,y[:,None]).clamp_min(1e-12).log().flatten()
                if i==5:q=head_sharpness(h,m.heads[k],y,cost)
                elif i==9:
                    hs=torch.stack([features(m,v,c.batch_size)[:,columns(h,d)] for v in views(x)])
                    cost["forward_examples"]+=4*n
                    noise=(hs-hs.mean(0)).reshape(-1,hs.shape[-1]);signal=hs.mean(0);signal=signal-signal.mean(0)
                    C=noise.T@noise/len(noise);B=signal.T@signal/len(signal)
                    u=F.normalize(noise,dim=0);R=u.T@u;R.fill_diagonal_(0.)
                    q=torch.stack((C,B)) if op!="default" else torch.stack((C.trace(),B.trace(),R.abs().mean()))
                elif i==10:q=pid(h.norm(dim=1)>h.norm(dim=1).median(),g>g.median(),p.argmax(1)!=y) if n>=8 else None
                elif i==11:
                    q=tangent_geometry(h,op!="default");n=min(n,24)
                    cost.setdefault("estimator_observations",{})[str(k)]={"consumed_after_cap":n,"internal_cap":24}
                elif i==12:q=geodesic(h)
                elif i==13:q=resistance(z,getattr(ex.args,"sync_comparison","default")=="resistance_matrix")
                elif i==16:
                    a=(h[:,columns(h,d)]>1e-6).double();rate=a.mean(0);v=a.T@a/n-rate[:,None]*rate[None,:]
                    ix=torch.triu_indices(len(rate),len(rate),1,device=h.device)
                    off=v[ix[0],ix[1]]
                    q=off if op!="default" else torch.stack((off.mean(),off.abs().mean(),off.square().mean().sqrt()))
                elif i==19:
                    v=mom(z,gen)
                    if v is not None:
                        scale=1.4826*(z-z.median(0).values).abs().median(0).values
                        q=torch.cat((v,scale)) if op!="default" else v
                elif i==21 and n>=3:
                    C,shrink=oas(z)
                    q=C.flatten() if getattr(ex.args,"sync_comparison","default")!="default" else torch.stack((C.trace(),torch.linalg.eigvalsh(C).max(),C.norm(),shrink))
                elif i==22:q=conditional_permutation(h.norm(dim=1),g,y,gen)
                elif i==27:
                    # Held-out residual dependence after class-specific fits.
                    a,b=split(z,y,gen);rows=[]
                    for label in y.unique():
                        aa=a[y[a]==label];bb=b[y[b]==label]
                        if len(aa)<2 or len(bb)<2:continue
                        u=z[bb]-z[aa].mean(0);v=loss[bb]-loss[aa].mean()
                        rows.extend([(u[j],v[j]) for j in range(len(bb))])
                    if len(rows)>=4:
                        u=torch.stack([a for a,b in rows]);v=torch.stack([b for a,b in rows])
                        q=summary(torch.stack([corr(u[:,j].square(),v).abs() for j in range(u.shape[1])]))
                elif i==28:
                    q=persistence_curves(h,op) if op in PERSISTENCE_CURVE_METRICS else persistence_image(h)
                    if op in PERSISTENCE_CURVE_METRICS:n=min(n,16)
                elif anchor is not None:
                    rx,ry=anchor;rh=features(encoder,rx,c.batch_size);cost["forward_examples"]+=len(rx)
                    rz=project(rh,d,ex.args,"remaining_features")
                    if i==14:q=conditional_classifier(z,y,rz,ry,gen)
                    elif i in (17,18):
                        nn=min(12,n,len(rx));a=h[torch.randperm(n,generator=gen)[:nn].to(h.device)].double();b=rh[torch.randperm(len(rx),generator=gen)[:nn].to(h.device)].double()
                        scale=(b-b.mean(0)).square().sum(1).mean().sqrt()
                        if nn>=4 and scale>1e-12:
                            a=(a/scale).cpu().numpy();b=(b/scale).cpu().numpy()
                            if i==17:q=[partial_transport(a,b,f) for f in (.5,.75,1.)]
                            else:q=[gw(a,b),float(pairwise(a).mean()),float(pairwise(b).mean())]
                    elif i==20:
                        mu=rz.mean(0);sd=rz.std(0,unbiased=False).clamp_min(.05)
                        u=(z-mu)/sd;q=huber(u)
                        if op!="default":q=torch.cat((q,1.4826*(u-u.median(0).values).abs().median(0).values))
                    elif i==23:
                        a,b=split(z,y,gen);u,v=split(rz,ry,gen)
                        if min(len(a),len(b),len(u),len(v))>=2:
                            direction=z[a].mean(0)-rz[u].mean(0);idx=direction.abs().argsort(descending=True)[:max(1,d//4)]
                            w=torch.zeros_like(direction);w[idx]=direction[idx];w=F.normalize(w,dim=0)
                            q=torch.stack(((z[b]@w-rz[v].mean(0)@w).mean(),(z[b]@w).std(unbiased=False),(rz[v]@w).std(unbiased=False)))
                    elif i==24:
                        if min(n,len(rz))>=4:
                            delta=lambda a,b:(a.mean(0)-b.mean(0)).norm()
                            vals=[]
                            for _ in range(32):
                                aa=torch.randint(n,(n,),generator=gen).to(z.device);bb=torch.randint(len(rz),(len(rz),),generator=gen).to(z.device)
                                vals.append(delta(z[aa],rz[bb]))
                            vals=torch.stack(vals);effect=delta(z,rz);se=vals.std(unbiased=False)
                            q=torch.stack((effect,se,torch.quantile(vals,.95)-torch.quantile(vals,.05),effect/(se+.05)))
                    elif i==25:
                        rp=encoder.heads[k](rh).softmax(1)
                        rg=(rp-F.one_hot(ry,rp.shape[1])).norm(dim=1)*(rh.square().sum(1)+1).sqrt()
                        rate=float((g>torch.quantile(rg,.9)).float().mean());event=float(rate>.25)
                        key=f"extreme_cluster:{k}";old=c.signal_history.get(key)
                        if old is not None and old["round"]==r:prev=old["prev"];run=old["run"]
                        else:
                            prev=old["event"] if old is not None and old["round"]==r-1 else None
                            run=(old["run"]+1 if prev else 1) if event else 0
                        c.signal_history[key]={"round":r,"event":event,"prev":prev,"run":run}
                        q=[rate,event,run/10]
                    elif i==26:
                        b=project(features(encoder,x.flip(-1),c.batch_size),d,ex.args,"remaining_features")
                        rb=project(features(encoder,rx.flip(-1),c.batch_size),d,ex.args,"remaining_features")
                        cost["forward_examples"]+=n+len(rx);q=cca(z,b,rz,rb,op in ("cca_profile_l2","profile_l1"))
        if i==4 and op!="default":
            put(f"task_{k}:singular_spectrum",group,4,"comparison_profile",q,n if q is not None else 0);continue
        if i==10 and op!="default":
            total=float(np.sum(q)) if q is not None else 0.
            put(f"task_{k}:pid_composition",group,4,"tv",q/total if total>1e-12 else None,n if total>1e-12 else 0)
            put(f"task_{k}:pid_information",group,1,"relative",[total] if q is not None else None,n if q is not None else 0)
            continue
        if i==11 and op!="default":
            from .distribution_views import put_distribution
            for j,tag in enumerate(("rank","anisotropy","neighbor_overlap")):put_distribution(put,f"task_{k}:tangent_{tag}",group,q[j] if q is not None else None,op,ex.args)
            continue
        if i==16 and op!="default":
            put(f"task_{k}:synchrony_pairs",group,d*(d-1)//2,"comparison_profile",q,n if q is not None else 0);continue
        if i==6 and op!="default":
            if op in ("profile_l1","profile_slope"):
                put(f"task_{k}:search_survival",group,4,"comparison_profile",q,n if q is not None else 0)
            else:
                put(f"task_{k}:search_outcomes",group,5,"tv",search_outcome_mass(q),n if q is not None else 0)
            continue
        if i==3 and op!="default":
            for j,tag in enumerate(("composed","direct")):
                put(f"task_{k}:{tag}",group,4,"comparison_profile",q[4*j:4*j+4] if q is not None else None,n if q is not None else 0)
            continue
        if i==17 and op!="default":
            put(f"task_{k}:partial_transport",group,3,"comparison_profile",q,n if q is not None else 0);continue
        if i==23 and op!="default":
            # Compare the signed held-out effect using the pooled local/reference
            # within-window scale, not the discovery-fit direction coordinates.
            v=torch.stack((q[0],((q[1]**2+q[2]**2)/2).sqrt())) if q is not None else None
            put(f"task_{k}:heldout_effect",group,2,"comparison_location_scale",v,n if v is not None else 0);continue
        if i==9 and op!="default":
            for j,tag in enumerate(("noise","signal")):put(f"task_{k}:{tag}",group,d*d,"comparison_psd",q[j].flatten() if q is not None else None,n if q is not None else 0)
            continue
        if i in (19,20) and op!="default":
            put(f"task_{k}:robust",group,2*d,"comparison_location_scale",q,n if q is not None else 0);continue
        if i==8 and op!="default":
            put(f"task_{k}:restoration",group,3,"comparison_profile",q,n if q is not None else 0);continue
        if i==26 and op=="profile_l1":
            width=min(4,d)
            for idx,tag in enumerate(("reference_singular_values","heldout_correlations")):
                put(f"task_{k}:{tag}",group,width,"comparison_profile",
                    q[idx*width:(idx+1)*width] if q is not None else None,n if q is not None else 0)
            continue
        if i==28 and op in PERSISTENCE_CURVE_METRICS:
            width=132 if op=="persistence_landscape" else 66
            put(f"task_{k}:persistence",group,width,PERSISTENCE_CURVE_METRICS[op],q,n if q is not None else 0)
            continue
        matrix=i==13 and getattr(ex.args,"sync_comparison","default")=="resistance_matrix"
        covview=i==21 and getattr(ex.args,"sync_comparison","default")!="default"
        put(f"task_{k}:remaining",group,d*d if matrix or covview else 2*min(4,d) if i==26 and getattr(ex.args,"sync_comparison","default")=="cca_profile_l2" else d if i in (19,20) else SIZES[i],"comparison_resistance" if matrix else "comparison_psd" if covview else "relative",q,n if q is not None else 0)
