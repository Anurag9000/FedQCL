"""Pure NumPy randomized bounded-per-level compactor."""
import numpy as np

def compact_numpy(v,resolution,capacity,seed_value):
    """Bounded-per-level randomized compactor; KLL-style, not a theorem-backed
    KLL parameterization. Weight conservation is exact; rank error is empirical.
    """
    a=np.asarray(v).ravel();rng=np.random.default_rng(seed_value)
    if not len(a) or not np.isfinite(a).all() or capacity<2 or resolution<2:raise ValueError('invalid compactor input')
    if len(a)<=capacity:return np.quantile(a,np.linspace(0,1,resolution)),len(a)
    levels=[[]]
    def push(value,level):
        while len(levels)<=level:levels.append([])
        levels[level].append(value)
        if len(levels[level])<=capacity:return
        x=np.sort(levels[level]);levels[level]=[]
        if len(x)%2:
            if rng.integers(2):levels[level]=[x[-1]];x=x[:-1]
            else:levels[level]=[x[0]];x=x[1:]
        parity=int(rng.integers(2))
        for value in x[parity::2]:push(value,level+1)
    for x in a:push(x,0)
    values=np.array([v for level in levels for v in level]);weights=np.array([2**j for j,level in enumerate(levels) for v in level],dtype=np.int64)
    if weights.sum()!=len(a):raise ArithmeticError("compactor mass mismatch")
    ix=np.argsort(values,kind="stable");values=values[ix];cs=np.cumsum(weights[ix])
    ranks=np.linspace(0,len(a)-1,resolution);lo=np.floor(ranks).astype(int);hi=np.ceil(ranks).astype(int)
    z=values[np.searchsorted(cs,lo,side="right")]*(hi-ranks)+values[np.searchsorted(cs,hi,side="right")]*(ranks-lo)
    same=lo==hi;z[same]=values[np.searchsorted(cs,lo[same],side="right")]
    return z,len(values)
