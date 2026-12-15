"""Fixed-reference multivariate sequential ranking. Descriptive, not p-values."""
import numpy as np
from .tier_a_reports import blocks
from .policies import distance
MODES=("off","mewma","mcusum","kernel_scan")

def vector(cur,ref):
    if distance(cur,ref) is None:return None
    out=[]
    for a,b in zip(blocks(cur),blocks(ref)):
        name,group,n,metric,sa,x=a;sb,y=b[-2:]
        if group!="current":continue
        if not sa or not sb:return None
        x=np.asarray(x,float);y=np.asarray(y,float)
        if metric in ("js","tv"):
            x=x/x.sum();y=y/y.sum();v=np.abs(x-y)
        elif metric=="unit_l1":v=np.abs(x-y)
        else:v=np.abs(x-y)/(np.abs(x)+np.abs(y)+.05)
        ix=np.linspace(0,n-1,min(8,n)).round().astype(int)
        out.extend(v[ix].tolist())
    return np.asarray(out,float) if out else None

def step(state,x,r,task,mode):
    if mode not in MODES[1:]:raise ValueError(mode)
    if x is None:
        state.clear();return None
    x=np.asarray(x,float)
    if not np.isfinite(x).all() or np.any((x<0)|(x>1)):raise ValueError("invalid vector novelty")
    if state.get("task")!=task or state.get("round")!=r-1 or state.get("dim")!=len(x):
        state.clear();state.update(task=task,dim=len(x),fit=[],history=[])
    state["round"]=r
    state["history"]=[*state["history"],x.tolist()][-8:]
    if len(state["fit"])<3:
        state["fit"].append(x.tolist());return None
    if mode=="kernel_scan":
        h=np.asarray(state["history"]);m=min(3,len(h)//2)
        if m<2:return None
        a,b=h[-2*m:-m],h[-m:]
        kernel=lambda u,v:np.exp(-np.mean((u[:,None,:]-v[None,:,:])**2,axis=-1)/.08)
        z=max(0.,float(kernel(a,a).mean()+kernel(b,b).mean()-2*kernel(a,b).mean()))
        return z/(1+z)
    if "whitener" not in state:
        a=np.asarray(state["fit"]);mu=a.mean(0);C=(a-mu).T@(a-mu)/len(a)
        C=.5*C+.5*np.diag(np.diag(C))+.01*np.eye(len(x))
        vals,U=np.linalg.eigh(C)
        state["mu"]=mu.tolist();state["whitener"]=((U/np.sqrt(vals))@U.T).tolist()
    v=np.asarray(state["whitener"])@(x-np.asarray(state["mu"]))
    old=np.asarray(state.get("accumulator",np.zeros(len(x))))
    if mode=="mewma":z=.35*v+.65*old
    else:
        u=old+v;norm=np.linalg.norm(u);z=u*max(0.,1-.5*np.sqrt(len(x))/max(norm,1e-12))
    state["accumulator"]=z.tolist()
    q=float(np.linalg.norm(z)/np.sqrt(len(z)))
    return q/(1+q)

def observe(state,cur,r,threshold,mode):
    from .shift_references import update
    ref=state.get("fixed")
    if cur is None or ref is None or ref.task!=cur.task:ref=None
    _,identity=update(state,cur,r,"fixed",threshold)
    v=vector(cur,ref) if cur is not None and ref is not None else None
    task=cur.task if cur is not None else state.get("task")
    score=step(state.setdefault("multivariate",{}),v,r,task,mode)
    return score,identity
