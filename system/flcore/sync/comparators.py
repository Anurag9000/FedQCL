"""Typed statistical comparisons on communicated summaries, never raw examples.

All 95 original descriptors can be monitored via a fixed 6-observation history
of a shared two-dimensional projection per block. A 5x5 fixed support histogram
is exactly poolable (equal-length block windows); trajectory pooling is an
explicit aligned descriptor-centroid, NOT pooled private observations. Native
comparators preserve the original block structure and use declared types only.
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

def bounded(x):
    x=max(0.,float(x));return x/(1+x) if math.isfinite(x) else 1.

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
    # Common additive smoothing, fixed mass independent of sample count.
    p=probability(p+EPS);q=probability(q+EPS)
    kl=lambda a,b:float(np.dot(a,np.log(a/b)))
    if op=="kl":return bounded(kl(p,q))
    if op=="reverse_kl":return bounded(kl(q,p))
    if op=="jeffreys":return bounded(kl(p,q)+kl(q,p))
    if op=="renyi":return bounded(np.log(np.sum(p*p/q))) # alpha=2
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

def sinkhorn_cost(p,q,c,eps=.2):
    # Log-domain Sinkhorn, KL regularization against product marginals.
    from scipy.special import logsumexp
    a=p>0;b=q>0;p=p[a];q=q[b];c=c[np.ix_(a,b)]
    lp=np.log(p);lq=np.log(q);u=np.zeros_like(p);v=np.zeros_like(q)
    for _ in range(400):
        u=-logsumexp(lq[None,:]+v[None,:]-c/eps,axis=1)
        v=-logsumexp(lp[:,None]+u[:,None]-c/eps,axis=0)
        plan=np.exp(lp[:,None]+lq[None,:]+u[:,None]+v[None,:]-c/eps)
        if max(np.abs(plan.sum(1)-p).max(),np.abs(plan.sum(0)-q).max())<1e-8:break
    if max(np.abs(plan.sum(1)-p).max(),np.abs(plan.sum(0)-q).max())>1e-5:
        raise ArithmeticError("Sinkhorn marginal tolerance not met")
    return float(np.sum(plan*(c+eps*(u[:,None]+v[None,:]-c/eps))))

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
    if op=="log_euclidean":return bounded(norm(sym_fn(a,np.log,RIDGE)-sym_fn(b,np.log,RIDGE)))
    if op=="affine_invariant":
        s=sym_fn(a,lambda x:1/np.sqrt(x),RIDGE)
        return bounded(norm(sym_fn(s@b@s,np.log,EPS)))
    if op=="logdet":
        logdet=lambda x:np.linalg.slogdet(x)[1]
        return bounded(logdet((a+b)/2)-.5*(logdet(a)+logdet(b)))
    raise ValueError(op)

def subspace(op,a,b):
    def basis(m):
        e,u=np.linalg.eigh((m+m.T)/2)
        # fixed rank-one; degenerate largest eigenspace has no identifiable axis
        if e[-1]<=EPS or (len(e)>1 and e[-1]-e[-2]<=EPS*max(1.,abs(e[-1]))):return None
        return u[:,-1]
    u,v=basis(a),basis(b)
    if u is None or v is None:return None
    cosine=np.clip(abs(u@v),0,1);s=np.sqrt(max(0.,1-cosine**2))
    if op=="principal_angles":return 2*np.arccos(cosine)/np.pi
    if op=="chordal":return s
    if op=="projection":return norm(np.outer(u,u)-np.outer(v,v))/np.sqrt(2)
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
    if op in PROBABILITY:return prob_distance(op,p,q)
    if op in CDF:return cdf_distance(op,p,q,z[:,0])
    if op in ("w1","w2"):return bounded(wasserstein(p,q,z[:,0],1 if op=="w1" else 2))
    if op=="sliced_wasserstein":
        directions=np.array([[1,0],[0,1],[1,1],[1,-1]],dtype=float)/np.array([[1],[1],[np.sqrt(2)],[np.sqrt(2)]]) if z.shape[1]==2 else np.ones((1,1))
        return bounded(np.mean([wasserstein(p,q,z@u,1) for u in directions]))
    if op in ("angular","canberra","bray_curtis"):return vector(op,p,q)
    if op in MATRIX+("mahalanobis","gaussian_ot")+SUBSPACE:
        mu,a=covariance(p,z);nu,b=covariance(q,z)
        return subspace(op,a,b) if op in SUBSPACE else matrix_distance(op,mu,a,nu,b)
    if op in BINARY:return binary(op,(p>0).astype(float),(q>0).astype(float))
    if op in TIME:
        if curves is None:raise ValueError("trajectory required")
        return trajectory(op,*curves)
    c=squared_dist(z,z);delta=p-q
    if op=="sinkhorn":return bounded(sinkhorn_cost(p,q,c)-.5*(sinkhorn_cost(p,p,c)+sinkhorn_cost(q,q,c)))
    if op in ("multiscale_mmd","conditional_mmd"):
        k=sum(np.exp(-c/(2*s*s)) for s in (.2,.5,1.))/3
        return bounded(np.sqrt(max(0.,delta@k@delta)))
    if op=="energy":return bounded(np.sqrt(max(0.,-delta@np.sqrt(c)@delta)))
    if op in SUPPORT:
        d=np.sqrt(c[np.ix_(p>0,q>0)])
        a,b=d.min(1),d.min(0)
        if op=="hausdorff":return bounded(max(a.max(),b.max()))
        if op=="chamfer":return bounded((a.mean()+b.mean())/2)
        # symmetric support miss rate, radius one grid step (0.4)
        return .5*((a>.40000001).mean()+(b>.40000001).mean())
    raise ValueError(op)

@lru_cache(maxsize=512)
def projection(seed,name,n):
    key=int.from_bytes(hashlib.sha256(repr((seed,name,n)).encode()).digest()[:8],"little")
    rng=np.random.default_rng(key)
    return rng.choice((-1.,1.),size=(2,n))/np.sqrt(n)

def wrap(report,client,args):
    """Attach typed comparator to a report. History is causal and checkpointed."""
    from .tier_a_reports import blocks,make_layout
    if report is None or getattr(args,"sync_comparison","default")=="default":return report
    if report.metric!="tier_a":raise ValueError("comparison axis requires A-series report")
    op=args.sync_comparison;view=args.sync_comparison_view
    layout=json.loads(report.space.split(":",1)[1])
    if view=="native":
        layout.update(comparison=op,comparison_view=view)
        return replace(report,space="tier_a:"+json.dumps(layout,sort_keys=True,separators=(",",":")))
    specs=[];values=[];support=0
    for name,group,n,metric,count,vec in blocks(report):
        key="comparison:"+report.kind+":"+str(report.task)+":"+name
        hist=client.signal_history.setdefault(key,[])
        if count:
            # Signed log compression with fixed shared projection. Never normalize
            # each window by its own variance (would erase scale shift).
            z=np.asarray(vec,dtype=float);z=np.sign(z)*np.log1p(np.abs(z))
            v=np.tanh(projection(args.seed,name,n)@z).tolist()
            if not hist or hist[-1][0]!=report.round:hist.append((report.round,v))
            hist[:]=hist[-WINDOW:]
        specs.append((name,group,25+2*WINDOW,"comparison_history"))
        if len(hist)==WINDOW and [r for r,_ in hist]==list(range(report.round-WINDOW+1,report.round+1)):
            path=np.array([v for _,v in hist]);idx=squared_dist(path,GRID).argmin(1)
            mass=np.bincount(idx,minlength=25)/WINDOW
            values.extend([float(WINDOW),*mass.tolist(),*path.flatten().tolist()]);support+=1
        else:values.extend([0.]*(1+25+2*WINDOW))
    if not support:return None
    space=json.loads(make_layout(specs,"comparison_history_v1:"+layout["coordinate"]).split(":",1)[1])
    space.update(comparison=op,comparison_view=view)
    return replace(report,labels=tuple(range(len(values))),counts=tuple(values),sample_count=WINDOW,
                   space="tier_a:"+json.dumps(space,sort_keys=True,separators=(",",":")))

def native_distance(op,name,metric,x,y,kind):
    x,y=np.asarray(x),np.asarray(y)
    if op in DIRECT:return vector(op,x,y)
    if metric=="comparison_hist":
        # 8 fixed bins per channel; equally weighted channels.
        centers=np.array([-3.,-1.5,-.55,-.05,.05,.55,1.5,3.])[:,None]
        return np.mean([measure(op,a,b,centers) for a,b in zip(x.reshape(-1,8),y.reshape(-1,8))])
    if op in PROBABILITY and metric in ("js","tv"):return prob_distance(op,x,y)
    if op in MATRIX+("gaussian_ot","mahalanobis"):
        if metric=="covmom":
            p=(math.isqrt(1+4*len(x))-1)//2
            mu,nu=x[:p],y[:p];a=x[p:].reshape(p,p)-np.outer(mu,mu);b=y[p:].reshape(p,p)-np.outer(nu,nu)
        elif metric=="moments":
            p=len(x)//2;mu,nu=x[:p],y[:p];a=np.diag(np.maximum(0,x[p:]-mu**2));b=np.diag(np.maximum(0,y[p:]-nu**2))
        else:return None
        return matrix_distance(op,mu,a,nu,b)
    if op in SUBSPACE and kind=="tier_a_ext_gradient_subspace":
        p=math.isqrt(len(x));return subspace(op,x.reshape(p,p),y.reshape(p,p))
    if op in BINARY and kind=="tier_a_ext_paired_error_disagreement":return binary(op,x,y)
    return None

def compare_reports(a,b,layout):
    from .tier_a_reports import blocks
    op=layout["comparison"];view=layout["comparison_view"];groups={}
    for left,right in zip(blocks(a),blocks(b)):
        name,group,_,metric,sa,x=left;sb,y=right[-2:]
        if view=="native":
            # Evaluate only declared compatible blocks, even when one side absent.
            compatible=(op in DIRECT or metric=="comparison_hist" or
                (op in PROBABILITY and metric in ("js","tv")) or
                (op in MATRIX+("gaussian_ot","mahalanobis") and metric in ("covmom","moments")) or
                (op in SUBSPACE and a.kind=="tier_a_ext_gradient_subspace") or
                (op in BINARY and a.kind=="tier_a_ext_paired_error_disagreement"))
            if not compatible:continue
        if not sa and not sb:continue
        if not sa or not sb:v=1.
        elif view=="history":
            v=measure(op,x[:25],y[:25],curves=(np.array(x[25:]).reshape(WINDOW,2),np.array(y[25:]).reshape(WINDOW,2)))
        else:v=native_distance(op,name,metric,x,y,a.kind)
        if v is not None:groups.setdefault(group,[]).append(float(np.clip(v,0,1)))
    return float(np.mean([np.mean(v) for v in groups.values()])) if groups else None

def asymmetric(report):
    return report is not None and report.metric=="tier_a" and json.loads(report.space.split(":",1)[1]).get("comparison") in ASYMMETRIC
