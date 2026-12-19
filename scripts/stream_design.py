"""Prespecified profiles and joint exact client-window allocation."""
import numpy as np

DOMAINS=("brightness","contrast","color","texture","high_frequency","edge_anisotropy","central_patch")

def validate_spec(s,n,tasks,windows):
    if s["schema"]!=1 or (s["clients"],s["tasks"],s["windows"])!=(n,tasks,windows):
        raise ValueError("controlled stream dimensions")
    if s["mode"]=="task_only":
        if (s["domain"],s["domain_bins"])!=("none",1):
            raise ValueError("task-only streams have no domain stratification")
        if {"task_order","intervention","workload_weights","alpha_schedule","target_joint"} & s.keys():
            raise ValueError("task-only streams cannot use allocation or intervention overrides")
        if "private_dirichlet" in s:
            from dirichlet_partition import validate_partition
            validate_partition(s["private_dirichlet"])
        checkpoints=s["counterfactual_rounds"]
        if len(set(checkpoints))!=len(checkpoints) or any(not 0<=r<tasks*windows for r in checkpoints):
            raise ValueError("counterfactual schedule")
        return
    if s["domain"] not in DOMAINS or not 2<=s["domain_bins"]<=10:
        raise ValueError("unsupported domain")
    if "task_order" in s:
        if s["mode"]!="named" or s["setting"]!="similar" or sorted(s["task_order"])!=list(range(tasks)) or any(type(v)!=int for v in s["task_order"]):raise ValueError("task permutation contract")
    if "intervention" in s:
        import sys
        from pathlib import Path
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
        from flcore.sync.interventions import validate
        if (n,tasks,windows)!=(5,5,10) or s["mode"]!="named" or s["setting"]!="similar":raise ValueError("intervention requires matched near-IID CIFAR setting")
        validate(s["intervention"],windows)
    if s["mode"] not in ("balanced_dynamic","dirichlet","custom","named","split_dynamic"):raise ValueError("stream mode")
    if not np.isfinite(s["alpha"]) or s["alpha"]<=0 or not 0<=s["temporal_persistence"]<=1:
        raise ValueError("alpha/persistence")
    if any(not 0<=s[k]<=1 for k in ("label_specialization","domain_specialization")):
        raise ValueError("specialization")
    if s["mode"]=="balanced_dynamic" and (n!=5 or windows!=10 or s["domain_bins"]!=5 or s["regimes"]!=["similar","clustered","separated","reassigned","conditional"]):
        raise ValueError("balanced schedule contract")
    if "alpha_schedule" in s and (len(s["alpha_schedule"]) not in (windows,tasks*windows) or any(not np.isfinite(x) or x<=0 for x in s["alpha_schedule"])):raise ValueError("alpha schedule")
    if s["mode"]=="split_dynamic" and (n,windows,s["domain_bins"])!=(10,10,5):raise ValueError("paired scale requires ten clients, ten windows, five domains")
    if s["mode"]=="named" and (n,windows,s["domain_bins"])!=(5,10,5):raise ValueError("named settings require five clients, ten windows, five domains")
    weights=np.asarray(s.get("workload_weights",[1]*n),float)
    if weights.shape!=(n,) or not np.isfinite(weights).all() or np.any(weights<=0):raise ValueError("workload weights")
    if len(set(s["counterfactual_rounds"]))!=len(s["counterfactual_rounds"]) or any(not 0<=r<tasks*windows for r in s["counterfactual_rounds"]):
        raise ValueError("counterfactual schedule")

def domain_scores(pixels,domain):
    # NHWC uint8 source coordinates. Use integer-valued deterministic scores
    # so ties have a portable sample-ID convention. No pixel transformation.
    x=np.asarray(pixels,dtype=np.int64)
    if x.ndim!=4 or x.shape[-1]!=3:raise ValueError("expected NHWC RGB source images")
    if domain=="brightness":return x.sum((1,2,3))
    if domain=="contrast":
        v=x.reshape(len(x),-1);return v.shape[1]*(v*v).sum(1)-v.sum(1)**2
    if domain=="color":return (x[...,0]-x[...,2]).sum((1,2))
    g=x.sum(-1)
    if domain=="texture":
        c=g[:,1:-1,1:-1];code=np.zeros(c.shape,dtype=np.uint8)
        for j,(a,b) in enumerate(((0,0),(0,1),(0,2),(1,2),(2,2),(2,1),(2,0),(1,0))):
            code|=((g[:,a:a+c.shape[1],b:b+c.shape[2]]>=c).astype(np.uint8)<<j)
        # Within-image number of occupied local binary patterns.
        return np.asarray([len(np.unique(v)) for v in code],dtype=np.int64)
    if domain=="high_frequency":
        lap=4*g[:,1:-1,1:-1]-g[:,:-2,1:-1]-g[:,2:,1:-1]-g[:,1:-1,:-2]-g[:,1:-1,2:]
        return (lap*lap).sum((1,2))
    if domain=="edge_anisotropy":
        dx=np.diff(g,axis=2);dy=np.diff(g,axis=1)
        return (dx*dx).sum((1,2))-(dy*dy).sum((1,2))
    if domain=="central_patch":
        H,W=g.shape[1:];patch=g[:,H//4:3*H//4,W//4:3*W//4]
        return H*W*patch.sum((1,2))-patch.shape[1]*patch.shape[2]*g.sum((1,2))
    raise ValueError(domain)

def domain_ids(ids,pixels,bins,domain="brightness"):
    # Stable within-class equal-frequency ranks on the declared source statistic.
    scores=domain_scores(pixels,domain)
    order=np.lexsort((ids,scores))
    return [ids[part] for part in np.array_split(order,bins)]

def window_workloads(spec,total):
    n,w=spec["clients"],spec["windows"]
    if spec["mode"]=="split_dynamic":
        parent=window_workloads({**spec,"mode":"balanced_dynamic","clients":5},total)
        return np.column_stack(((parent+1)//2,parent//2)).ravel()
    weights=np.asarray(spec.get("workload_weights",[1]*n),dtype=float)
    ideal=np.tile(weights/weights.sum(),w)*total/w
    rows=np.floor(ideal).astype(int)
    rows[np.argsort(-(ideal-rows),kind="stable")[:total-rows.sum()]]+=1
    return rows

def group_profiles(groups,c,strength):
    n=len(groups);p=np.full((n,c),(1-strength)/c);offset=0
    for g in sorted(set(groups)):
        ids=[i for i in range(n) if groups[i]==g];size=len(ids)*c//n
        if not size:raise ValueError("empty class group")
        p[ids,offset:offset+size]+=strength/size;offset+=size
    if offset!=c:raise ValueError("class groups not divisible")
    return p

def balanced_dirichlet(rng,n,c,alpha):
    # Fixed task inventory and equal client mass: project the Dirichlet
    # draw onto both margins. Alpha refers to the seed draw, not final TV.
    x=np.maximum(rng.dirichlet(np.full(c,alpha),n),1e-12)
    for _ in range(10000):
        x/=x.sum(1,keepdims=True);x*= (n/c)/x.sum(0,keepdims=True)
        if np.max(np.abs(x.sum(1)-1))<1e-10:return x/x.sum(1,keepdims=True)
    raise ValueError("Dirichlet balancing did not converge")

def named_profiles(spec,task,c,rng):
    n,w,d=spec["clients"],spec["windows"],spec["domain_bins"]
    kind=spec["setting"];strength=spec["label_specialization"]
    uniform=np.full((n,c),1/c);groups=[0,0,0,1,1];swapped=[1,0,0,0,1]
    base=group_profiles(groups,c,strength);other=group_profiles(swapped,c,strength)
    sep=group_profiles(list(range(n)),c,strength)
    alpha=balanced_dirichlet(rng,n,c,spec["alpha"]) if kind=="alpha" else None
    result=[];schedule=[]
    for r in range(w):
        p=uniform.copy();q=np.full((n,c,d),1/d);g=list(range(n));phase=kind
        if kind=="similar":phase="similar"
        elif kind=="moderate":p=group_profiles(g,c,.54)
        elif kind=="separated":p=sep
        elif kind in ("clustered","unequal"):p=base;g=groups;phase="clustered"
        elif kind=="four_groups":g=[0,0,1,2,3];p=group_profiles(g,c,strength)
        elif kind in ("abrupt","recurring","gradual_recurring","gradual"):
            mix={"abrupt":[0]*5+[1]*5,"recurring":[0,0,1,1,0,0,1,1,0,0],
                 "gradual_recurring":[0,.25,.5,.75,1,1,.75,.5,.25,0],
                 "gradual":np.linspace(0,1,w)}[kind][r]
            p=(1-mix)*base+mix*other;g=groups if mix<.5 else swapped
        elif kind in ("asynchronous","common_drift"):
            # Each client occupies opposite class halves for five windows,
            # conserving the global inventory even with asynchronous phases.
            for i in range(n):
                shift=i*2 if kind=="asynchronous" else 0
                side=int((r+shift)%w>=w//2)
                p[i]=(1-strength)/c
                p[i,side*(c//2):(side+1)*(c//2)]+=strength/(c//2)
        elif kind in ("conditional","conditional_dynamic"):
            phase="conditional"
            for i in range(n):
                j=(i+(1 if kind=="conditional_dynamic" and r>=5 else 0))%d
                q[i]=(1-spec["domain_specialization"])/d;q[i,:,j]+=spec["domain_specialization"]
        elif kind=="convergence":p=(1-r/(w-1))*sep+r/(w-1)*uniform
        elif kind=="divergence":p=r/(w-1)*sep+(1-r/(w-1))*uniform
        elif kind=="history_different_current_similar":
            p=sep if task<spec["tasks"]-1 else uniform;phase="separated" if task<spec["tasks"]-1 else "similar"
        elif kind=="history_similar_current_different":
            p=uniform if task<spec["tasks"]-1 else sep;phase="similar" if task<spec["tasks"]-1 else "separated"
        elif kind=="alpha":p=alpha
        else:raise ValueError("unknown named setting "+kind)
        x=p[:,:,None]*q
        transition=bool(r and np.max(np.abs(x-result[-1]))>1e-12)
        result.append(x);schedule.append({"window":r,"regime":phase,"groups":g,"transition":transition})
    return np.asarray(result),schedule

def target_profiles(spec,task,c,rng):
    if spec["mode"]=="named":return named_profiles(spec,task,c,rng)
    if spec["mode"]=="split_dynamic":
        targets,schedule=target_profiles({**spec,"mode":"balanced_dynamic","clients":5},task,c,rng)
        return np.repeat(targets,2,axis=1),[{**v,"groups":[g for g in v["groups"] for _ in range(2)]} for v in schedule]
    n,w,d=spec["clients"],spec["windows"],spec["domain_bins"]
    if spec["mode"]=="task_only":
        targets=np.full((w,n,c,1),1/c)
        schedule=[{"window":r,"regime":"task_only","groups":[0]*n,"transition":False} for r in range(w)]
        return targets,schedule
    uniform=np.full((n,c),1/c)
    result=[];schedule=[];previous=None
    if spec["mode"]=="balanced_dynamic" and c%n:raise ValueError("classes must divide into five groups")
    for window in range(w):
        regime=spec["regimes"][(window//2+task)%5] if spec["mode"]=="balanced_dynamic" else spec["mode"]
        groups=list(range(n))
        p=uniform.copy();q=np.full((n,c,d),1/d)
        if regime=="dirichlet":
            alpha=spec.get("alpha_schedule",[spec["alpha"]]*w)
            fresh=rng.dirichlet(np.full(c,alpha[(task*w+window)%len(alpha)]),n)
            rho=spec["temporal_persistence"]
            p=fresh if previous is None else rho*previous+(1-rho)*fresh
            previous=p.copy()
        elif regime in ("clustered","reassigned","separated"):
            groups=[0,0,0,1,1] if regime!="separated" else list(range(n))
            if regime=="reassigned" and window%2:
                groups[0],groups[3]=groups[3],groups[0]
            start=0
            for g in sorted(set(groups)):
                members=[i for i in range(n) if groups[i]==g]
                size=len(members)*c//n
                for i in members:
                    p[i]=(1-spec["label_specialization"])/c
                    p[i,start:start+size]+=spec["label_specialization"]/size
                start+=size
        elif regime=="conditional":
            for i in range(n):
                q[i]=(1-spec["domain_specialization"])/d
                q[i,:,i]+=spec["domain_specialization"]
        if regime=="custom":
            target=np.asarray(spec["target_joint"],dtype=float)[task,window]
            if target.shape!=(n,c,d) or not np.isfinite(target).all() or np.any(target<0) or not np.allclose(target.sum((1,2)),1):raise ValueError("invalid custom joint profiles")
            result.append(target)
        else:result.append(p[:,:,None]*q)
        schedule.append({"window":window,"regime":regime,"groups":groups,
                         "transition":window%2==1 and regime=="reassigned"})
    return np.asarray(result),schedule

def allocate_joint(rows,cols,target,allocate):
    """Exact integer allocation with primary label and secondary domain margins.

    Conserve the same joint inventory but first minimize label-profile error.
    Then independently realize the domain profile conditional on each exact
    allocated class count. This prevents the joint L1 objective sacrificing
    class balance to improve individual domain bins.
    """
    target=np.asarray(target,float);n,c,d=target.shape
    cols=np.asarray(cols,dtype=int).reshape(c,d)
    label_target=target.sum(-1)
    label_counts=allocate(rows,cols.sum(-1),label_target,0)
    counts=np.empty((n,c,d),dtype=int)
    for j in range(c):
        mass=label_target[:,j,None]
        conditional=np.divide(target[:,j,:],mass,out=np.full((n,d),1/d),where=mass>0)
        counts[:,j,:]=allocate(label_counts[:,j],cols[j],conditional,0)
    if not np.array_equal(counts.sum(-1),label_counts) or not np.array_equal(counts.sum(0),cols):raise ValueError("joint margins")
    return counts

def joint_allocate(spec,task,train_ids,raw_data,rng,allocate,client_rows,read_pixels,target_rng=None,partition_seed=None):
    n,w,d=spec["clients"],spec["windows"],spec["domain_bins"]
    c=len(train_ids)
    task_only=spec["mode"]=="task_only"
    sources=([[ids] for ids in train_ids] if task_only else
             [domain_ids(ids,read_pixels(raw_data,ids),d,spec["domain"]) for ids in train_ids])
    cols=np.asarray([len(ids) for group in sources for ids in group])
    rows=window_workloads(spec,int(cols.sum()))
    targets,schedule=target_profiles(spec,task,c,rng if target_rng is None else target_rng)
    if task_only and "private_dirichlet" in spec:
        from dirichlet_partition import window_counts
        if partition_seed is None:
            raise ValueError("Dirichlet allocation requires a seed")
        counts=window_counts(cols,n,w,partition_seed,task,spec["private_dirichlet"]).transpose(1,0,2)[...,None]
        targets=counts / counts.sum(axis=(2,3),keepdims=True)
    elif task_only:
        if len(set(cols))!=1 or cols[0]<=0 or cols[0]%(w*n):
            raise ValueError("task-only streams need equal class inventories divisible by client-window count")
        counts=np.full((w,n,c,1),cols[0]//(w*n),dtype=int)
    elif spec["mode"]=="split_dynamic":
        # Identical parent-cell allocation and permutation order to S14, then
        # split each parent cell into two disjoint integer-balanced children.
        parent=allocate_joint(rows.reshape(-1,2).sum(1),cols,targets[:,::2].reshape(w*5,c,d),allocate).reshape(w,5,c,d)
        counts=np.zeros((w,n,c,d),dtype=int)
        for a in range(w):
            for i in range(5):
                cells=parent[a,i];class_totals=cells.sum(1)
                target_class=class_totals//2
                odd_classes=np.flatnonzero(class_totals%2)
                odd_classes=np.roll(odd_classes,(a+i)%max(1,len(odd_classes)))
                target_class[odd_classes[:(int(cells.sum())+1)//2-int(target_class.sum())]]+=1
                first=cells//2
                for j in range(c):
                    odd=np.flatnonzero(cells[j]%2)
                    odd=np.roll(odd,(a+i+j)%max(1,len(odd)))
                    first[j,odd[:int(target_class[j]-first[j].sum())]]+=1
                counts[a,2*i]=first;counts[a,2*i+1]=cells-first
        if not np.array_equal(counts.sum((2,3)).ravel(),rows):raise ValueError("paired scale workload")
    else:counts=allocate_joint(rows,cols,targets.reshape(w*n,c,d),allocate).reshape(w,n,c,d)
    assigned=[[] for _ in range(n)];windows=[[] for _ in range(n)]
    for j,group in enumerate(sources):
        for k,ids in enumerate(group):
            if task_only and "private_dirichlet" in spec:
                class_rng=np.random.default_rng(np.random.SeedSequence([partition_seed,task,task*c+j,4]))
                slots=((a,i) for i in range(n) for a in range(w))
            else:
                class_rng=rng
                slots=((a,i) for a in range(w) for i in range(n))
            ids=class_rng.permutation(ids);offset=0
            for a,i in slots:
                m=int(counts[a,i,j,k])
                assigned[i].extend(ids[offset:offset+m].tolist())
                windows[i].extend([a]*m);offset+=m
            if offset!=len(ids):raise AssertionError("joint inventory")
    return assigned,windows,counts,targets,schedule
