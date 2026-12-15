"""Small graph and persistence comparisons, independent of PyTorch."""
import math
import numpy as np
from scipy.optimize import linear_sum_assignment

def diagram_distance(a,b,mode):
    """Exact finite-diagram matching, L-infinity ground cost, diagonal copies.
    Wp is unnormalized sum(cost**p)**(1/p); essential bars are excluded.
    """
    a=np.asarray(a,float).reshape(-1,2);b=np.asarray(b,float).reshape(-1,2)
    if not np.isfinite(a).all() or not np.isfinite(b).all() or np.any(a[:,1]<a[:,0]) or np.any(b[:,1]<b[:,0]):
        raise ValueError("invalid persistence diagram")
    m,n=len(a),len(b)
    if m+n==0:return 0.
    cost=np.zeros((m+n,m+n),float)
    if m and n:cost[:m,:n]=np.abs(a[:,None,:]-b[None,:,:]).max(2)
    if m:cost[:m,n:]=(a[:,1]-a[:,0])[:,None]/2
    if n:cost[m:,:n]=(b[:,1]-b[:,0])[None,:]/2
    if mode=="bottleneck":
        values=np.unique(cost);lo=0;hi=len(values)-1
        while lo<hi:
            j=(lo+hi)//2
            invalid=cost>values[j];r,c=linear_sum_assignment(invalid)
            if invalid[r,c].any():lo=j+1
            else:hi=j
        return float(values[lo])
    if mode not in ("w1","w2"):raise ValueError(mode)
    p=1 if mode=="w1" else 2
    r,c=linear_sum_assignment(cost**p)
    return float((cost[r,c]**p).sum()**(1/p))

def pairwise(x):
    x=np.asarray(x,float)
    return np.sqrt(np.maximum(0.,((x[:,None]-x[None,:])**2).sum(-1)))

def mst_edges(distance):
    """Dense deterministic Kruskal including zero-cost duplicate-point edges."""
    d=np.asarray(distance,float);n=len(d);parent=list(range(n))
    def root(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]];a=parent[a]
        return a
    out=[]
    for _,a,b in sorted((d[a,b],a,b) for a in range(n) for b in range(a+1,n)):
        u,v=root(a),root(b)
        if u!=v:
            parent[u]=v;out.append((a,b,1.))
            if len(out)==n-1:break
    return out

def knn_edges(distance,k=3):
    d=np.array(distance,float,copy=True);n=len(d);np.fill_diagonal(d,np.inf)
    weight={}
    for a in range(n):
        for b in np.argsort(d[a],kind="stable")[:min(k,n-1)]:
            key=tuple(sorted((a,int(b))));weight[key]=weight.get(key,0.)+1.
    return [(a,b,w) for (a,b),w in sorted(weight.items())]

def mixing(edges,labels):
    """Cross-edge fraction and signed permutation-standardized deviation.
    Exact mean and variance conditional on fixed graph, fixed domain counts.
    This is a descriptive effect, not a p-value or independence assertion.
    """
    y=np.asarray(labels,bool);n=len(y);a=int(y.sum());b=n-a
    if n<4 or not a or not b or not edges:return None
    p=2*a*b/(n*(n-1));shared=a*b/(n*(n-1))
    disjoint=4*a*(a-1)*b*(b-1)/(n*(n-1)*(n-2)*(n-3))
    total=sum(w for _,_,w in edges);obs=sum(w for u,v,w in edges if y[u]!=y[v])
    var=sum(w*w*p*(1-p) for _,_,w in edges)
    for i,(u,v,w) in enumerate(edges):
        for j in range(i):
            x,z,q=edges[j]
            var+=2*w*q*((shared if len({u,v,x,z})<4 else disjoint)-p*p)
    return np.array([obs/total,(obs-total*p)/math.sqrt(max(var,1e-12))])


def minimum_matching_edges(distance):
    """Exact minimum-cost perfect non-bipartite matching; checked vertex constraints."""
    from scipy.optimize import milp,Bounds,LinearConstraint
    from scipy.sparse import coo_matrix
    d=np.asarray(distance,float);n=len(d)
    if n<2 or n%2 or d.shape!=(n,n) or not np.isfinite(d).all() or np.any(d<0):raise ValueError("matching distance")
    a,b=np.triu_indices(n,1);m=len(a)
    A=coo_matrix((np.ones(2*m),(np.r_[a,b],np.tile(np.arange(m),2))),shape=(n,m)).tocsc()
    result=milp(d[a,b],integrality=np.ones(m),bounds=Bounds(np.zeros(m),np.ones(m)),
                constraints=LinearConstraint(A,np.ones(n),np.ones(n)),options={"mip_rel_gap":0.})
    if not result.success:raise ArithmeticError("minimum matching failed")
    chosen=np.rint(result.x).astype(int)
    if np.max(np.abs(result.x-chosen))>1e-6 or np.any(A@chosen!=1):raise ArithmeticError("matching vertex constraints failed")
    return [(int(u),int(v),1.) for u,v,k in zip(a,b,chosen) if k]

def generalized_edge_count(edges,labels):
    """Weighted within-domain edge counts and exact permutation covariance.
    Quadratic effect is descriptive; no asymptotic or exchangeable p-value.
    """
    y=np.asarray(labels,bool);n=len(y);a=int(y.sum());b=n-a
    if n<4 or min(a,b)<2 or not edges:return None
    def fall(x,k):
        return math.prod(x-i for i in range(k)) if x>=k else 0
    pa,pb=fall(a,2)/fall(n,2),fall(b,2)/fall(n,2)
    total=sum(w for _,_,w in edges)
    if total<=0:return None
    obs=np.array([sum(w for u,v,w in edges if y[u] and y[v]),sum(w for u,v,w in edges if not y[u] and not y[v])])
    mu=total*np.array([pa,pb]);C=np.zeros((2,2))
    for u,v,w in edges:
        for i,j,z in edges:
            k=len({u,v,i,j});weight=w*z
            C[0,0]+=weight*(fall(a,k)/fall(n,k)-pa*pa)
            C[1,1]+=weight*(fall(b,k)/fall(n,k)-pb*pb)
            C[0,1]+=weight*((fall(a,2)*fall(b,2)/fall(n,4) if k==4 else 0)-pa*pb)
    C[1,0]=C[0,1]
    if np.linalg.eigvalsh(C).max()<=1e-12:return None
    d=obs-mu;score=max(0.,float(d@np.linalg.pinv(C,hermitian=True,rcond=1e-10)@d))
    return np.r_[obs/total,score]
