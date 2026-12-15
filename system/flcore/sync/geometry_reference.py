"""Geometry-aware M2 reference ablations on delivered typed summaries.

No raw data. All weights are block observation support. Matrix barycenters
are ridge-conditioned, bounded-iteration approximations; arithmetic pooling
remains a distinct control. No covariance is inferred from mixed diagnostics.
"""
import json
from dataclasses import replace
import numpy as np
from .comparators import EPS,RIDGE,psd,sym_fn
from .tier_a_reports import blocks,pooled_report
from .comparison_registry import compatible_block
GEOMETRY_OPERATORS=("bures","log_euclidean","affine_invariant","quantile_w1","sliced_wasserstein","aitchison","reverse_kl","hellinger","js","tv")

def weighted_median(values,w):
    values=np.asarray(values,float);w=np.asarray(w,float);w=w/w.sum()
    order=np.argsort(values,axis=0,kind="stable")
    sorted_values=np.take_along_axis(values,order,axis=0)
    cumulative=np.cumsum(w[order],axis=0)
    return np.take_along_axis(sorted_values,np.argmax(cumulative>=.5,axis=0)[None,:],axis=0)[0]

def probability_center(values,w):
    # Minimize reverse KL on additively smoothed simplex coordinates.
    p=np.asarray(values,float);p=p/p.sum(1,keepdims=True)
    q=(p+EPS)/(1+EPS*p.shape[1])
    z=np.exp(np.average(np.log(q),axis=0,weights=w));z/=z.sum()
    floor=EPS/(1+EPS*p.shape[1])
    lo,hi=0.,1.
    for _ in range(64):
        mid=(lo+hi)/2
        if np.maximum(floor,mid*z).sum()>1:hi=mid
        else:lo=mid
    q=np.maximum(floor,lo*z)
    p=np.maximum(0.,q*(1+EPS*p.shape[1])-EPS)
    return p/p.sum()

def simplex_center(values,w,op):
    """Squared-Hellinger, JS or TV centers on the active simplex."""
    p=np.asarray(values,float);p=p/p.sum(1,keepdims=True)
    w=np.asarray(w,float);w=w/w.sum()
    active=(p>0).any(0);p=p[:,active];n=p.shape[1];m=len(p)
    if op=="hellinger":
        q=(w@np.sqrt(p))**2;q/=q.sum()
    elif op=="js":
        # Convex JS objective; fixed-point stationarity on union support.
        from scipy.special import logsumexp
        q=w@p
        for _ in range(2000):
            v=w@np.log(p+q);v=np.exp(v-logsumexp(v))
            err=np.max(np.abs(v-q));q=v
            if err<1e-10:break
        if err>1e-8:raise ArithmeticError("JS center stationarity tolerance")
    elif op=="tv":
        from scipy.optimize import linprog
        from scipy.sparse import eye,kron,hstack,vstack,csr_matrix
        R=kron(csr_matrix(np.ones((m,1))),eye(n,format="csr"));I=eye(m*n,format="csr")
        A=vstack((hstack((R,-I)),hstack((-R,-I))),format="csr")
        eq=csr_matrix(np.r_[np.ones(n),np.zeros(m*n)][None,:])
        fit=linprog(np.r_[np.zeros(n),np.repeat(w,n)],A_ub=A,b_ub=np.r_[p.ravel(),-p.ravel()],A_eq=eq,b_eq=[1.],bounds=(0,None),method="highs")
        if not fit.success or np.max(A@fit.x-np.r_[p.ravel(),-p.ravel()])>1e-7:raise ArithmeticError("TV center constraints")
        q=np.maximum(fit.x[:n],0.);q/=q.sum()
    else:raise ValueError(op)
    out=np.zeros(len(active));out[active]=q
    return out

def matrix_center(values,w,op):
    w=np.asarray(w,float);w=w/w.sum()
    raw=np.stack([psd(v) for v in values]);d=raw.shape[-1];I=np.eye(d)
    if len(raw)==1:return raw[0]
    a=raw+RIDGE*I
    avg=lambda x:np.einsum("i,ijk->jk",w,np.asarray(x))
    sqrt=lambda x:sym_fn(x,np.sqrt,0.)
    invsqrt=lambda x:sym_fn(x,lambda v:v**-.5,RIDGE)
    log=lambda x:sym_fn(x,np.log,1e-15)
    exp=lambda x:sym_fn(x,np.exp,-np.inf)
    if op=="log_euclidean":s=exp(avg([log(x) for x in a]))
    elif op=="bures":
        s=avg(a)
        for _ in range(64):
            r=sqrt(s);ir=invsqrt(s);m=avg([sqrt(r@x@r) for x in a])
            nxt=psd(ir@m@m@ir)
            err=np.linalg.norm(nxt-s)/max(RIDGE,np.linalg.norm(s));s=nxt
            if err<1e-8:break
    elif op=="affine_invariant":
        s=exp(avg([log(x) for x in a]))
        def objective(x):
            ir=invsqrt(x)
            return float(sum(wi*np.linalg.norm(log(ir@y@ir))**2 for wi,y in zip(w,a)))
        for _ in range(64):
            r=sqrt(s);ir=invsqrt(s);m=avg([log(ir@x@ir) for x in a])
            if np.linalg.norm(m)<1e-7:break
            old=objective(s);accepted=False
            for j in range(12):
                nxt=psd(r@exp(m*(.5**j))@r)
                if objective(nxt)<=old+1e-10:s=nxt;accepted=True;break
            if not accepted:break
    else:raise ValueError(op)
    return psd(s-RIDGE*I)

def geometric_center(records,template):
    ordinary=pooled_report(records,template,True)
    op=json.loads(template.space.split(":",1)[1]).get("comparison")
    if op not in GEOMETRY_OPERATORS:raise ValueError("unsupported reference geometry")
    result=[]
    for group,baseline in zip(zip(*(blocks(r) for r in records)),blocks(ordinary)):
        name,_,n,metric,s,default=baseline
        active=[(b[-2],b[-1]) for b in group if b[-2]>0]
        if not active or not compatible_block(op,metric,template.kind):
            result.extend((s,*default));continue
        w=np.asarray([a for a,_ in active]);v=np.asarray([b for _,b in active]);w=w/w.sum()
        if op in ("quantile_w1","sliced_wasserstein"):q=weighted_median(v,w)
        elif op in ("reverse_kl","aitchison","hellinger","js","tv"):
            width=8 if metric=="comparison_hist" else 4 if metric=="comparison_probability_rows" else n
            center=(lambda x:probability_center(x,w)) if op in ("reverse_kl","aitchison") else (lambda x:simplex_center(x,w,op))
            q=np.concatenate([center(v[:,j:j+width]) for j in range(0,n,width)])
        else:
            if metric=="covmom":
                d=(int(np.sqrt(1+4*n))-1)//2;mu=v[:,:d]
                cov=v[:,d:].reshape(-1,d,d)-mu[:,:,None]*mu[:,None,:]
            elif metric=="moments":
                d=n//2;mu=v[:,:d];cov=np.array([np.diag(np.maximum(0,z[d:]-z[:d]**2)) for z in v])
            else:
                d=int(np.sqrt(n));cov=v.reshape(-1,d,d);mu=None
            center=matrix_center(cov,w,op)
            if mu is None:q=center.flatten()
            else:
                mean=w@mu
                second=center+np.outer(mean,mean)
                q=np.r_[mean,np.diag(second) if metric=="moments" else second.flatten()]
        result.extend((s,*map(float,q)))
    out=replace(ordinary,counts=tuple(result))
    if not out.valid():raise ArithmeticError("invalid geometry reference")
    return out
