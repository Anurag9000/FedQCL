"""Comparator axis: names and declared representations, no ML dependencies."""
PROBABILITY=("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi")
CDF=("ks","cvm","anderson_darling")
TRANSPORT=("w1","w2","sliced_wasserstein","gaussian_ot","sinkhorn")
KERNEL=("multiscale_mmd","conditional_mmd","energy")
VECTOR=("mahalanobis","angular","canberra","bray_curtis")
MATRIX=("bures","log_euclidean","affine_invariant","logdet")
SUBSPACE=("principal_angles","chordal","projection")
BINARY=("hamming","jaccard","dice")
SUPPORT=("nearest_coverage","chamfer","hausdorff")
TIME=("functional","dtw","frechet")
OPERATORS=PROBABILITY+CDF+TRANSPORT+KERNEL+VECTOR+MATRIX+SUBSPACE+BINARY+SUPPORT+TIME
DIRECT=("angular","canberra","bray_curtis")
ASYMMETRIC=("kl","reverse_kl")
# Explicit signal-specific native views. Do not infer semantics from vector size.
PROB_IDS=(2,6,21,50,74,79)
COV_IDS=(1,5,10,12,16,35,67,81)
HIST_IDS=(26,42,43)
SUBSPACE_IDS=(19,)
BINARY_IDS=(63,)
def native_operators(i):
    out=set(DIRECT)
    if i in PROB_IDS:out.update(PROBABILITY)
    if i in COV_IDS:out.update(MATRIX+("gaussian_ot","mahalanobis"))
    if i in HIST_IDS:out.update(PROBABILITY+CDF+TRANSPORT+KERNEL+SUPPORT)
    if i in SUBSPACE_IDS:out.update(SUBSPACE)
    if i in BINARY_IDS:out.update(BINARY)
    return tuple(x for x in OPERATORS if x in out)
def comparison_entries(rows,include_native=True):
    for row in rows:
        i=int(row["id"].split("-")[0][1:])
        for view,ops in (("history",OPERATORS),("native",native_operators(i) if include_native else ())):
            for op in ops:
                yield {**row,"id":row["id"]+"~"+view+"~"+op,"comparison":op,"comparison_view":view,
                       "flags":[*row["flags"],"--sync-comparison",op,"--sync-comparison-view",view]}
