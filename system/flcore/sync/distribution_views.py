"""Common fixed-grid, support-aware descriptive native distributions."""
import torch
from .comparators import histogram_rows

QUANTILES=("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile")

def put_distribution(put,key,group,values,op,args,pit=False,cost=None):
    v=values.flatten() if values is not None else None
    n=len(v) if v is not None else 0
    if op in QUANTILES:
        width=getattr(args,"sync_research_quantiles",21)
        mode=getattr(args,"sync_research_quantile_estimator","exact")
        if n and mode!="exact":
            from .research_monitoring import compact_quantiles
            from .signals import seed
            capacity=int(mode.removeprefix("compact"))
            q,retained=compact_quantiles(v,width,capacity,seed(args.seed,key,"quantile_compactor"))
            if cost is not None:cost.setdefault("quantile_compactor",{})[key]={"input":n,"retained":retained,"capacity_per_level":capacity}
        else:q=torch.quantile(v,torch.linspace(0,1,width,device=v.device,dtype=v.dtype)) if n else None
        metric="comparison_quantile_grid"
    elif pit:
        width=10;metric="tv"
        q=torch.bincount((10*v).long().clamp(0,9),minlength=10).float()/n if n else None
    else:
        width=8;metric="comparison_hist"
        q=histogram_rows(v[:,None]) if n else None
    put(key,group,width,metric,q,n)
