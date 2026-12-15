"""Deterministic training-window interventions; labels and source IDs unchanged.

Only revealed training samples are transformed. Source shards, validation,
test and public probes remain clean. The oracle records the actual realized
pixel digest separately from the original allocation distribution.
"""
import hashlib
from itertools import product
import numpy as np

KINDS=("clean","blur","noise","rotation","occlusion","frequency","contrast","color","covariance","parity")
DEPENDENCE=("covariance","parity")

def validate(spec,windows):
    if set(spec)!={"kind","onset","scope","schema"} or spec["schema"]!=1 or spec["kind"] not in KINDS or spec["scope"]!="all_clients" or type(spec["onset"]) is not int or not 1<=spec["onset"]<windows:
        raise ValueError("invalid training-window intervention")

def seed_for(*parts):
    return int.from_bytes(hashlib.sha256(repr(parts).encode()).digest()[:8],"little")

def pixels(x,normalization):
    mu=np.asarray(normalization["mean"],np.float32)[None,:,None,None]
    sd=np.asarray(normalization["std"],np.float32)[None,:,None,None]
    return np.rint((np.asarray(x,np.float32)*sd+mu)*255).clip(0,255).astype(np.uint8)

def normalized(x,normalization):
    mu=np.asarray(normalization["mean"],np.float32)[None,:,None,None]
    sd=np.asarray(normalization["std"],np.float32)[None,:,None,None]
    return (x.astype(np.float32)/np.float32(255)-mu)/sd

def codes(ids,y,kind,active,seed,task,client,window):
    """Balanced three-bit patches within complete class-specific blocks.

    Reference uses all eight tuples. Covariance alternative has B=A and
    independent C; parity alternative C=A xor B. Every coordinate is fair
    in both phases, and all pairwise laws are equal in the parity case.
    Incomplete blocks are assigned the same neutral value in both regimes.
    Guarantees apply ONLY to these injected patch coordinates, not the
    natural-image features or the full joint pixel distribution.
    """
    base=np.asarray(list(product((0,1),repeat=3)),np.uint8)
    alt=base.copy()
    if active:
        if kind=="covariance":alt[:,1]=alt[:,0]
        elif kind=="parity":alt[:,2]=alt[:,0]^alt[:,1]
    out=np.full((len(ids),3),128,np.uint8);assigned=0
    for k in np.unique(y):
        ix=np.flatnonzero(y==k);ix=ix[np.argsort(ids[ix],kind="stable")]
        rng=np.random.default_rng(seed_for(seed,task,client,window,int(k),"patch-order"))
        ix=rng.permutation(ix)
        m=len(ix)//8*8
        if m:
            out[ix[:m]]=np.tile(32+alt*192,(m//8,1))
            assigned+=m
    return out,assigned

def boxblur(x):
    v=np.pad(x.astype(np.int32),((0,0),(0,0),(1,1),(1,1)),mode="reflect")
    h,w=x.shape[-2:]
    return (sum(v[:,:,i:i+h,j:j+w] for i in range(3) for j in range(3))+4)//9

def apply(x,y,ids,normalization,spec,seed,task,client,window):
    """Return transformed normalized data and JSON-compatible audit record."""
    validate(spec,10)
    x=np.asarray(x);ids=np.asarray(ids);y=np.asarray(y)
    if x.ndim!=4 or x.shape[1:]!=(3,32,32) or len(x)!=len(ids) or len(y)!=len(ids) or len(np.unique(ids))!=len(ids):raise ValueError("invalid CIFAR window")
    kind=spec["kind"];active=window>=spec["onset"] and kind!="clean"
    z=pixels(x,normalization);assigned=0;patch_counts=None
    if kind in DEPENDENCE:
        v,assigned=codes(ids,y,kind,active,seed,task,client,window)
        for j,(a,b) in enumerate(((2,2),(2,26),(26,2))):
            z[:,:,a:a+4,b:b+4]=v[:,j,None,None,None]
        patch_counts={str(tuple(int(q) for q in code)):int(n) for code,n in zip(*np.unique(v,axis=0,return_counts=True))}
    elif active:
        if kind=="blur":z=boxblur(z).astype(np.uint8)
        elif kind=="noise":
            out=[]
            for row,i in zip(z,ids):
                rng=np.random.default_rng(seed_for(seed,task,client,window,int(i),"uniform-noise"))
                out.append(np.clip(row.astype(np.int16)+rng.integers(-32,33,size=row.shape,dtype=np.int16),0,255).astype(np.uint8))
            z=np.stack(out) if out else z
        elif kind=="rotation":z=np.rot90(z,k=1,axes=(-2,-1)).copy()
        elif kind=="occlusion":z[:,:,10:22,10:22]=128
        elif kind=="frequency":
            # Unsharp high-frequency enhancement rather than another blur.
            v=z.astype(np.int32);z=(2*v-boxblur(z)).clip(0,255).astype(np.uint8)
        elif kind=="contrast":z=(128+(z.astype(np.int32)-128)//2).clip(0,255).astype(np.uint8)
        elif kind=="color":
            v=z.astype(np.int32);v[:,0]=(5*v[:,0]+2)//4;v[:,2]=(3*v[:,2]+2)//4;z=v.clip(0,255).astype(np.uint8)
        else:raise ValueError(kind)
    order=np.argsort(ids,kind="stable")
    digest=hashlib.sha256()
    digest.update(ids[order].astype("<i8").tobytes());digest.update(y[order].astype("<i8").tobytes());digest.update(z[order].tobytes())
    receipt={"kind":kind,"active":bool(active),"task":int(task),"client":int(client),"window":int(window),"samples":len(ids),
             "pixel_sha256":digest.hexdigest(),"balanced_patch_samples":assigned,"patch_counts":patch_counts}
    return normalized(z,normalization),receipt

def patch_margins(counts):
    """Diagnostic on complete injected binary rows only."""
    import ast
    v=np.zeros((2,2,2),dtype=np.int64)
    for code,n in counts.items():
        q=ast.literal_eval(code)
        if q==(128,128,128):continue
        if any(x not in (32,224) for x in q):raise ValueError("invalid patch code")
        v[tuple(int(x==224) for x in q)]+=n
    return [v.sum(tuple(j for j in range(3) if j!=i)).tolist() for i in range(3)], [v.sum(i).tolist() for i in range(3)]
