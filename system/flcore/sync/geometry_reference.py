"""Geometry-aware M2 reference ablations on delivered typed summaries.

No raw data. All weights are block observation support. Matrix barycenters
are ridge-conditioned, bounded-iteration approximations; arithmetic pooling
remains a distinct control. No covariance is inferred from mixed diagnostics.
"""
import json
from dataclasses import replace
import numpy as np
from .comparators import EPS,RIDGE,psd,sym_fn,squared_dist,sinkhorn_cost,finite_mass_transport
from .tier_a_reports import blocks,pooled_report
from .comparison_registry import compatible_block,signal_index
GEOMETRY_OPERATORS=("bures","log_euclidean","affine_invariant","quantile_w1","sliced_wasserstein","aitchison","reverse_kl","hellinger","js","tv",
                    "shrinkage_bures","directed_logdet","von_neumann","w1","w2","sinkhorn","circular_w1","circular_w2","copula_w1","copula_w2","copula_sinkhorn","glcm_w1","glcm_w2","unbalanced_w1","hellinger_kantorovich","lbp_hamming_w1")
DEFAULT_GEOMETRY={**dict.fromkeys((2,6,21),"js"),**dict.fromkeys((18,50,74,79,96,97,98,100,103,107,108,109,115,116,117,134,173,174,175,181),"tv")}
def supports_geometry_index(i,op):
    if op=="default":return i in DEFAULT_GEOMETRY
    # Bregman right centers on covariance-only PSD views are exactly the
    # existing arithmetic matrix pool. Keep only distinct within-covariance
    # centers on reports containing first and second moments.
    if op in ("directed_logdet","von_neumann"):return i in (1,10,11,12,16,35,81,169,170,171,172)
    return op in GEOMETRY_OPERATORS

def transport_lp_center(values,w,cost,power=1,unbalanced=False):
    """Finite-grid transport Frechet center with a common target measure.
    W2 uses squared cost; W1 uses ground distance. Unbalanced W1 uses the
    same unit creation/destruction cost as the registered flat metric.
    """
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    p=np.asarray(values,float);w=np.asarray(w,float);w=w/w.sum()
    if not unbalanced:p=p/p.sum(1,keepdims=True)
    n=p.shape[1];rows=[];cols=[];data=[];rhs=[];objective=list(np.ones(n) if unbalanced else np.zeros(n));offset=n;row=0
    for wi,v in zip(w,p):
        ids=np.flatnonzero(v>0);m=len(ids);ix=np.arange(m*n)+offset
        rows.extend((row+np.repeat(np.arange(m),n)).tolist());cols.extend(ix.tolist());data.extend([1.]*(m*n))
        rows.extend((row+m+np.tile(np.arange(n),m)).tolist());cols.extend(ix.tolist());data.extend([1.]*(m*n))
        rows.extend((row+m+np.arange(n)).tolist());cols.extend(range(n));data.extend([-1.]*n)
        rhs.extend(v[ids]);rhs.extend([0.]*n)
        objective.extend((wi*(cost[ids,:]-2 if unbalanced else cost[ids,:]**power)).ravel().tolist())
        offset+=m*n;row+=m+n
    if unbalanced:
        rows.extend([row]*n);cols.extend(range(n));data.extend([1.]*n);rhs.append(1.);row+=1
    A=coo_matrix((data,(rows,cols)),shape=(row,offset)).tocsr()
    fit=linprog(objective,**({"A_ub":A,"b_ub":rhs} if unbalanced else {"A_eq":A,"b_eq":rhs}),bounds=(0,None),method="highs")
    if not fit.success:raise ArithmeticError("transport center optimization failed")
    residual=A@fit.x-np.asarray(rhs)
    if (residual.max() if unbalanced else np.abs(residual).max())>1e-7:raise ArithmeticError("transport center marginal tolerance")
    q=np.maximum(0.,fit.x[:n])
    return q if unbalanced else q/q.sum()

def sinkhorn_center(values,w,cost,eps):
    """Bounded-iteration debiased Sinkhorn center on the fixed simplex.
    Mirror descent uses the dual gradient of the same KL-regularized
    Sinkhorn divergence; every accepted iterate decreases its objective.
    A finite numerical center, not a claim of exact global minimization.
    """
    p=np.asarray(values,float);p=p/p.sum(1,keepdims=True);w=np.asarray(w,float);w=w/w.sum()
    if len(p)==1:return p[0].copy()
    q=np.maximum(w@p,1e-10);q/=q.sum()
    self_cost=sum(wi*sinkhorn_cost(a,a,cost,eps) for wi,a in zip(w,p))
    def objective(q):
        own,u,v=sinkhorn_cost(q,q,cost,eps,True)
        vals=[sinkhorn_cost(a,q,cost,eps,True) for a in p]
        value=sum(wi*z[0] for wi,z in zip(w,vals))-.5*(self_cost+own)
        grad=eps*(sum(wi*z[2] for wi,z in zip(w,vals))-.5*(u+v))
        return float(value),grad
    value,g=objective(q)
    for _ in range(64):
        accepted=False
        for j in range(14):
            logq=np.log(q)-(.5**j)*g;z=np.exp(logq-logq.max());z=np.maximum(z,1e-12);z/=z.sum()
            v,grad=objective(z)
            if v<=value+1e-10:
                accepted=True;break
        if not accepted or np.max(np.abs(z-q))<1e-9 or value-v<1e-10:break
        q,value,g=z,v,grad
    return q

def hk_center(values,w):
    """Finite entropy-transport squared-HK center via alternating target
    marginal minimization. All iterates retain subprobability mass.
    """
    p=np.asarray(values,float);w=np.asarray(w,float);w=w/w.sum()
    if len(p)==1:return p[0].copy()
    q=w@p
    if q.sum()==0:return q
    q=np.maximum(q,1e-10);q=q/max(1.,q.sum())
    def evaluate(q):
        pairs=[finite_mass_transport(v,q,"hellinger_kantorovich",return_target=True) for v in p]
        return float(sum(wi*z[0]**2 for wi,z in zip(w,pairs))),sum(wi*z[1] for wi,z in zip(w,pairs))
    value,nxt=evaluate(q)
    for _ in range(64):
        nxt=np.maximum(0.,nxt);nxt=nxt/max(1.,nxt.sum())
        if np.max(np.abs(nxt-q))<1e-8:break
        v,target=evaluate(nxt)
        if v>value+2e-5:break
        q,value,nxt=nxt,v,target
    return q

def hamming_center(values,w):
    """Exact W1 Frechet center on a binary hypercube via edge flows.

    Shortest-path distance with edge cost 1/bits equals normalized
    Hamming ground distance. A sparse shared-target LP avoids the dense
    state-by-state couplings of the 256-cell texture codebook.
    """
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    p=np.asarray(values,float);p=p/p.sum(1,keepdims=True)
    w=np.asarray(w,float);w=w/w.sum()
    m,n=p.shape;bits=int(np.log2(n))
    if n!=2**bits or not 1<=bits<=8:raise ValueError("invalid Hamming codebook")
    src=np.repeat(np.arange(n),bits)
    dst=(np.arange(n)[:,None]^(1<<np.arange(bits))).ravel()
    ne=len(src);rows=[];cols=[];data=[]
    for i in range(m):
        ix=n+i*ne+np.arange(ne)
        rows.extend((i*n+src).tolist());cols.extend(ix.tolist());data.extend([1.]*ne)
        rows.extend((i*n+dst).tolist());cols.extend(ix.tolist());data.extend([-1.]*ne)
        rows.extend((i*n+np.arange(n)).tolist());cols.extend(range(n));data.extend([1.]*n)
    rows.extend([m*n]*n);cols.extend(range(n));data.extend([1.]*n)
    A=coo_matrix((data,(rows,cols)),shape=(m*n+1,n+m*ne)).tocsr()
    rhs=np.r_[p.ravel(),1.]
    objective=np.r_[np.zeros(n),np.repeat(w/bits,ne)]
    fit=linprog(objective,A_eq=A,b_eq=rhs,bounds=(0,None),method="highs")
    if not fit.success or np.max(np.abs(A@fit.x-rhs))>1e-7:raise ArithmeticError("Hamming center flow constraints")
    q=np.maximum(0.,fit.x[:n]);return q/q.sum()

def transport_reference(values,w,op,metric):
    n=values.shape[1]
    if metric=="comparison_probability_rows":
        return np.concatenate([transport_reference(values[:,j:j+4],w,op,"tv") for j in range(0,n,4)])
    if op=="lbp_hamming_w1":return hamming_center(values,w)
    if op in ("unbalanced_w1","hellinger_kantorovich"):
        if op=="hellinger_kantorovich":return hk_center(values,w)
        z=np.array([-3.,-1.5,-.625,-.125,.125,.625,1.5,3.])/4
        return transport_lp_center(values,w,np.abs(z[:,None]-z[None,:]),unbalanced=True)
    if op.startswith("circular_"):
        z=np.arange(n)/n;d=np.abs(z[:,None]-z[None,:]);cost=np.minimum(d,1-d)
    elif op.startswith("copula_"):
        z=np.array([(i%4,(i//4)%4,i//16) for i in range(64)],float)/4+.125
        cost=np.sqrt(squared_dist(z,z))
    elif op.startswith("glcm_"):
        z=np.array([(i//8,i%8) for i in range(64)],float)/7;cost=np.sqrt(squared_dist(z,z))
        return np.concatenate([.5*transport_lp_center(values[:,j:j+64],w,cost,2 if op.endswith("w2") else 1) for j in range(0,n,64)])
    else:
        z=np.array([-3.,-1.5,-.625,-.125,.125,.625,1.5,3.]) if metric=="comparison_hist" else (np.arange(n)+.5)/n
        cost=np.abs(z[:,None]-z[None,:])
        if metric=="comparison_hist" and n>8:
            return np.concatenate([transport_reference(values[:,j:j+8],w,op,metric) for j in range(0,n,8)])
    if op in ("sinkhorn","copula_sinkhorn"):return sinkhorn_center(values,w,cost**2,.1 if op=="copula_sinkhorn" else 1.)
    return transport_lp_center(values,w,cost,2 if op.endswith("w2") else 1)


def weighted_median(values,w):
    values=np.asarray(values,float);w=np.asarray(w,float);w=w/w.sum()
    order=np.argsort(values,axis=0,kind="stable")
    sorted_values=np.take_along_axis(values,order,axis=0)
    cumulative=np.cumsum(w[order],axis=0)
    return np.take_along_axis(sorted_values,np.argmax(cumulative>=.5,axis=0)[None,:],axis=0)[0]

def probability_center(values,w):
    # Reverse KL and squared CLR/Aitchison losses have the same weighted
    # geometric center on this smoothed simplex. Each smoothed coordinate
    # is >= floor and the sum of weighted geometric means is <= 1 (AM-GM),
    # so closure preserves the floor in exact arithmetic.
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
    if op in ("directed_logdet","von_neumann"):return avg(raw)
    if op=="shrinkage_bures":
        # Optimize the ridge-conditioned squared Bures loss after the same
        # linear shrinkage map; PSD projected gradient with descent check.
        shrink=lambda x:.8*x+.2*np.trace(x)/d*I+RIDGE*I
        targets=[shrink(x) for x in raw]
        def objective(x):
            S=shrink(x);R=sqrt(S);IR=invsqrt(S);roots=[sqrt(R@y@R) for y in targets]
            value=float(sum(wi*max(0.,np.trace(S+y)-2*np.trace(z)) for wi,y,z in zip(w,targets,roots)))
            G=I-IR@avg(roots)@IR
            return value,.8*G+.2*np.trace(G)/d*I
        s=avg(raw);v,g=objective(s)
        for _ in range(64):
            accepted=False
            for j in range(20):
                nxt=psd(s-(.5**j)*g);value,grad=objective(nxt)
                if value<=v+1e-12:accepted=True;break
            if not accepted or np.linalg.norm(nxt-s)<1e-8 or v-value<1e-12:break
            s,v,g=nxt,value,grad
        return s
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
    selected=json.loads(template.space.split(":",1)[1]).get("comparison","default")
    index=signal_index(template.kind)
    if not supports_geometry_index(index,selected):raise ValueError("unsupported reference geometry")
    op=DEFAULT_GEOMETRY[index] if selected=="default" else selected
    result=[]
    for group,baseline in zip(zip(*(blocks(r) for r in records)),blocks(ordinary)):
        name,_,n,metric,s,default=baseline
        active=[(b[-2],b[-1]) for b in group if b[-2]>0]
        if not active or not (metric==op if selected=="default" else compatible_block(op,metric,template.kind)):
            result.extend((s,*default));continue
        w=np.asarray([a for a,_ in active]);v=np.asarray([b for _,b in active]);w=w/w.sum()
        if op in ("quantile_w1","sliced_wasserstein"):q=weighted_median(v,w)
        elif op in ("w1","w2","sinkhorn","circular_w1","circular_w2","copula_w1","copula_w2","copula_sinkhorn","glcm_w1","glcm_w2","unbalanced_w1","hellinger_kantorovich","lbp_hamming_w1"):
            q=transport_reference(v,w,op,metric)
        elif op in ("reverse_kl","aitchison","hellinger","js","tv"):
            width=8 if metric=="comparison_hist" else 4 if metric=="comparison_probability_rows" else n
            mass=1.
            if template.kind in ("tier_a_functional","tier_a_ext_support_coverage"):
                from .tier_a_reports import probability_row_width
                widths=[probability_row_width(template.kind,n,row) for row in v]
                if widths[0] is None or any(z!=widths[0] for z in widths):
                    raise ValueError("unaligned public prediction rows")
                width=widths[0]
            elif template.kind=="tier_a_ext_graylevel_cooccurrence":
                if n!=128 or not np.allclose(v.reshape(len(v),2,64).sum(-1),.5,atol=1e-6):
                    raise ValueError("invalid directional texture masses")
                width=64;mass=.5
            center=(lambda x:probability_center(x,w)) if op in ("reverse_kl","aitchison") else (lambda x:simplex_center(x,w,op))
            q=np.concatenate([mass*center(v[:,j:j+width]) for j in range(0,n,width)])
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
