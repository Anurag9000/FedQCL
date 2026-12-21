"""Typed statistical comparisons on communicated summaries, never raw examples.

Only declared native objects are compared. Histogram ground support uses fixed bin centers; trajectory pooling is an aligned descriptor centroid.
"""
import hashlib,json,math
from dataclasses import replace
from functools import lru_cache
import numpy as np
from .comparison_registry import *
WINDOW=6
GRID=np.array([(a,b) for a in np.linspace(-.8,.8,5) for b in np.linspace(-.8,.8,5)])
EPS=1e-8
RIDGE=1e-5
HISTOGRAM_CENTERS=np.array([-3.,-1.5,-.625,-.125,.125,.625,1.5,3.])

def bounded(x):
    x=float(x)
    if math.isnan(x):raise ArithmeticError("nonfinite discrepancy")
    x=max(0.,x);return x/(1+x) if math.isfinite(x) else 1.

def probability(x):
    x=np.asarray(x,dtype=float)
    if np.any(x<0) or not np.isfinite(x).all() or x.sum()<=0:raise ValueError("invalid probability mass")
    return x/x.sum()

def prob_distance(op,x,y):
    p,q=probability(x),probability(y)
    if op=="tv":return .5*np.abs(p-q).sum()
    if op=="hellinger":return np.linalg.norm(np.sqrt(p)-np.sqrt(q))/np.sqrt(2)
    if op=="triangular":return .5*np.divide((p-q)**2,p+q,out=np.zeros_like(p),where=p+q>0).sum()
    if op=="js":
        m=(p+q)/2
        return .5*(sum(a*np.log(a/b) for a,b in zip(p,m) if a>0)+sum(a*np.log(a/b) for a,b in zip(q,m) if a>0))/math.log(2)
    if op=="pearson_chi2":return bounded(np.sum((p-q)**2/(q+EPS)))
    if op=="neyman_chi2":return bounded(np.sum((p-q)**2/(p+EPS)))
    if op=="density_power":
        beta=.5
        return bounded(np.sum(q**(1+beta)-(1+1/beta)*p*q**beta+p**(1+beta)/beta))
    # Common additive smoothing, fixed mass independent of sample count.
    p=probability(p+EPS);q=probability(q+EPS)
    kl=lambda a,b:float(np.dot(a,np.log(a/b)))
    if op=="kl":return bounded(kl(p,q))
    if op=="reverse_kl":return bounded(kl(q,p))
    if op=="jeffreys":return bounded(kl(p,q)+kl(q,p))
    if op=="renyi":return bounded(np.log(np.sum(p*p/q))) # alpha=2
    if op=="bhattacharyya":return bounded(-np.log(np.sqrt(p*q).sum()))
    if op=="jensen_renyi":
        entropy=lambda a:2*np.log(np.sqrt(a).sum())
        return bounded(entropy((p+q)/2)-.5*(entropy(p)+entropy(q)))
    if op=="chernoff":
        from scipy.optimize import minimize_scalar
        from scipy.special import logsumexp
        lp,lq=np.log(p),np.log(q)
        z=minimize_scalar(lambda s:logsumexp(s*lp+(1-s)*lq),bounds=(0.,1.),method="bounded",options={"xatol":1e-9})
        if not z.success:raise ArithmeticError("Chernoff optimization failed")
        return bounded(-z.fun)
    raise ValueError(op)

def norm(x):return np.linalg.norm(x)
def vector(op,x,y):
    x,y=np.asarray(x,dtype=float),np.asarray(y,dtype=float)
    if op=="angular":
        a,b=norm(x),norm(y)
        if not a or not b:return float(bool(a)!=bool(b))
        return np.arccos(np.clip(np.dot(x,y)/(a*b),-1,1))/np.pi
    if op=="canberra":
        den=np.abs(x)+np.abs(y)
        return np.divide(np.abs(x-y),den,out=np.zeros_like(x),where=den>0).mean()
    if op=="bray_curtis":
        # Signed extension uses total absolute magnitude, not |x+y|.
        den=np.abs(x).sum()+np.abs(y).sum()
        return np.abs(x-y).sum()/den if den else 0.
    raise ValueError(op)

def grouped_vector(op,x,y,index,metric):
    """Compare like coordinates together before averaging physical groups."""
    if metric=="comparison_location_scale":
        groups=np.split(np.arange(len(x)),2)
    elif metric=="comparison_hist":
        groups=np.arange(len(x)).reshape(-1,8)
    else:
        # Mixed statistics in the original fixed descriptor, in emission order.
        widths={75:(1,1,1,1,1),78:(2,2,1),92:(len(x)-4,1,1,1,1),
                126:(1,1),147:(1,2),158:(1,2),178:(4,1),180:(2,1),
                216:(1,2),223:(2,1),235:(3,1),237:(1,2)}
        groups=np.split(np.arange(len(x)),np.cumsum(widths.get(index,(len(x),)))[:-1])
    return float(np.mean([vector(op,x[group],y[group]) for group in groups]))

@lru_cache(maxsize=18)
def typed_sinkhorn_ground(kind,size):
    points=np.arange(size)
    if kind=="tier_a_ext_copula":
        if size!=64:raise ValueError("copula requires a 4-by-4-by-4 rank grid")
        grid=np.stack((points%4,(points//4)%4,points//16),axis=1)/4
        return squared_dist(grid,grid)
    width=size.bit_length()-1
    if size!=1<<width or width<1:raise ValueError("binary pattern codes must have power-of-two length")
    bits=(points[:,None]>>np.arange(width))&1
    return (bits[:,None,:]!=bits[None,:,:]).mean(axis=2)

def cdf_distance(op,p,q,locations):
    z,inv=np.unique(locations,return_inverse=True)
    a=np.bincount(inv,weights=p,minlength=len(z));b=np.bincount(inv,weights=q,minlength=len(z))
    A,B=np.cumsum(a),np.cumsum(b);diff=A-B;m=(a+b)/2;mid=np.cumsum(m)-m/2
    if op=="ks":return np.abs(diff).max()
    # Discrete pooled-CDF integral with midpoint tail weighting; no p-values.
    mid_diff=diff-(a-b)/2
    if op=="cvm":return bounded(np.dot(m,mid_diff**2))
    if op=="anderson_darling":return bounded(np.dot(m,mid_diff**2/np.maximum(mid*(1-mid),EPS)))
    raise ValueError(op)

def wasserstein(p,q,z,power):
    # Exact discrete 1D coupling by monotonically matching cumulative mass.
    idx=np.argsort(z,kind="stable");a=p[idx].copy();b=q[idx].copy();z=z[idx]
    i=j=0;cost=0.
    while i<len(a) and j<len(b):
        mass=min(a[i],b[j]);cost+=mass*abs(z[i]-z[j])**power
        a[i]-=mass;b[j]-=mass
        if a[i]<=1e-14:i+=1
        if b[j]<=1e-14:j+=1
    return max(0.,cost)**(1/power)

def squared_dist(x,y):
    return np.maximum(((x[:,None,:]-y[None,:,:])**2).sum(2),0.)

def sinkhorn_cost(p,q,c,eps=1.,return_duals=False):
    # Log-domain Sinkhorn, KL regularization against product marginals.
    from scipy.special import logsumexp
    a=p>0;b=q>0;p=p[a];q=q[b];c=c[np.ix_(a,b)]
    lp=np.log(p);lq=np.log(q);u=np.zeros_like(p);v=np.zeros_like(q)
    for _ in range(4000):
        u=-logsumexp(lq[None,:]+v[None,:]-c/eps,axis=1)
        v=-logsumexp(lp[:,None]+u[:,None]-c/eps,axis=0)
        plan=np.exp(lp[:,None]+lq[None,:]+u[:,None]+v[None,:]-c/eps)
        if max(np.abs(plan.sum(1)-p).max(),np.abs(plan.sum(0)-q).max())<1e-8:break
    if max(np.abs(plan.sum(1)-p).max(),np.abs(plan.sum(0)-q).max())>1e-5:
        raise ArithmeticError("Sinkhorn marginal tolerance not met")
    value=float(np.sum(plan*(c+eps*(u[:,None]+v[None,:]-c/eps))))
    return (value,u,v) if return_duals else value

def covariance(p,z):
    mu=p@z;u=z-mu
    return mu,(u.T*p)@u

def psd(a):
    e,u=np.linalg.eigh((a+a.T)/2)
    return (u*np.maximum(e,0))@u.T
def sym_fn(a,fn,floor=0.):
    e,u=np.linalg.eigh((a+a.T)/2)
    return (u*fn(np.maximum(e,floor)))@u.T

def matrix_distance(op,mu,a,nu,b):
    a,b=psd(a),psd(b)
    if op in ("bures","gaussian_ot"):
        s=sym_fn(a,np.sqrt)
        z=max(0.,np.trace(a+b)-2*np.trace(sym_fn(s@b@s,np.sqrt)))
        if op=="gaussian_ot":z+=norm(mu-nu)**2
        return bounded(np.sqrt(z))
    if op=="mahalanobis":
        cov=(a+b)/2+RIDGE*np.eye(len(a));d=mu-nu
        return bounded(np.sqrt(max(0.,d@np.linalg.solve(cov,d))))
    a=a+RIDGE*np.eye(len(a));b=b+RIDGE*np.eye(len(b))
    if op in GAUSSIAN_DIVERGENCES:
        def kl(m,A,n,B):
            d=m-n
            return .5*(np.trace(np.linalg.solve(B,A))+d@np.linalg.solve(B,d)-len(d)+np.linalg.slogdet(B)[1]-np.linalg.slogdet(A)[1])
        v=kl(mu,a,nu,b)
        if op=="gaussian_jeffreys":v+=kl(nu,b,mu,a)
        return bounded(v)
    if op=="log_euclidean":return bounded(norm(sym_fn(a,np.log,RIDGE)-sym_fn(b,np.log,RIDGE)))
    if op=="affine_invariant":
        s=sym_fn(a,lambda x:1/np.sqrt(x),RIDGE)
        return bounded(norm(sym_fn(s@b@s,np.log,EPS)))
    if op=="directed_logdet":
        return bounded(np.trace(np.linalg.solve(b,a))-np.linalg.slogdet(a)[1]+np.linalg.slogdet(b)[1]-len(a))
    if op=="von_neumann":
        return bounded(np.trace(a@(sym_fn(a,np.log,RIDGE)-sym_fn(b,np.log,RIDGE))-a+b))
    if op=="logdet":
        logdet=lambda x:np.linalg.slogdet(x)[1]
        return bounded(logdet((a+b)/2)-.5*(logdet(a)+logdet(b)))
    raise ValueError(op)

def subspace(op,a,b,rank=1):
    def basis(m):
        e,u=np.linalg.eigh((m+m.T)/2)
        if len(e)<rank or e[-rank]<=EPS:return None
        if len(e)>rank and e[-rank]-e[-rank-1]<=EPS*max(1.,abs(e[-rank])):return None
        return u[:,-rank:]
    u,v=basis(a),basis(b)
    if u is None or v is None:return None
    cosine=np.clip(np.linalg.svd(u.T@v,compute_uv=False),0,1)
    if op=="principal_angles":return 2*norm(np.arccos(cosine))/(np.pi*np.sqrt(rank))
    if op=="chordal":return np.sqrt(np.mean(np.maximum(0.,1-cosine**2)))
    if op=="projection":return norm(u@u.T-v@v.T)/np.sqrt(2*rank)
    raise ValueError(op)

def binary(op,a,b):
    # Fuzzy extension for pooled Bernoulli occupancy; reduces to binary metric.
    a,b=np.asarray(a),np.asarray(b)
    if op=="hamming":return np.abs(a-b).mean()
    overlap=np.minimum(a,b).sum()
    if op=="jaccard":
        den=np.maximum(a,b).sum();return 1-overlap/den if den else 0.
    if op=="dice":
        den=a.sum()+b.sum();return 1-2*overlap/den if den else 0.
    raise ValueError(op)

def trajectory(op,x,y):
    c=np.sqrt(squared_dist(x,y))
    if op=="functional":return bounded(np.diag(c).mean())
    # DTW and discrete Frechet require ordered monotone paths, not sorted values.
    n,m=c.shape;d=np.full((n+1,m+1),np.inf);d[0,0]=0.
    for i in range(1,n+1):
        for j in range(1,m+1):
            a=min(d[i-1,j],d[i,j-1],d[i-1,j-1])
            d[i,j]=a+c[i-1,j-1] if op=="dtw" else max(a,c[i-1,j-1])
    return bounded(d[n,m]/max(n,m) if op=="dtw" else d[n,m])

def measure(op,p,q,z=GRID,curves=None):
    p,q=probability(p),probability(q);z=np.asarray(z,dtype=float)
    if np.array_equal(p,q) and op not in TIME+SUBSPACE:return 0.
    if op in PROBABILITY+INFORMATION_OPERATORS+CHI_OPERATORS:return prob_distance(op,p,q)
    if op in CDF:return cdf_distance(op,p,q,z[:,0])
    if op in ("w1","w2"):return bounded(wasserstein(p,q,z[:,0],1 if op=="w1" else 2))
    if op=="sliced_wasserstein":
        directions=np.array([[1,0],[0,1],[1,1],[1,-1]],dtype=float)/np.array([[1],[1],[np.sqrt(2)],[np.sqrt(2)]]) if z.shape[1]==2 else np.ones((1,1))
        return bounded(np.mean([wasserstein(p,q,z@u,1) for u in directions]))
    if op in ("angular","canberra","bray_curtis"):return vector(op,p,q)
    if op in MATRIX+GAUSSIAN_DIVERGENCES+("mahalanobis","gaussian_ot")+SUBSPACE:
        mu,a=covariance(p,z);nu,b=covariance(q,z)
        return subspace(op,a,b) if op in SUBSPACE else matrix_distance(op,mu,a,nu,b)
    if op in BINARY:return binary(op,(p>0).astype(float),(q>0).astype(float))
    if op in TIME:
        if curves is None:raise ValueError("trajectory required")
        return trajectory(op,*curves)
    c=squared_dist(z,z);delta=p-q
    if op=="sinkhorn":return bounded(sinkhorn_cost(p,q,c)-.5*(sinkhorn_cost(p,p,c)+sinkhorn_cost(q,q,c)))
    if op in ("gaussian_mmd","laplacian_mmd"):
        k=np.exp(-c/(2*.5**2)) if op=="gaussian_mmd" else np.exp(-np.sqrt(c)/.5)
        return bounded(np.sqrt(max(0.,delta@k@delta)))
    if op in ("multiscale_mmd","conditional_mmd"):
        k=sum(np.exp(-c/(2*s*s)) for s in (.2,.5,1.))/3
        return bounded(np.sqrt(max(0.,delta@k@delta)))
    if op=="energy":return bounded(np.sqrt(max(0.,-delta@np.sqrt(c)@delta)))
    if op=="ball_divergence":
        d=np.sqrt(c);inside=d[:,None,:]<=d[:,:,None]+1e-12
        mass=inside@delta
        return float(np.clip(.5*np.sum((p[:,None]*p[None,:]+q[:,None]*q[None,:])*mass**2),0.,1.))
    if op in SUPPORT:
        d=np.sqrt(c[np.ix_(p>0,q>0)])
        a,b=d.min(1),d.min(0)
        if op=="hausdorff":return bounded(max(a.max(),b.max()))
        if op=="chamfer":return bounded((a.mean()+b.mean())/2)
        # symmetric support miss rate, radius one grid step (0.4)
        return .5*((a>.40000001).mean()+(b>.40000001).mean())
    raise ValueError(op)

def wrap(report,client,args):
    if report is None or getattr(args,"sync_comparison","default")=="default":return report
    if report.metric!="tier_a" or args.sync_comparison_view!="native":raise ValueError("native comparison requires a typed A-series report")
    layout=json.loads(report.space.split(":",1)[1])
    from .tier_a_reports import blocks
    if not any(support>0 and compatible_block(args.sync_comparison,metric,report.kind) for _,_,_,metric,support,_ in blocks(report)):return None
    layout.update(comparison=args.sync_comparison,comparison_view="native")
    return replace(report,space="tier_a:"+json.dumps(layout,sort_keys=True,separators=(",",":")))

def histogram_rows(x):
    # signed log scale gives common, fixed support for unbounded observables.
    import torch
    z=x.sign()*torch.log1p(x.abs())
    edges=z.new_tensor([-2.,-1.,-.25,0.,.25,1.,2.])
    return torch.nn.functional.one_hot(torch.bucketize(z.contiguous(),edges),8).float().mean(0).flatten()

def use_hist(args,name,names):
    if name not in names:return False
    operator=getattr(args,"sync_comparison","default")
    if operator in (*HIST_OPS,"conditional_energy","kuiper"):return True
    try:index=signal_index(args.sync_signal)
    except (AttributeError,ValueError):return False
    return operator in HIST_MOMENT_PAIRS.get(index,()) or (
        index in CHANNEL_QUANTILE_IDS and operator in CHANNEL_QUANTILE_OPS
    ) or (
        index in ORDERED_HIST_DISTRIBUTION_IDS and operator in ORDERED_HIST_DISTRIBUTION_OPS
    )

def marginal_row_layout(args):
    try:index=signal_index(args.sync_signal)
    except (AttributeError,ValueError):index=None
    if index in CHANNEL_QUANTILE_IDS and getattr(args,"sync_comparison","default") in CHANNEL_QUANTILE_OPS:
        return CHANNEL_QUANTILE_WIDTH,"comparison_quantile_rows"
    return 8,"comparison_hist"

def marginal_rows(x,width):
    if width==8:return histogram_rows(x)
    import torch
    grid=torch.linspace(0,1,width,device=x.device,dtype=x.dtype)
    return torch.quantile(x,grid,dim=0).T.contiguous().flatten()

def ordered_mass_centers(index):
    if index==18:
        return np.array([-.375,-.125,.125,.375])
    if index in (181,185):
        return (np.arange(10)+.5)/10
    return HISTOGRAM_CENTERS

def histogram_moments(values,centers):
    mass=np.asarray(values,dtype=float).reshape(-1,len(centers))
    mass=mass/mass.sum(axis=1,keepdims=True)
    mean=mass@centers
    variance=np.maximum(0.,mass@(centers**2)-mean**2)
    return mean, np.diag(variance)

def multiscale_embedding(z,seed_value,tag,dim):
    import torch
    gen=torch.Generator().manual_seed(seed_value)
    w=torch.randn((z.shape[1],dim),generator=gen).to(z)
    b=torch.rand(dim,generator=gen).to(z)*2*math.pi
    return torch.cat([(math.sqrt(2/(3*dim))*torch.cos(z@w/s+b)).mean(0) for s in (.2,.5,1.)])

def kernel_embedding(z,seed_value,tag,dim,operator):
    if operator in ("multiscale_mmd","conditional_mmd"):
        return multiscale_embedding(z,seed_value,tag,dim)
    if operator not in ("gaussian_mmd","laplacian_mmd"):
        raise ValueError(operator)
    import torch
    from .signals import seed
    gen=torch.Generator().manual_seed(seed(seed_value,tag,operator,dim))
    weight=torch.randn((z.shape[1],dim),generator=gen)
    if operator=="laplacian_mmd":
        # The isotropic multivariate Cauchy is the spectral measure of
        # exp(-||x-y|| / .5). Each feature uses one shared scalar divisor.
        weight=weight/torch.randn(dim,generator=gen).abs().clamp_min(1e-8)
    phase=torch.rand(dim,generator=gen).to(z)*2*math.pi
    return (math.sqrt(2/dim)*torch.cos(z@(2*weight.to(z))+phase)).mean(0)

def use_time(args):
    return getattr(args,"sync_comparison","default") in (*TIME,"derivative_functional","sobolev_path")

def path_values(hist,r):
    if len(hist)<WINDOW or [a for a,_ in hist[-WINDOW:]]!=list(range(r-WINDOW+1,r+1)):return None
    z=np.array([v for _,v in hist[-WINDOW:]],dtype=float)
    return (np.sign(z)*np.log1p(np.abs(z))).flatten()

def discrete_transport(p,q,cost,power=1):
    """Exact finite transport LP with sparse marginal constraints."""
    from scipy.optimize import linprog
    from scipy.sparse import kron,eye,csr_matrix,vstack
    p,q=probability(p),probability(q);a,b=p>0,q>0
    p,q=p[a],q[b];C=np.asarray(cost,float)[np.ix_(a,b)]**power
    m,n=C.shape
    A=vstack((kron(eye(m,format="csr"),csr_matrix(np.ones((1,n)))),kron(csr_matrix(np.ones((1,m))),eye(n,format="csr"))),format="csr")
    fit=linprog(C.ravel(),A_eq=A,b_eq=np.r_[p,q],bounds=(0,None),method="highs")
    if not fit.success or np.max(np.abs(A@fit.x-np.r_[p,q]))>1e-7:raise ArithmeticError("transport marginal constraints failed")
    return max(0.,float(fit.fun))**(1/power)

def finite_mass_transport(p,q,mode,return_target=False):
    """Subprobability masses on fixed signed-log bin support.

    Unbalanced W1 is the flat metric with unit destruction/creation cost.
    HK uses the finite entropy-transport formulation, KL marginal penalties,
    fixed angular scale, and a checked primal/dual gap. No normalization.
    """
    from scipy.optimize import linprog,minimize
    from scipy.special import xlogy
    p=np.asarray(p,float);q=np.asarray(q,float)
    if (p.shape!=(8,) or q.shape!=(8,) or not np.isfinite(p).all() or not np.isfinite(q).all()
        or np.any(p<0) or np.any(q<0) or p.sum()>1+1e-6 or q.sum()>1+1e-6):
        raise ValueError("invalid finite subprobability")
    if p.sum()==0 or q.sum()==0:
        value=float(np.sqrt(p.sum()+q.sum()) if mode=="hellinger_kantorovich" else p.sum()+q.sum())
        return (value,np.zeros_like(q)) if return_target else value
    target=np.zeros_like(q)
    z=np.array([-3.,-1.5,-.625,-.125,.125,.625,1.5,3.])/4
    a,b=p>0,q>0;z1,z2=z[a],z[b];p,q=p[a],q[b];d=np.abs(z1[:,None]-z2[None,:]);m,n=d.shape
    if mode=="unbalanced_w1":
        A=np.zeros((m+n,m*n))
        for i in range(m):A[i,i*n:(i+1)*n]=1.
        for j in range(n):A[m+j,j::n]=1.
        r=linprog((d-2).ravel(),A_ub=A,b_ub=np.r_[p,q],bounds=(0,None),method="highs")
        if not r.success:raise ArithmeticError("unbalanced transport failed")
        return max(0.,p.sum()+q.sum()+r.fun)
    C=-2*np.log(np.cos(d))
    def kl(x,y):return np.sum(xlogy(x,x/y)-x+y)
    def obj(v):
        T=v.reshape(m,n);r=T.sum(1);s=T.sum(0)
        return float((T*C).sum()+kl(r,p)+kl(s,q))
    def jac(v):
        T=v.reshape(m,n);r=T.sum(1);s=T.sum(0)
        return (C+np.log(np.maximum(r,1e-300)/p)[:,None]+np.log(np.maximum(s,1e-300)/q)[None,:]).ravel()
    init=np.outer(p,q)/np.sqrt(p.sum()*q.sum())
    fit=minimize(obj,init.ravel(),jac=jac,method="L-BFGS-B",bounds=[(0,None)]*(m*n),options={"maxiter":2000,"ftol":1e-14,"gtol":1e-9})
    T=np.maximum(0.,fit.x.reshape(m,n))
    def certificate(T):
        u=-np.log(np.maximum(T.sum(1),1e-300)/p)
        v=-np.log(np.maximum(T.sum(0),1e-300)/q)
        violation=max(0.,float((u[:,None]+v[None,:]-C).max()))
        u-=violation/2;v-=violation/2
        dual=np.dot(p,-np.expm1(-u))+np.dot(q,-np.expm1(-v))
        primal=obj(T.ravel())
        return primal,primal-dual
    primal,gap=certificate(T)
    if not np.isfinite(gap) or gap>2e-5:
        # Exact cyclic coordinate minimization of the convex primal.
        # Along one cell the derivative vanishes when
        # (row_without_cell+t)(column_without_cell+t)=p_i*q_j*exp(-C_ij).
        # This polishes boundary solutions where L-BFGS-B terminates on
        # relative function change despite a large marginal KKT residual.
        if not np.isfinite(T).all():T=init.copy()
        K=p[:,None]*q[None,:]*np.exp(-C)
        for sweep in range(20000):
            rows=T.sum(1);cols=T.sum(0)
            for i in range(m):
                for j in range(n):
                    old=T[i,j]
                    a0=max(0.,rows[i]-old);b0=max(0.,cols[j]-old)
                    k=K[i,j]
                    den=a0+b0+math.hypot(a0-b0,2*math.sqrt(k))
                    new=max(0.,2*(k-a0*b0)/den) if den else 0.
                    T[i,j]=new;rows[i]+=new-old;cols[j]+=new-old
            if sweep%8==0:
                primal,gap=certificate(T)
                if np.isfinite(gap) and gap<=2e-5:break
        primal,gap=certificate(T)
    if not np.isfinite(primal) or not np.isfinite(gap) or gap>2e-5 or gap<-1e-8:
        raise ArithmeticError("HK primal/dual tolerance not met")
    value=math.sqrt(max(0.,primal))
    if return_target:
        target[b]=T.sum(0);return value,target
    return value

def native_distance(op,name,metric,x,y,kind):
    x,y=np.asarray(x),np.asarray(y)
    if not compatible_block(op,metric,kind):return None
    # Validate a fixed slope axis before the equality shortcut: identical
    # malformed or singleton arrays still do not define a slope.
    if op=="profile_slope" and len(x)!=len(y):return None
    if np.array_equal(x,y) and op not in (*SUBSPACE,"rank_spearman","profile_slope"):return 0.
    if op=="sinkhorn" and signal_index(kind) in TYPED_SINKHORN_IDS:
        ground=typed_sinkhorn_ground(kind,len(x))
        p,q=probability(x),probability(y)
        cross=sinkhorn_cost(p,q,ground)
        return bounded(cross-.5*(sinkhorn_cost(p,p,ground)+sinkhorn_cost(q,q,ground)))
    if op=="profile_l1":return bounded(np.mean(np.abs(x-y)))
    if op=="profile_slope":
        # Fixed dose/retained fraction or bit-depth axis, not a time series.
        grids={"tier_a_ext_intervention_dose_response":(.25,.5,.75),
               "tier_a_ext_subnetwork_sufficiency_frontier":(.25,.5,.75),
               "tier_a_ext_feature_necessity_frontier":(.1,.25,.5),
               "tier_a_ext_fake_quantization_response":(4.,8.),
               "tier_a_ext_reference_interpolation_barrier":(0.,.25,.5,.75,1.),
               "tier_a_ext_last_download_interpolation":(0.,.25,.5,.75,1.),
               "tier_a_ext_attribution_faithfulness":(.05,.1,.2),
               "tier_a_ext_functional_low_rank_sensitivity":(8.,16.,32.,48.),
               "tier_a_ext_conformal_set_behavior":(.1,.2,.3),
               "tier_a_ext_reference_partial_transport":(.5,.75,1.),
               "tier_a_ext_searched_decision_boundary":(.125,.25,.5,1.),
               "tier_a_ext_calibration_slope_intercept":(.1,.3,.5,.7,.9),
               "tier_a_ext_conditional_conformal_coverage":(.1,.2,.3),
               "tier_a_ext_density_ratio_ess":(2.,4.,8.),
               "tier_a_ext_selective_risk_profile":(.25,.5,.75,1.),
               "tier_a_ext_directional_reference_coverage":(.5,.75,.9)}
        g=np.asarray(grids[kind],float)
        if len(x)!=len(g):return None
        return bounded(np.mean(np.abs(np.diff(x-y)/np.diff(g))))
    if op=="frequency_weighted_l1":
        if len(x)!=2:return None
        return bounded(np.dot(np.array([.25,.75]),np.abs(x-y)))
    if op=="phase_contrast":
        if len(x)!=4:return None
        v=x-y
        return bounded(np.sqrt(np.mean((v-v.mean())**2)))
    if op in ("robust_standardized_rms","robust_standardized_max") or (op=="standardized_rms" and metric=="comparison_location_scale"):
        n=len(x)//2
        z=np.abs(x[:n]-y[:n])/np.sqrt((x[n:]**2+y[n:]**2)/2+.05**2)
        return bounded(z.max() if op.endswith("max") else np.sqrt(np.mean(z*z)))
    if op in ("higher_criticism","berk_jones"):return float(np.mean(np.abs(x-y)))
    if op in ("distance_covariance_profile","conditional_distance_covariance"):return bounded(np.sqrt(np.mean((x-y)**2)))
    if op=="copula_tail_coexceedance":
        z=np.array([(i%4,(i//4)%4,i//16) for i in range(64)])
        masks=[(z[:,i]==v)&(z[:,j]==v) for i,j in ((0,1),(0,2),(1,2)) for v in (0,3)]
        p,q=probability(x),probability(y)
        return float(np.mean([abs(p[b].sum()-q[b].sum()) for b in masks]))
    if op=="lancaster_profile_l2":return bounded(norm(x-y))
    if op=="exact_crossmatch":return .5*(abs(x[0]-y[0])+bounded(abs(x[1]-y[1])))
    if op=="generalized_graph_edge_count":return (abs(x[0]-y[0])+abs(x[1]-y[1])+bounded(abs(x[2]-y[2])))/3
    if op=="compensation_profile":
        a=np.diff(x,prepend=0.);b=np.diff(y,prepend=0.)
        return float((np.abs(np.maximum(a,0)-np.maximum(b,0)).mean()+np.abs(np.maximum(-a,0)-np.maximum(-b,0)).mean())/2)
    if op=="cca_profile_l2":
        n=len(x)//2
        return float(np.sqrt((np.mean((x[:n]-y[:n])**2)+np.mean(((x[n:]-y[n:])/2)**2))/2))
    if op in ("sliced_wasserstein2","max_sliced_wasserstein2"):
        d=(x.reshape(5,-1)-y.reshape(5,-1))**2
        w=np.array([.175,.2,.25,.2,.175])[:,None];cost=(w*d).sum(0)
        return bounded(np.sqrt(cost.mean() if op=="sliced_wasserstein2" else cost.max()))
    if op=="circular_w2":
        z=np.arange(len(x),dtype=float)/len(x);d=np.abs(z[:,None]-z[None,:])
        return bounded(discrete_transport(x,y,np.minimum(d,1-d),2))
    if op in ("copula_w2","copula_sinkhorn"):
        z=np.array([(i%4,(i//4)%4,i//16) for i in range(64)],float)/4+.125
        C=squared_dist(z,z)
        if op=="copula_w2":return bounded(discrete_transport(x,y,np.sqrt(C),2))
        p,q=probability(x),probability(y)
        return bounded(sinkhorn_cost(p,q,C,.1)-.5*(sinkhorn_cost(p,p,C,.1)+sinkhorn_cost(q,q,C,.1)))
    if op in ("glcm_w1","glcm_w2"):
        # Horizontal and vertical intensity-pair distributions stay distinct.
        z=np.array([(i//8,i%8) for i in range(64)],float)/7
        C=np.sqrt(squared_dist(z,z));power=1 if op.endswith("w1") else 2
        return bounded(np.mean([discrete_transport(a,b,C,power) for a,b in zip(x.reshape(2,64),y.reshape(2,64))]))
    if op=="lbp_hamming_w1":
        # Neighbor-pattern labels are bit strings, not ordinal integers.
        bits=6 if kind=="tier_a_ext_activation_pattern_rarity" else int(math.log2(len(x))) if kind=="tier_a_ext_activation_patterns" else 8
        if not 1<=bits<=8 or len(x)!=2**bits or len(y)!=2**bits:return None
        z=((np.arange(2**bits)[:,None]>>np.arange(bits))&1).astype(float)
        C=np.abs(z[:,None,:]-z[None,:,:]).mean(2)
        return bounded(discrete_transport(x,y,C))
    if op in ("hellinger_kantorovich","unbalanced_w1"):
        return bounded(finite_mass_transport(x,y,op))
    if op=="sobolev_path":
        a=x.reshape(WINDOW,-1)-y.reshape(WINDOW,-1)
        return bounded(np.sqrt(np.mean(a*a)+np.mean(np.diff(a,axis=0)**2)))
    if op=="orthogonal_procrustes":
        a=x.reshape(4,-1);b=y.reshape(4,-1)
        s=np.linalg.svd(a.T@b,compute_uv=False)
        den=norm(a)+norm(b)
        return np.sqrt(max(0.,norm(a)**2+norm(b)**2-2*s.sum()))/den if den else 0.
    if op in ("persistence_silhouette","resistance_matrix"):
        return bounded(np.sqrt(np.mean((x-y)**2)))
    if op=="uncertainty_lcb":
        delta=max(0.,abs(x[0]-y[0])-x[1]-y[1]) # conservative descriptive margin
        return bounded(delta)
    if op in ("conditional_energy","conditional_mmd") and kind=="tier_a_ext_confusion":
        delta=norm(x-y)
        if op=="conditional_mmd":
            # Predicted labels are vertices of a one-hot simplex, with
            # equal squared distance two between every distinct pair.
            off_diagonal=np.mean([np.exp(-1/s**2) for s in (.2,.5,1.)])
            delta*=np.sqrt(1-off_diagonal)
        return bounded(delta)
    if op=="conditional_energy" or (op=="conditional_mmd" and metric=="tv" and signal_index(kind)==185):
        centers=ordered_mass_centers(signal_index(kind))[:,None]
        width=len(centers)
        kernel="energy" if op=="conditional_energy" else "multiscale_mmd"
        return np.mean([measure(kernel,a,b,centers) for a,b in zip(x.reshape(-1,width),y.reshape(-1,width))])
    if op in ("directed_logdet","von_neumann"):
        if metric=="moments":
            p=len(x)//2
            a=np.diag(np.maximum(0,x[p:]-x[:p]**2));b=np.diag(np.maximum(0,y[p:]-y[:p]**2))
            return matrix_distance(op,x[:p],a,y[:p],b)
        if metric=="covmom":
            p=(math.isqrt(1+4*len(x))-1)//2
            a=x[p:].reshape(p,p)-np.outer(x[:p],x[:p]);b=y[p:].reshape(p,p)-np.outer(y[:p],y[:p])
            return matrix_distance(op,x[:p],a,y[:p],b)
        p=math.isqrt(len(x))
        return matrix_distance(op,np.zeros(p),x.reshape(p,p),np.zeros(p),y.reshape(p,p))
    if op in ("copula_mmd","copula_w1"):
        # Flattened rank cells use code i+4*j+16*k, not ordinal code geometry.
        z=np.array([(i%4,(i//4)%4,i//16) for i in range(64)],float)/4+.125
        p,q=probability(x),probability(y);delta=p-q
        if op=="copula_mmd":
            C=squared_dist(z,z);K=(np.exp(-C/(2*.25**2))+np.exp(-C/(2*.5**2)))/2
            return bounded(np.sqrt(max(0.,delta@K@delta)))
        # Exact finite-grid earth mover LP; remove zero support first.
        from scipy.optimize import linprog
        a,b=p>0,q>0;u,v=p[a],q[b];C=np.sqrt(squared_dist(z[a],z[b]))
        m,n=C.shape;A=np.zeros((m+n,m*n))
        for i in range(m):A[i,i*n:(i+1)*n]=1.
        for j in range(n):A[m+j,j::n]=1.
        res=linprog(C.ravel(),A_eq=A,b_eq=np.r_[u,v],bounds=(0,None),method="highs")
        if not res.success:raise ArithmeticError("copula transport failed")
        return bounded(res.fun)
    if op in (*PROBABILITY,*INFORMATION_OPERATORS,*CHI_OPERATORS) and metric in ("js","tv","comparison_hist","comparison_probability_rows"):
        from .tier_a_reports import probability_row_width
        if metric=="comparison_hist":width=8
        elif metric=="comparison_probability_rows":width=4
        else:
            width=probability_row_width(kind,len(x),x)
            if width is None or width!=probability_row_width(kind,len(y),y):return None
        if len(x)!=len(y) or len(x)%width:return None
        return float(np.mean([prob_distance(op,a,b) for a,b in zip(x.reshape(-1,width),y.reshape(-1,width))]))
    if op=="circular_w1":
        # Cycle graph earth mover distance with unit circumference.
        flow=np.cumsum(probability(x)-probability(y))
        return bounded(np.abs(flow-np.median(flow)).mean())
    if op in ("characteristic_l2","characteristic_weighted_l2"):return bounded(norm(x-y)/np.sqrt(len(x)/2))
    if op=="persistence_image_l1":return bounded(np.mean(np.abs(x-y)))
    if op=="persistence_image_l2":return bounded(np.sqrt(np.mean((x-y)**2)))
    if op in ("ks","cvm","anderson_darling","w1","w2","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd") and metric=="comparison_probability_rows" and kind=="tier_a_ext_support_coverage":
        # Four ordered projected occupancy bins, each direction normalized separately.
        z=np.array([-.375,-.125,.125,.375])[:,None]
        return float(np.mean([measure(op,a,b,z) for a,b in zip(x.reshape(-1,4),y.reshape(-1,4))]))
    if op in ("energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd") and metric=="tv":
        if kind in ("tier_a_ext_local_binary_texture","tier_a_ext_activation_pattern_rarity","tier_a_ext_activation_patterns"):
            bits=int(math.log2(len(x)))
            if not 1<=bits<=8 or len(x)!=2**bits:return None
            z=((np.arange(len(x))[:,None]>>np.arange(bits))&1)/math.sqrt(bits)
            return measure(op,x,y,z)
        if kind=="tier_a_ext_graylevel_cooccurrence":
            if len(x)!=128:return None
            z=np.array([(i//8,i%8) for i in range(64)],float)/7
            return float(np.mean([measure(op,a,b,z) for a,b in zip(x.reshape(2,64),y.reshape(2,64))]))
        if kind=="tier_a_ext_edge_orientation":
            theta=2*np.pi*np.arange(len(x))/len(x);z=np.column_stack((np.cos(theta),np.sin(theta)))
            return measure(op,x,y,z)
        if kind=="tier_a_ext_copula":
            if len(x)!=64:return None
            z=np.array([(i%4,(i//4)%4,i//16) for i in range(64)],float)/4+.125
            return measure(op,x,y,z)
    if op=="ball_divergence" and metric=="tv":
        z=np.array([(i%4,(i//4)%4,i//16) for i in range(64)],float)/4+.125 if kind=="tier_a_ext_copula" else ((np.arange(len(x))+.5)/len(x))[:,None]
        return measure(op,x,y,z)
    if op=="itakura_saito":
        # Haar layout alternates mean detail energies and SDs; compare means only.
        a=x.reshape(12,3)[::2]+EPS;b=y.reshape(12,3)[::2]+EPS
        ratio=a/b
        return bounded(np.mean(ratio-np.log(ratio)-1))
    if op in ("persistence_landscape","graph_heat_trace","graph_diffusion"):
        return bounded(np.sqrt(np.mean((x-y)**2)))
    if op=="betti_curve":return bounded(np.mean(np.abs(x-y)))
    if op in ("gaussian_mmd","laplacian_mmd") and metric=="tv":
        # Geometry-specific kernel on a fixed native grid; never use the
        # arbitrary flattened bin index as the spatial/pattern coordinate.
        if kind in ("tier_a_ext_local_binary_texture","tier_a_ext_activation_pattern_rarity"):
            d=8 if kind=="tier_a_ext_local_binary_texture" else 6
            if len(x)!=2**d:return None
            z=((np.arange(2**d)[:,None]>>np.arange(d))&1)/math.sqrt(d)
            return measure(op,x,y,z)
        if kind=="tier_a_ext_graylevel_cooccurrence":
            if len(x)!=128:return None
            z=np.array([(i//8,i%8) for i in range(64)],float)/7
            return float(np.mean([measure(op,a,b,z) for a,b in zip(x.reshape(2,64),y.reshape(2,64))]))
        if kind=="tier_a_ext_edge_orientation":
            theta=2*np.pi*np.arange(len(x))/len(x)
            z=np.column_stack((np.cos(theta),np.sin(theta)))
            return measure(op,x,y,z)
        if kind=="tier_a_ext_copula":
            if len(x)!=64:return None
            z=np.array([(i%4,(i//4)%4,i//16) for i in range(64)],float)/4+.125
            return measure(op,x,y,z)
    if op in ("w1","w2","energy","gaussian_mmd","laplacian_mmd","multiscale_mmd","sinkhorn") and metric=="tv":
        centers=((np.arange(len(x))+.5)/len(x))[:,None]
        return measure(op,x,y,centers)
    if op in CDF and metric=="tv":return cdf_distance(op,probability(x),probability(y),np.arange(len(x),dtype=float))
    if metric=="comparison_quantile_rows":
        delta=np.abs(x-y).reshape(-1,CHANNEL_QUANTILE_WIDTH)
        grid=np.linspace(0,1,CHANNEL_QUANTILE_WIDTH)
        weights=(grid if op=="upper_tail_quantile" else 1-grid)**3 if op.endswith("tail_quantile") else np.ones_like(grid)
        weights[[0,-1]]*=.5
        if op=="quantile_w2":delta=np.sqrt((delta**2)@weights/weights.sum())
        else:delta=delta@weights/weights.sum()
        return float(np.mean(delta/(1+delta)))
    if op in ("upper_tail_quantile","lower_tail_quantile"):
        d=np.abs(x-y);grid=np.linspace(0,1,len(d));weights=(grid if op=="upper_tail_quantile" else 1-grid)**3
        # Trapezoid quadrature with normalized fixed tail weighting.
        weights[[0,-1]]*=.5
        return bounded(np.dot(weights,d)/weights.sum())
    if op=="max_sliced_wasserstein":
        d=np.abs(x.reshape(5,-1)-y.reshape(5,-1))
        return bounded((np.array([.175,.2,.25,.2,.175])[:,None]*d).sum(0).max())
    if op=="derivative_functional":
        a=x.reshape(WINDOW,-1);b=y.reshape(WINDOW,-1)
        return bounded(np.sqrt(np.mean((np.diff(a,axis=0)-np.diff(b,axis=0))**2)))
    if op in ("kuiper","density_power","pearson_chi2"):
        p,q=probability(x),probability(y)
        if op=="kuiper":
            index=signal_index(kind)
            if metric=="comparison_hist" or index in ORDERED_MASS_METRICS:
                # Each channel has its own ordered support. Never accumulate
                # differences across the boundary between two channels.
                width=len(ordered_mass_centers(index))
                delta=np.cumsum(p.reshape(-1,width)-q.reshape(-1,width),axis=1)
                delta=np.pad(delta,((0,0),(1,0)))
                return float(np.ptp(delta,axis=1).sum())
            d=np.r_[0.,np.cumsum(p-q)]
            return float(d.max()-d.min())
        if op=="density_power":
            # beta=.5 discrete density-power divergence, directed P||Q.
            beta=.5
            return bounded(np.sum(q**(1+beta)-(1+1/beta)*p*q**beta+p**(1+beta)/beta))
        return bounded(np.sum((p-q)**2/(q+EPS)))
    if op in ("quantile_w1","quantile_w2","hurdle_quantile_w1","hurdle_quantile_w2"):
        if metric=="unit_l1":return float(np.mean(np.abs(x-y)))
        diff=np.abs(x-y)
        # Trapezoidal quadrature over a shared 21-point probability grid.
        v=diff if op.endswith("w1") else diff**2
        integ=(v[0]/2+v[-1]/2+v[1:-1].sum())/(len(v)-1)
        return bounded(integ if op.endswith("w1") else np.sqrt(integ))
    if op=="rank_spearman":
        from scipy.stats import rankdata
        a,b=rankdata(x),rankdata(y);a=a-a.mean();b=b-b.mean()
        den=norm(a)*norm(b)
        return None if den==0 else float(np.clip((1-np.dot(a,b)/den)/2,0,1))
    if op=="aitchison":
        p,q=probability(x),probability(y)
        # Fixed additive smoothing, explicitly a smoothed composition geometry.
        a,b=np.log(p+EPS),np.log(q+EPS)
        return bounded(norm((a-a.mean())-(b-b.mean())))
    if op in DIRECT:
        index=signal_index(kind)
        if op in ALIGNED_VECTOR_METRICS.get(index,()):
            return grouped_vector(op,x,y,index,metric)
        return vector(op,x,y)
    index=signal_index(kind)
    moment_histogram=op in HIST_MOMENT_PAIRS.get(index,())
    if metric=="comparison_hist" and op in HIST_OPS and not moment_histogram:
        # 8 fixed bins per channel; equally weighted channels.
        centers=HISTOGRAM_CENTERS[:,None]
        return np.mean([measure(op,a,b,centers) for a,b in zip(x.reshape(-1,8),y.reshape(-1,8))])
    if op in MATRIX+GAUSSIAN_DIVERGENCES+("gaussian_ot","mahalanobis","standardized_max","standardized_rms","shrinkage_bures","shrinkage_mahalanobis"):
        if moment_histogram:
            centers=ordered_mass_centers(index)
            mu,a=histogram_moments(x,centers);nu,b=histogram_moments(y,centers)
        elif metric=="covmom":
            p=(math.isqrt(1+4*len(x))-1)//2
            mu,nu=x[:p],y[:p];a=x[p:].reshape(p,p)-np.outer(mu,mu);b=y[p:].reshape(p,p)-np.outer(nu,nu)
        elif metric=="moments":
            p=len(x)//2;mu,nu=x[:p],y[:p];a=np.diag(np.maximum(0,x[p:]-mu**2));b=np.diag(np.maximum(0,y[p:]-nu**2))
        elif metric in ("comparison_psd","cka") and op in (*MATRIX,"shrinkage_bures"):
            p=math.isqrt(len(x));mu=nu=np.zeros(p);a=x.reshape(p,p);b=y.reshape(p,p)
        else:return None
        if op in ("standardized_max","standardized_rms"):
            # Descriptive standardized effects, not p-values or SEs.
            z=np.abs(mu-nu)/np.sqrt(np.maximum(0,(np.diag(a)+np.diag(b))/2)+RIDGE)
            return bounded(z.max() if op=="standardized_max" else np.sqrt(np.mean(z*z)))
        if op in ("shrinkage_bures","shrinkage_mahalanobis"):
            def shrink(c):
                c=psd(c)
                # Bures reference optimizer uses exactly this ridge-conditioned
                # shrinkage map; Mahalanobis applies its own ridge downstream.
                return .8*c+(.2*np.trace(c)/len(c)+(RIDGE if op=="shrinkage_bures" else 0.))*np.eye(len(c))
            return matrix_distance(op.removeprefix("shrinkage_"),mu,shrink(a),nu,shrink(b))
        return matrix_distance(op,mu,a,nu,b)
    if op in SUBSPACE and kind in ("tier_a_ext_gradient_subspace","tier_a_ext_task_gradient_subspace_interference"):
        p=math.isqrt(len(x));return subspace(op,x.reshape(p,p),y.reshape(p,p),min(3,p-1))
    if op in BINARY and kind=="tier_a_ext_paired_error_disagreement":return binary(op,x,y)
    if op in RFF_MMD_OPS and metric=="comparison_rff":return bounded(norm(x-y))
    if op in TIME and metric=="comparison_path":return trajectory(op,x.reshape(WINDOW,-1),y.reshape(WINDOW,-1))
    if op in QUANTILE_OPS and metric=="comparison_quantiles":
        delta=np.abs(x.reshape(5,-1)-y.reshape(5,-1))
        weights=np.array([.175,.2,.25,.2,.175])[:,None]
        return bounded(np.sqrt((weights*delta**2).sum(0)).mean() if op=="w2" else (weights*delta).sum(0).mean())
    return None

def compare_reports(a,b,layout):
    from .tier_a_reports import blocks,structural_absence
    op=layout["comparison"];view=layout["comparison_view"];groups={}
    for left,right in zip(blocks(a),blocks(b)):
        name,group,_,metric,sa,x=left;sb,y=right[-2:]
        if view!="native" or not compatible_block(op,metric,a.kind):continue
        if not sa and not sb:continue
        if not sa or not sb:
            if not structural_absence(a):continue
            v=1.
        else:v=native_distance(op,name,metric,x,y,a.kind)
        if v is not None:groups.setdefault(group,[]).append(float(np.clip(v,0,1)))
    if not groups:return None
    if op in ("conditional_mmd","conditional_energy"):
        # Conditional RMS emphasizes large conditional effects.
        def rms(v):
            if any(x>=1 for x in v):return 1.
            return bounded(np.sqrt(np.mean([(x/(1-x))**2 for x in v])))
        return float(np.mean([rms(v) for v in groups.values()]))
    return float(np.mean([np.mean(v) for v in groups.values()]))

def asymmetric(report):
    return report is not None and report.metric=="tier_a" and json.loads(report.space.split(":",1)[1]).get("comparison") in (*ASYMMETRIC,"gaussian_kl","density_power","pearson_chi2","neyman_chi2","directed_logdet","von_neumann","itakura_saito")
