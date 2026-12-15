"""Bounded joint-window probes. Actual diagrams and sample graphs stay local.

M1/M2/M3 compare local reference-discrepancy descriptors; M2 does not average
raw diagrams or construct a pooled sample graph. Matched point counts and
randomized row order independent of domain label control sampling/ties.
"""
import torch
import numpy as np
from .extra_signals import features
from .research_functional import public
from .research_advanced import rips_bars
from .graph_statistics import diagram_distance,pairwise,mst_edges,knn_edges,mixing,minimum_matching_edges,generalized_edge_count
from .signals import seed

NAMES=["reference_persistence_bottleneck","reference_persistence_w1","reference_persistence_w2","reference_mst_crossmatch","reference_knn_crossmatch"]

@torch.no_grad()
def extract(name,ex,c,m,groups,t,r,cost,put,d):
    i=NAMES.index(name);ref=ex.anchor if getattr(ex,"tier_a_anchor_ready",False) else None
    op=getattr(ex.args,"sync_comparison","default")
    for k in range(t+1):
        pair=groups.get(k);anchor=public(ex,c,k) if ref is not None else None
        group="current" if k==t else "past";q=None;n=0
        if pair is not None and anchor is not None:
            x,y=pair;rx,ry=anchor
            n=min(16 if i<3 else 32,len(x),len(rx))
            if n>=8:
                rng=torch.Generator().manual_seed(seed(ex.args.seed,c.id,k,r,"joint_windows"))
                a=torch.randperm(len(x),generator=rng)[:n].to(x.device)
                b=torch.randperm(len(rx),generator=rng)[:n].to(rx.device)
                h=features(ref,x[a],c.batch_size).double()
                rh=features(ref,rx[b],c.batch_size).double()
                cost["forward_examples"]+=2*n
                # Same reference RMS normalization for both clouds.
                scale=(rh-rh.mean(0)).square().sum(1).mean().sqrt()
                if scale>1e-12:
                    h=h/scale;rh=rh/scale
                    if i<3:
                        mode=("bottleneck","w1","w2")[i]
                        a=pairwise(h.cpu().numpy());b=pairwise(rh.cpu().numpy())
                        xbars,ybars=rips_bars(a),rips_bars(b)
                        q=[diagram_distance(xbars[j],ybars[j],mode) for j in (0,1)]
                    else:
                        z=torch.cat((h,rh));labels=np.r_[np.ones(n,bool),np.zeros(n,bool)]
                        ix=torch.randperm(2*n,generator=rng).numpy()
                        distance=pairwise(z.cpu().numpy()[ix]);labels=labels[ix]
                        if distance.max()>1e-12:
                            edges=minimum_matching_edges(distance) if op=="exact_crossmatch" else mst_edges(distance) if i==3 else knn_edges(distance)
                            q=generalized_edge_count(edges,labels) if op=="generalized_graph_edge_count" else mixing(edges,labels)
        put(f"task_{k}:joint_window",group,3 if op=="generalized_graph_edge_count" else 2,"relative",q,n if q is not None else 0)
