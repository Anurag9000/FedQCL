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
ASYMMETRIC=("kl","reverse_kl","renyi")
# Typed native views. Fixed histogram bins approximate actual observed distributions.
PROB_IDS=(2,6,18,21,50,74,79)
COV_IDS=(1,10,11,12,16,35,81)
PSD_IDS=(15,28,32,52,67,87)
HIST_IDS=(1,14,22,26,29,34,36,39,40,42,43,45,47,51,57,58,59,60,69,77,82,95)
SUBSPACE_IDS=(19,)
BINARY_IDS=(63,)
TIME_IDS=(33,93,94)
HIST_OPS=PROBABILITY+CDF+tuple(x for x in TRANSPORT if x!="sliced_wasserstein")+KERNEL+SUPPORT+("mahalanobis",)
RFF_IDS=(13,61)
QUANTILE_IDS=(17,)
QUANTILE_OPS=("sliced_wasserstein",)
def native_operators(i):
    out=set(DIRECT)
    if i in PROB_IDS:out.update(PROBABILITY)
    if i in COV_IDS:out.update(MATRIX+("gaussian_ot","mahalanobis"))
    if i in PSD_IDS:out.update(MATRIX)
    if i in HIST_IDS:out.update(HIST_OPS)
    if i in QUANTILE_IDS:out.update(QUANTILE_OPS)
    if i in SUBSPACE_IDS:out.update(SUBSPACE)
    if i in BINARY_IDS:out.update(BINARY)
    if i in TIME_IDS:out.update(TIME)
    if i in RFF_IDS:out.update(("multiscale_mmd","conditional_mmd"))
    return tuple(x for x in OPERATORS if x in out)
def comparison_entries(rows):
    for row in rows:
        i=int(row["id"].split("-")[0][1:])
        for op in native_operators(i):
            yield {**row,"id":row["id"]+"~"+op,"comparison":op,"comparison_view":"native",
                   "flags":[*row["flags"],"--sync-comparison",op,"--sync-comparison-view","native"]}
