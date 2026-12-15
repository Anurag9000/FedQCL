"""Small, bounded advanced probes; model-dependent descriptive statistics.

No full-dimensional density estimate or inferential p-value is claimed.
All calculations run on local observations or reserved ordered public probes.
"""
from itertools import combinations
import math
import numpy as np
import torch
import torch.nn.functional as F

def rips_bars(distance):
    """Exact finite H0/H1 persistence of <=16 vertices, Z/2 coefficients.

    Include all edges and triangles. Sort equal filtrations by dimension to
    guarantee face precedence. Return finite positive-lifetime intervals only.
    """
    d=np.asarray(distance,dtype=float)
    n=len(d)
    if d.shape!=(n,n) or not 2<=n<=16 or not np.isfinite(d).all() or np.any(d<0) or not np.allclose(d,d.T) or not np.allclose(np.diag(d),0):
        raise ValueError("invalid Rips distance")
    simplices=[(0.,0,(i,)) for i in range(n)]
    simplices.extend((float(d[i,j]),1,(i,j)) for i,j in combinations(range(n),2))
    simplices.extend((float(max(d[i,j],d[i,k],d[j,k])),2,(i,j,k)) for i,j,k in combinations(range(n),3))
    simplices.sort()
    index={s[2]:i for i,s in enumerate(simplices)}
    reduced={};bars={0:[],1:[]}
    for j,(death,dim,vertices) in enumerate(simplices):
        column=0
        if dim:
            for face in combinations(vertices,dim):column ^= 1<<index[face]
        while column:
            low=column.bit_length()-1
            if low in reduced:column ^= reduced[low]
            else:
                reduced[low]=column
                birth,degree,_=simplices[low]
                if degree in bars and death>birth+1e-10:bars[degree].append((birth,death))
                break
    return bars

def persistence_profile(h):
    if len(h)<8:return None
    h=h[:16].detach().double()
    h=h-h.mean(0)
    scale=h.norm(dim=1).square().mean().sqrt()
    if scale<=1e-12:return None
    d=torch.cdist(h/scale,h/scale).cpu().numpy()
    np.fill_diagonal(d,0.)
    bars=rips_bars(d)
    out=[]
    for k in (0,1):
        life=[b-a for a,b in bars[k]]
        # Count normalized by number of sampled points, not raw sample count.
        out.extend([len(life)/len(h),sum(life)/len(h),max(life,default=0.)])
    return out

def graph_energy(h,y):
    if len(h)<8 or y.unique().numel()<2:return None
    h=h[:32].detach().double();y=y[:len(h)]
    if y.unique().numel()<2:return None
    n=len(h);d=torch.cdist(h,h);d.fill_diagonal_(float("inf"))
    idx=d.topk(min(4,n-1),largest=False).indices
    adj=torch.zeros((n,n),dtype=h.dtype,device=h.device)
    adj.scatter_(1,idx,1.);adj=torch.maximum(adj,adj.T)
    deg=adj.sum(1);inv=deg.rsqrt()
    lap=torch.eye(n,dtype=h.dtype,device=h.device)-inv[:,None]*adj*inv[None,:]
    eig,u=torch.linalg.eigh(lap)
    signal=F.one_hot(y).double()
    signal=signal-signal.mean(0)
    energy=(u.T@signal).square().sum(1)
    total=energy.sum()
    if total<=1e-12:return None
    low=energy[eig<=.5].sum()/total
    high=energy[eig>1.5].sum()/total
    return torch.stack(((energy*eig.clamp(0,2)).sum()/total,low,high))

def dhsic(kernels):
    """Biased joint-independence V-statistic; no test calibration implied."""
    if len(kernels)<3:raise ValueError("at least three kernels")
    stack=torch.stack(kernels)
    return (stack.prod(0).mean()-2*stack.mean(2).prod(0).mean()+stack.mean((1,2)).prod()).clamp_min(0)

def lancaster(kernels):
    """Squared RKHS norm of the empirical Lancaster three-way interaction."""
    if len(kernels)!=3:raise ValueError("Lancaster needs three kernels")
    c=[k-k.mean(0,keepdim=True)-k.mean(1,keepdim=True)+k.mean() for k in kernels]
    return (c[0]*c[1]*c[2]).mean().clamp_min(0)

def joint_dependence(h,seed_value,mode="dhsic"):
    if len(h)<12:return None
    x=h[:48].detach().double()
    rng=torch.Generator().manual_seed(seed_value)
    proj=torch.randn((x.shape[1],3),generator=rng,dtype=x.dtype).to(x.device)
    z=x@proj/math.sqrt(x.shape[1]);kernels=[]
    for j in range(3):
        d=(z[:,j,None]-z[None,:,j]).abs()
        nz=d[d>1e-12]
        if not len(nz):return None
        kernels.append(torch.exp(-.5*(d/nz.median())**2))
    statistic=lancaster if mode=="lancaster" else dhsic
    observed=statistic(kernels)
    null=[]
    for _ in range(8):
        perm=[kernels[0]]
        for k in kernels[1:]:
            idx=torch.randperm(len(z),generator=rng).to(z.device);perm.append(k[idx][:,idx])
        null.append(statistic(perm))
    ref=torch.stack(null)
    return torch.stack((observed,ref.mean(),observed-ref.mean()))

def coding_gain(h,y,classes):
    """Held-out predictive log-score gain; not an exact MI estimator."""
    if len(h)<12:return None
    n=len(h)//2
    x=h.detach().double();target=F.one_hot(y,classes).double()
    if y[:n].unique().numel()<2:return None
    # Deterministically subsample aligned feature coordinates; fit on train half.
    idx=torch.linspace(0,x.shape[1]-1,min(16,x.shape[1]),device=x.device).round().long()
    x=x[:,idx];center=x[:n].mean(0);scale=x[:n].std(0,unbiased=False).clamp_min(1e-6)
    z=(x-center)/scale;z=z.clamp(-10,10)
    z=torch.cat((torch.ones_like(z[:,:1]),z),dim=1)
    penalty=torch.eye(z.shape[1],dtype=z.dtype,device=z.device);penalty[0,0]=1e-6
    coef=torch.linalg.solve(z[:n].T@z[:n]+penalty,z[:n].T@target[:n])
    prior=(target[:n].sum(0)+1)/(n+classes)
    # Fixed log-prior offset; a bounded least-squares score gives portable
    # probabilistic predictions through softmax, not a calibrated posterior.
    logits=z[n:]@coef+prior.log()
    base=-prior.log()[y[n:]].mean();loss=F.cross_entropy(logits,y[n:])
    return torch.stack((base,loss,base-loss,(logits.argmax(1)==y[n:]).double().mean()))

def procrustes(h,reference):
    if h.shape!=reference.shape or len(h)<4:return None
    a=h.detach().double();b=reference.detach().double()
    a=a-a.mean(0);b=b-b.mean(0)
    na=a.norm();nb=b.norm()
    if min(na,nb)<=1e-12:return None
    # Nuclear norm of cross-product via compact row-space factors.
    a=a/na;b=b/nb
    # For equal feature dimension, singular values of A^T B equal those
    # of diag(sa) Ua^T Ub diag(sb), using the left singular vectors.
    ua,sa,_=torch.linalg.svd(a,full_matrices=False)
    ub,sb,_=torch.linalg.svd(b,full_matrices=False)
    cross=sa[:,None]*(ua.T@ub)*sb[None,:]
    opt=(2-2*torch.linalg.svdvals(cross).sum()).clamp_min(0).sqrt()
    ka=a@a.T;kb=b@b.T
    cka=(ka*kb).sum()/(ka.norm()*kb.norm()).clamp_min(1e-12)
    return torch.stack((opt,(1-cka).clamp(0,1)))

def variogram(z):
    if min(z.shape[-2:])<=4:return None
    v=z.detach().double()
    scale=v.var((-2,-1),unbiased=False).mean()
    if scale<=1e-12:return None
    out=[]
    for lag in (1,2,4):
        out.extend([.5*(v[...,lag:,:]-v[...,:-lag,:]).square().mean()/scale,
                    .5*(v[...,:,lag:]-v[...,:,:-lag]).square().mean()/scale])
    return torch.stack(out)

def acquisition(model,x,y,k,batch,mode,cost):
    """Adaptive expensive sample acquisition; independent disjoint pilot.

    Gate on mean max confidence and its standard error. Never change the
    meaning of the reported perturbation effect with acquisition level.
    """
    if len(x)<6:return None,0
    with torch.no_grad():
        pilot=model(x[:4],k).softmax(-1).max(1).values
        cost["forward_examples"]+=4
        ambiguous=float(pilot.mean())<.75 or float(pilot.std(unbiased=False)/2)>.1
        target=16 if mode=="high" or (mode=="adaptive" and ambiguous) else 4
        if mode not in ("adaptive","low","high"):raise ValueError(mode)
        xx=x[4:4+target];yy=y[4:4+target]
        a=torch.cat([model(v,k) for v in xx.split(batch)])
        b=torch.cat([model(v+.25,k) for v in xx.split(batch)])
        loss=F.cross_entropy(b,yy)-F.cross_entropy(a,yy)
        tv=(a.softmax(-1)-b.softmax(-1)).abs().sum(1).mean()/2
        cost["forward_examples"]+=2*len(xx)
        cost["acquisition_pilot_examples"]=cost.get("acquisition_pilot_examples",0)+4
        cost["acquisition_expensive_examples"]=cost.get("acquisition_expensive_examples",0)+len(xx)
        cost["acquisition_expanded_tasks"]=cost.get("acquisition_expanded_tasks",0)+int(target==16)
        return torch.stack((loss,tv)),len(xx)


def persistence_curves(h,mode):
    """Finite positive-lifetime H0/H1 bars, fixed 33-point filtration.
    Two landscape orders per dimension; finite Betti counts normalized by n.
    No unmatched essential H0 bar or diagram averaging.
    """
    if len(h)<8:return None
    h=h[:16].detach().double();h=h-h.mean(0)
    scale=h.norm(dim=1).square().mean().sqrt()
    if scale<=1e-12:return None
    distance=torch.cdist(h/scale,h/scale).cpu().numpy()
    np.fill_diagonal(distance,0.)
    bars=rips_bars(distance);grid=np.linspace(0,8,33);out=[]
    for dim in (0,1):
        a=bars[dim]
        if mode=="betti_curve":
            out.extend(sum(((b<=grid)&(grid<d)).astype(float) for b,d in a)/len(h) if a else np.zeros_like(grid))
        elif mode=="persistence_silhouette":
            weights=np.array([d-b for b,d in a]);tent=np.array([np.maximum(0,np.minimum(grid-b,d-grid)) for b,d in a])
            out.extend((weights@tent)/weights.sum() if len(weights) else np.zeros_like(grid))
        else:
            tent=np.array([np.maximum(0,np.minimum(grid-b,d-grid)) for b,d in a])
            tent=np.vstack((tent,np.zeros((2,len(grid))))) if a else np.zeros((2,len(grid)))
            out.extend(np.sort(tent,axis=0)[-2:][::-1].flatten())
    return out

def heat_trace(eig):
    times=eig.new_tensor([.25,.5,1.,2.,4.])
    return torch.exp(-times[:,None]*eig.clamp_min(0)[None,:]).mean(1)

def sample_graph_heat(h):
    if len(h)<8:return None
    h=h[:32].detach().double();n=len(h)
    d=torch.cdist(h,h);d.fill_diagonal_(float("inf"))
    adj=torch.zeros_like(d);adj.scatter_(1,d.argsort(dim=1,stable=True)[:,:4],1.)
    adj=torch.maximum(adj,adj.T);u=adj.sum(1).rsqrt()
    L=torch.eye(n,dtype=h.dtype,device=h.device)-u[:,None]*adj*u[None,:]
    return heat_trace(torch.linalg.eigvalsh(L))
