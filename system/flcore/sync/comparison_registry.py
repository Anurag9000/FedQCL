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
# Keep mathematical primitives available for historical analysis, but not as
# runnable selector variants. Support-only histogram distances discard mass;
# projection duplicates chordal; Hamming duplicates A63's default.
RETIRED_OPERATORS=frozenset((*SUPPORT,"projection","hamming"))
COMPOSITION=("aitchison",)
RESEARCH_COMPARATORS=("quantile_w1","quantile_w2","rank_spearman","standardized_max","standardized_rms","shrinkage_bures","shrinkage_mahalanobis")
STANDARDIZED_IDS=(1,10,11,12,16,35,81)
FULL_COV_IDS=(10,12,16,35,81)
SHIFT_COMPARATORS=("upper_tail_quantile","lower_tail_quantile","max_sliced_wasserstein","kuiper","density_power","pearson_chi2","derivative_functional")
SHIFT_PAIRS={14:("upper_tail_quantile",),17:("max_sliced_wasserstein",),33:("derivative_functional",),93:("derivative_functional",),103:("lower_tail_quantile",),173:("density_power",),174:("density_power",),175:("kuiper",),181:("pearson_chi2",)}
FOLLOWUP_OPERATORS=("directed_logdet","von_neumann","neyman_chi2","circular_w1","characteristic_l2","itakura_saito","persistence_landscape","betti_curve","graph_diffusion","graph_heat_trace")
FOLLOWUP_PAIRS={10:("directed_logdet","von_neumann",),12:("directed_logdet","von_neumann",),16:("directed_logdet","von_neumann",),35:("directed_logdet","von_neumann",),81:("directed_logdet","von_neumann",),92:("graph_diffusion","graph_heat_trace",),136:("persistence_landscape","betti_curve",),137:("graph_heat_trace",),173:("kl","reverse_kl","jeffreys","js","hellinger","triangular","renyi","neyman_chi2",),174:("kl","reverse_kl","jeffreys","js","hellinger","triangular","renyi","neyman_chi2",),175:("kl","reverse_kl","jeffreys","js","hellinger","triangular","renyi","circular_w1",),181:("kl","reverse_kl","jeffreys","js","hellinger","triangular","renyi","ks","cvm","anderson_darling","neyman_chi2",),199:("characteristic_l2",),201:("itakura_saito",)}
FOLLOWUP_OPERATORS+=("copula_mmd","copula_w1")
FOLLOWUP_PAIRS.update({74:("js","hellinger","copula_mmd","copula_w1",),84:("ks","cvm","anderson_darling","w1","w2",),85:("ks","cvm","anderson_darling","w1","w2","energy","quantile_w1","quantile_w2",),86:("bures","log_euclidean","affine_invariant","logdet",),87:("bures","log_euclidean","affine_invariant","logdet",)})
FINAL_PAIRS={33:["sobolev_path"],58:["conditional_energy"],93:["sobolev_path"],102:["hellinger_kantorovich","unbalanced_w1"],136:["persistence_silhouette"],142:["orthogonal_procrustes"],224:["resistance_matrix"]}
FINAL_OPERATORS=["sobolev_path","conditional_energy","hellinger_kantorovich","unbalanced_w1","persistence_silhouette","orthogonal_procrustes","resistance_matrix"]
FINAL_PAIRS[235]=["uncertainty_lcb"]
FINAL_OPERATORS.append("uncertainty_lcb")
FOLLOWUP_OPERATORS+=tuple(FINAL_OPERATORS)
for _i,_ops in FINAL_PAIRS.items():FOLLOWUP_PAIRS[_i]=(*FOLLOWUP_PAIRS.get(_i,()),*_ops)
# Audited expansion: typed, finite-summary views only.
AUDIT_PAIRS={15:("directed_logdet","von_neumann",),22:("sinkhorn",),26:("sinkhorn",),28:("directed_logdet","von_neumann",),29:("sinkhorn",),32:("directed_logdet","von_neumann",),34:("sinkhorn",),36:("sinkhorn",),39:("sinkhorn",),40:("sinkhorn",),42:("sinkhorn",),45:("sinkhorn",),47:("sinkhorn",),51:("sinkhorn",),52:("directed_logdet","von_neumann",),57:("sinkhorn",),58:("sinkhorn",),59:("sinkhorn",),60:("sinkhorn",),67:("directed_logdet","von_neumann",),69:("sinkhorn",),74:("kl","reverse_kl","jeffreys","renyi","triangular",),77:("sinkhorn",),84:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","energy",),85:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi",),86:("directed_logdet","von_neumann",),87:("directed_logdet","von_neumann",),95:("sinkhorn",),96:("sinkhorn",),97:("sinkhorn",),98:("sinkhorn",),100:("sinkhorn",),103:("sinkhorn",),107:("sinkhorn",),108:("sinkhorn",),109:("sinkhorn",),115:("sinkhorn",),116:("sinkhorn",),117:("sinkhorn",),134:("sinkhorn",),159:("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",),173:("pearson_chi2",),174:("pearson_chi2",),175:("pearson_chi2","neyman_chi2","density_power",),181:("w1","w2","energy",),200:("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",),251:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi",)}
for _i,_ops in AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
INFORMATION_OPERATORS=("chernoff","jensen_renyi","bhattacharyya",)
GAUSSIAN_DIVERGENCES=("gaussian_kl","gaussian_jeffreys",)
EXTRA_AUDIT_PAIRS={1:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),2:("chernoff","jensen_renyi","bhattacharyya",),6:("chernoff","jensen_renyi","bhattacharyya",),10:("gaussian_kl","gaussian_jeffreys",),11:("gaussian_kl","gaussian_jeffreys",),12:("gaussian_kl","gaussian_jeffreys",),14:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),16:("gaussian_kl","gaussian_jeffreys",),18:("chernoff","jensen_renyi","bhattacharyya",),21:("chernoff","jensen_renyi","bhattacharyya",),22:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),26:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),29:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),34:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),35:("gaussian_kl","gaussian_jeffreys",),36:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),39:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),40:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),42:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),45:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),47:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),50:("chernoff","jensen_renyi","bhattacharyya",),51:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),57:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),58:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),59:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),60:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),69:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),74:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),77:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),79:("chernoff","jensen_renyi","bhattacharyya",),81:("gaussian_kl","gaussian_jeffreys",),84:("chernoff","jensen_renyi","bhattacharyya","ball_divergence","quantile_w1","quantile_w2",),85:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),95:("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence",),96:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),97:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),98:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),100:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),102:("hurdle_quantile_w1","hurdle_quantile_w2",),103:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),107:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),108:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),109:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),115:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),116:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),117:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),134:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),173:("chernoff","jensen_renyi","bhattacharyya",),174:("chernoff","jensen_renyi","bhattacharyya",),175:("chernoff","jensen_renyi","bhattacharyya",),181:("chernoff","jensen_renyi","bhattacharyya","ball_divergence",),199:("characteristic_weighted_l2",),239:("persistence_image_l1","persistence_image_l2",),251:("chernoff","jensen_renyi","bhattacharyya",)}
FOLLOWUP_OPERATORS+=("chernoff","jensen_renyi","bhattacharyya","gaussian_kl","gaussian_jeffreys","ball_divergence","hurdle_quantile_w1","hurdle_quantile_w2","characteristic_weighted_l2","persistence_image_l1","persistence_image_l2",)
for _i,_ops in EXTRA_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Second audit: only common-support distributions, typed moment matrices and quantiles.
CHI_OPERATORS=("pearson_chi2","neyman_chi2","density_power")
SECOND_AUDIT_PAIRS={1:("pearson_chi2","neyman_chi2","density_power","directed_logdet","von_neumann",),2:("pearson_chi2","neyman_chi2","density_power",),6:("pearson_chi2","neyman_chi2","density_power",),11:("directed_logdet","von_neumann",),14:("pearson_chi2","neyman_chi2","density_power",),18:("pearson_chi2","neyman_chi2","density_power",),21:("pearson_chi2","neyman_chi2","density_power",),22:("pearson_chi2","neyman_chi2","density_power",),26:("pearson_chi2","neyman_chi2","density_power",),29:("pearson_chi2","neyman_chi2","density_power",),34:("pearson_chi2","neyman_chi2","density_power",),36:("pearson_chi2","neyman_chi2","density_power",),39:("pearson_chi2","neyman_chi2","density_power",),40:("pearson_chi2","neyman_chi2","density_power",),42:("pearson_chi2","neyman_chi2","density_power",),45:("pearson_chi2","neyman_chi2","density_power",),47:("pearson_chi2","neyman_chi2","density_power",),50:("pearson_chi2","neyman_chi2","density_power",),51:("pearson_chi2","neyman_chi2","density_power",),57:("pearson_chi2","neyman_chi2","density_power",),58:("pearson_chi2","neyman_chi2","density_power",),59:("pearson_chi2","neyman_chi2","density_power",),60:("pearson_chi2","neyman_chi2","density_power",),69:("pearson_chi2","neyman_chi2","density_power",),74:("pearson_chi2","neyman_chi2","density_power",),77:("pearson_chi2","neyman_chi2","density_power",),79:("pearson_chi2","neyman_chi2","density_power",),84:("pearson_chi2","neyman_chi2","density_power","sinkhorn","upper_tail_quantile","lower_tail_quantile",),85:("pearson_chi2","neyman_chi2","density_power","sinkhorn","upper_tail_quantile","lower_tail_quantile",),95:("pearson_chi2","neyman_chi2","density_power",),96:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd",),97:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd","upper_tail_quantile","lower_tail_quantile",),98:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd","upper_tail_quantile","lower_tail_quantile",),100:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd","upper_tail_quantile","lower_tail_quantile",),103:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd","upper_tail_quantile",),107:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd","lower_tail_quantile",),108:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd","upper_tail_quantile",),109:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd",),115:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd","upper_tail_quantile",),116:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd",),117:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd","upper_tail_quantile",),134:("pearson_chi2","neyman_chi2","density_power","multiscale_mmd","upper_tail_quantile",),181:("density_power",),251:("pearson_chi2","neyman_chi2","density_power",)}
for _i,_ops in SECOND_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Geometry-aware ground costs; covariance operators act on actual matrices.
THIRD_AUDIT_OPERATORS=("sliced_wasserstein2","max_sliced_wasserstein2","circular_w2","copula_w2","copula_sinkhorn","glcm_w1","glcm_w2","lbp_hamming_w1",)
THIRD_AUDIT_PAIRS={17:("sliced_wasserstein2","max_sliced_wasserstein2",),74:("copula_w2","copula_sinkhorn",),91:("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",),159:("shrinkage_bures",),173:("lbp_hamming_w1",),174:("glcm_w1","glcm_w2",),175:("circular_w2",),200:("shrinkage_bures",),232:("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",)}
FOLLOWUP_OPERATORS+=THIRD_AUDIT_OPERATORS
for _i,_ops in THIRD_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Local joint-window probe variants retain only typed finite summaries on the wire.
FOURTH_AUDIT_OPERATORS=("lancaster_profile_l2","exact_crossmatch","generalized_graph_edge_count","compensation_profile","cca_profile_l2")
FOURTH_AUDIT_PAIRS={138:("lancaster_profile_l2",),209:("exact_crossmatch","generalized_graph_edge_count"),210:("generalized_graph_edge_count",),218:("compensation_profile",),237:("cca_profile_l2",)}
FOLLOWUP_OPERATORS+=FOURTH_AUDIT_OPERATORS
for _i,_ops in FOURTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Additional kernels and local reference-calibrated sparse/dependence profiles.
FIFTH_AUDIT_OPERATORS=("gaussian_mmd","laplacian_mmd","copula_tail_coexceedance","distance_covariance_profile","conditional_distance_covariance","higher_criticism","berk_jones",)
FIFTH_AUDIT_PAIRS={1:("gaussian_mmd","laplacian_mmd","conditional_energy",),14:("gaussian_mmd","laplacian_mmd","conditional_energy",),22:("gaussian_mmd","laplacian_mmd",),26:("gaussian_mmd","laplacian_mmd",),29:("gaussian_mmd","laplacian_mmd",),34:("gaussian_mmd","laplacian_mmd",),36:("gaussian_mmd","laplacian_mmd",),39:("gaussian_mmd","laplacian_mmd",),40:("gaussian_mmd","laplacian_mmd",),42:("gaussian_mmd","laplacian_mmd","conditional_energy",),45:("gaussian_mmd","laplacian_mmd",),47:("gaussian_mmd","laplacian_mmd",),51:("gaussian_mmd","laplacian_mmd",),57:("gaussian_mmd","laplacian_mmd",),58:("gaussian_mmd","laplacian_mmd",),59:("gaussian_mmd","laplacian_mmd",),60:("gaussian_mmd","laplacian_mmd",),69:("gaussian_mmd","laplacian_mmd",),73:("distance_covariance_profile",),74:("copula_tail_coexceedance",),77:("gaussian_mmd","laplacian_mmd",),84:("gaussian_mmd","laplacian_mmd",),85:("gaussian_mmd","laplacian_mmd",),95:("gaussian_mmd","laplacian_mmd",),96:("gaussian_mmd","laplacian_mmd",),97:("gaussian_mmd","laplacian_mmd",),98:("gaussian_mmd","laplacian_mmd",),100:("gaussian_mmd","laplacian_mmd",),103:("gaussian_mmd","laplacian_mmd",),107:("gaussian_mmd","laplacian_mmd",),108:("gaussian_mmd","laplacian_mmd",),109:("gaussian_mmd","laplacian_mmd",),115:("gaussian_mmd","laplacian_mmd",),116:("gaussian_mmd","laplacian_mmd",),117:("gaussian_mmd","laplacian_mmd",),134:("gaussian_mmd","laplacian_mmd",),177:("higher_criticism","berk_jones",),178:("higher_criticism","berk_jones",),188:("conditional_distance_covariance",)}
FOLLOWUP_OPERATORS+=FIFTH_AUDIT_OPERATORS
for _i,_ops in FIFTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Complete retained moment, composition and quantile-tail views.
SIXTH_AUDIT_PAIRS={1:("standardized_rms","shrinkage_bures","shrinkage_mahalanobis",),6:("aitchison",),11:("standardized_rms","shrinkage_bures","shrinkage_mahalanobis",),14:("lower_tail_quantile",),79:("aitchison",),84:("multiscale_mmd",),85:("multiscale_mmd",),96:("upper_tail_quantile","lower_tail_quantile",),107:("upper_tail_quantile",),108:("lower_tail_quantile",),109:("upper_tail_quantile","lower_tail_quantile",),115:("lower_tail_quantile",),116:("upper_tail_quantile","lower_tail_quantile",),117:("lower_tail_quantile",),134:("lower_tail_quantile",),181:("gaussian_mmd","laplacian_mmd","multiscale_mmd",),251:("aitchison",)}
for _i,_ops in SIXTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Homogeneous ordered profiles, explicit projected gradient moments,
# subspaces, robust location/scale, and separately retained covariance objects.
STRUCTURED_OPERATORS=("profile_l1","profile_slope","frequency_weighted_l1","phase_contrast","robust_standardized_rms","robust_standardized_max",)
STRUCTURED_PAIRS={154:("profile_l1","profile_slope",),169:("angular","standardized_rms","gaussian_ot","bures",),170:("angular","standardized_rms","gaussian_ot","bures",),171:("angular","standardized_rms","gaussian_ot","bures",),172:("angular","standardized_rms","gaussian_ot","bures",),184:("profile_l1","angular",),191:("principal_angles","chordal",),192:("quantile_w1","quantile_w2","gaussian_mmd","laplacian_mmd",),194:("profile_l1","profile_slope",),202:("profile_l1","frequency_weighted_l1",),203:("profile_l1","phase_contrast",),205:("profile_l1","profile_slope",),212:("quantile_w1","quantile_w2",),219:("profile_l1",),220:("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",),230:("robust_standardized_rms","robust_standardized_max",),231:("robust_standardized_rms","robust_standardized_max",),243:("profile_l1","bray_curtis",),246:("profile_l1","profile_slope",),247:("profile_l1",),250:("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",)}
# A144 retains a three-coordinate split-half reliability profile.
FOLLOWUP_PAIRS[144]=("bray_curtis","canberra")
FOLLOWUP_OPERATORS+=STRUCTURED_OPERATORS
for _i,_ops in STRUCTURED_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Additional typed comparisons on the newly retained native objects.
SEVENTH_AUDIT_PAIRS={15:("shrinkage_bures",),28:("shrinkage_bures",),32:("shrinkage_bures",),52:("shrinkage_bures",),67:("shrinkage_bures",),86:("shrinkage_bures",),87:("shrinkage_bures",),91:("shrinkage_bures",),169:("gaussian_kl","gaussian_jeffreys","mahalanobis","standardized_max","shrinkage_mahalanobis","shrinkage_bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",),170:("gaussian_kl","gaussian_jeffreys","mahalanobis","standardized_max","shrinkage_mahalanobis","shrinkage_bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",),171:("gaussian_kl","gaussian_jeffreys","mahalanobis","standardized_max","shrinkage_mahalanobis","shrinkage_bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",),172:("gaussian_kl","gaussian_jeffreys","mahalanobis","standardized_max","shrinkage_mahalanobis","shrinkage_bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann",),181:("sinkhorn",),192:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","ks","cvm","anderson_darling","w1","w2","sinkhorn","multiscale_mmd","energy","upper_tail_quantile","lower_tail_quantile","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ball_divergence",),212:("upper_tail_quantile","lower_tail_quantile",),220:("shrinkage_bures",),250:("shrinkage_bures",)}
for _i,_ops in SEVENTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Typed curves and probability transitions on previously default-only pilots.
EIGHTH_AUDIT_PAIRS={128:("profile_l1","profile_slope",),150:("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),153:("js","tv","hellinger",),155:("profile_l1","profile_slope",),156:("profile_l1","profile_slope",),163:("profile_l1","profile_slope",),193:("js","tv","hellinger",),198:("profile_l1","profile_slope",)}
for _i,_ops in EIGHTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
NINTH_AUDIT_PAIRS={153:("kl","reverse_kl","jeffreys","triangular","renyi","pearson_chi2","neyman_chi2","density_power","chernoff","jensen_renyi","bhattacharyya",),193:("kl","reverse_kl","jeffreys","triangular","renyi","pearson_chi2","neyman_chi2","density_power","chernoff","jensen_renyi","bhattacharyya",),204:("profile_l1",),214:("profile_l1",),228:("profile_l1","profile_slope",),234:("robust_standardized_rms",)}
for _i,_ops in NINTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
TENTH_AUDIT_PAIRS={74:("gaussian_mmd","laplacian_mmd",),164:("profile_l1",),165:("angular","profile_l1",),173:("gaussian_mmd","laplacian_mmd",),174:("gaussian_mmd","laplacian_mmd",),175:("gaussian_mmd","laplacian_mmd",),176:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","pearson_chi2","neyman_chi2","density_power","chernoff","jensen_renyi","bhattacharyya","gaussian_mmd","laplacian_mmd",),195:("quantile_w1","quantile_w2",),217:("profile_l1","profile_slope",),242:("profile_l1",),252:("profile_l1","profile_slope",),253:("profile_l1","profile_slope",)}
for _i,_ops in TENTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
ELEVENTH_AUDIT_PAIRS={164:("robust_standardized_rms",),176:("lbp_hamming_w1",),195:("upper_tail_quantile","lower_tail_quantile",),217:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya",)}
for _i,_ops in ELEVENTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Native distribution, moment and fixed-ground-geometry completion.
TWELFTH_AUDIT_PAIRS={14:("quantile_w1","quantile_w2",),18:("ks","cvm","anderson_darling","w1","w2","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd",),29:("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),49:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),50:("lbp_hamming_w1","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd",),62:("gaussian_kl","gaussian_jeffreys","gaussian_ot","standardized_rms","mahalanobis","standardized_max","shrinkage_mahalanobis","bures","shrinkage_bures","log_euclidean","logdet","directed_logdet","von_neumann",),65:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","profile_l1",),74:("energy","multiscale_mmd",),80:("gaussian_kl","gaussian_jeffreys","gaussian_ot","standardized_rms","kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),140:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile","standardized_rms",),173:("energy","ball_divergence","multiscale_mmd",),174:("energy","ball_divergence","multiscale_mmd",),175:("energy","ball_divergence","multiscale_mmd",),176:("energy","ball_divergence","multiscale_mmd",),217:("ks","cvm","anderson_darling","w1","w2",),226:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",)}
for _i,_ops in TWELFTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
# Reference-conditioned and structured report views.
THIRTEENTH_AUDIT_PAIRS={164:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","standardized_rms",),166:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","sinkhorn","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),167:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","sinkhorn","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),168:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","profile_l1",),179:("profile_l1",),182:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","sinkhorn","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),183:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","sinkhorn","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile","profile_l1","profile_slope",),185:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","sinkhorn","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),186:("profile_l1","profile_slope",),189:("profile_l1",),196:("profile_l1",),215:("profile_l1",),221:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya",),222:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","sinkhorn","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),227:("profile_l1",),240:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","sinkhorn","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",),241:("kl","reverse_kl","jeffreys","js","tv","hellinger","triangular","renyi","density_power","pearson_chi2","neyman_chi2","chernoff","jensen_renyi","bhattacharyya","ks","cvm","anderson_darling","w1","w2","sinkhorn","energy","ball_divergence","multiscale_mmd","gaussian_mmd","laplacian_mmd","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile",)}
for _i,_ops in THIRTEENTH_AUDIT_PAIRS.items():
    FOLLOWUP_PAIRS[_i]=tuple(dict.fromkeys((*FOLLOWUP_PAIRS.get(_i,()),*_ops)))
ALL_OPERATORS=PROBABILITY+CDF+TRANSPORT+KERNEL+VECTOR+MATRIX+SUBSPACE+BINARY+SUPPORT+TIME+COMPOSITION+RESEARCH_COMPARATORS+SHIFT_COMPARATORS+FOLLOWUP_OPERATORS
OPERATORS=tuple(op for op in ALL_OPERATORS if op not in RETIRED_OPERATORS)
DIRECT=("angular","canberra","bray_curtis")
ASYMMETRIC=("kl","reverse_kl","renyi")
# Typed native views. Fixed histogram bins approximate actual observed distributions.
PROB_IDS=(2,6,18,21,50,74,79)
COV_IDS=(1,10,11,12,16,35,81)
PSD_IDS=(15,28,32,52,67,87)
HIST_IDS=(1,14,22,26,29,34,36,39,40,42,43,45,47,51,57,58,59,60,69,77,82,95)
# The campaign audit admits Kuiper on these fixed ordered histogram views.
KUIPER_HIST_IDS=(1,14,22,26,29,34,39,40,42,45,47,51,59,60,69,77,
                 80,82,84,85,100,103,107,108,115,116,117,134,140,150,
                 166,167,182,183,192,195,222,240,241)
# Fixed ordered marginal bins support a diagonal moment model. These are
# separate from adapters that retain sample means or full cross moments.
HIST_MOMENT_EFFECTS=("shrinkage_mahalanobis","standardized_max","standardized_rms")
HIST_MOMENT_GAUSSIANS=(*GAUSSIAN_DIVERGENCES,"gaussian_ot","mahalanobis")
ORDERED_HIST_DISTRIBUTION_OPS=(
    *PROBABILITY,*CDF,"ball_divergence","bhattacharyya","chernoff","density_power","energy",
    "gaussian_mmd","jensen_renyi","laplacian_mmd","multiscale_mmd","neyman_chi2","pearson_chi2","w1","w2",
)
ORDERED_HIST_DISTRIBUTION_IDS=(82,150,195)
LOSS_GRADIENT_HIST_OPS=(*ORDERED_HIST_DISTRIBUTION_OPS,"kuiper","conditional_energy","conditional_mmd")
CONDITIONAL_HIST_IDS=(21,80,164,166,167,185,192)
CONDITIONAL_HIST_OPS=("conditional_energy","conditional_mmd")
PSD_DISTANCE_OPS=(*MATRIX,"directed_logdet","von_neumann","shrinkage_bures")
PSD_DISTANCE_IDS=(19,191)
MOMENT_MATRIX_IDS=(80,140)
CHANNEL_QUANTILE_IDS=(1,18,22,26,34,39,40,42,45,47,51,59,60,62,69,77,82)
CHANNEL_QUANTILE_OPS=("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile")
CHANNEL_QUANTILE_WIDTH=21
ORDERED_MASS_METRICS={18:"comparison_probability_rows",181:"tv",185:"tv"}
HIST_MOMENT_PAIRS={
    **dict.fromkeys((14,22,26,29,34,39,40,42,45,47,51,59,60,69,77),HIST_MOMENT_EFFECTS),
    **dict.fromkeys((84,85,100,103,107,108,115,116,117,134),(*HIST_MOMENT_EFFECTS,*HIST_MOMENT_GAUSSIANS)),
    80:("mahalanobis","shrinkage_mahalanobis","standardized_max"),
    140:("shrinkage_mahalanobis","standardized_max",*HIST_MOMENT_GAUSSIANS),
    **dict.fromkeys((18,82,150,166,167,181,182,183,185,192,195,222,240,241),
                    (*HIST_MOMENT_EFFECTS,*HIST_MOMENT_GAUSSIANS)),
}
# Only aligned response views and gradient means enter these vector distances.
# The gradient view retains its mean coordinates without covariance entries.
ALIGNED_VECTOR_METRICS={
    **dict.fromkeys((128,165,184,186,189,194,196,198,214,215,219,228,242,246,247,252,253),
                    {"canberra":"comparison_profile","bray_curtis":"comparison_profile"}),
    164:{"canberra":"comparison_profile","robust_standardized_max":"comparison_location_scale","aitchison":"tv"},
    243:{"canberra":"comparison_profile"},
    **dict.fromkeys((169,170,171,172),{"canberra":"relative","bray_curtis":"relative"}),
    **dict.fromkeys((71,75,76,78,92,126,146,147,148,149,151,157,158,160,162,177,178,180,
                     216,223,235),{"canberra":"relative","bray_curtis":"relative"}),
    163:{"canberra":"comparison_profile","bray_curtis":"comparison_profile"},
    **dict.fromkeys((168,217),{"canberra":"tv"}),
    **dict.fromkeys((183,222),{"canberra":"comparison_hist","bray_curtis":"comparison_hist"}),
    **dict.fromkeys((230,231),{"canberra":"comparison_location_scale","bray_curtis":"comparison_location_scale"}),
    234:{"canberra":"comparison_location_scale","bray_curtis":"comparison_location_scale",
         "robust_standardized_max":"comparison_location_scale"},
    218:{"canberra":"relative","bray_curtis":"relative","profile_l1":"relative"},
    237:{"canberra":"relative","bray_curtis":"relative","profile_l1":"comparison_profile"},
    **dict.fromkeys((99,101,119),{"angular":"relative"}),
    125:{"angular":"comparison_profile","rank_spearman":"comparison_profile"},
    118:{"profile_l1":"relative","profile_slope":"relative"},
    143:{"profile_l1":"relative"},
    179:{"rank_spearman":"comparison_profile","canberra":"comparison_profile","bray_curtis":"comparison_profile"},
}
SUBSPACE_IDS=(19,)
BINARY_IDS=(63,)
TIME_IDS=(33,93,94)
HIST_OPS=("gaussian_mmd","laplacian_mmd")+PROBABILITY+CHI_OPERATORS+INFORMATION_OPERATORS+GAUSSIAN_DIVERGENCES+("ball_divergence",)+CDF+tuple(x for x in TRANSPORT if x!="sliced_wasserstein")+KERNEL+SUPPORT+("mahalanobis",)
RFF_IDS=(13,61)
RFF_MMD_OPS=("multiscale_mmd","conditional_mmd","gaussian_mmd","laplacian_mmd")
TYPED_SINKHORN_IDS=(50,74,176)
PERSISTENCE_IMAGE_OPS=("persistence_image_l1","persistence_image_l2")
PERSISTENCE_CURVE_METRICS={"betti_curve":"comparison_betti","persistence_landscape":"comparison_persistence_landscape",
                           "persistence_silhouette":"comparison_silhouette"}
QUANTILE_IDS=(17,)
QUANTILE_OPS=("sliced_wasserstein",)
# Audit pruning: preserve the distinct default of every A-series family.
# No alternatives for low-support/noisy estimators until reliability is established.
DEFAULT_ONLY=frozenset((71,74,75,76,78,82,84,85,86,87,91,92))
SINKHORN_PILOTS=frozenset((84,85,1,14,22,26,29,34,36,39,40,42,45,47,51,57,58,59,60,69,77,95,96,97,98,100,103,107,108,109,115,116,117,134,))
def exclusion_reason(i,op):
    if op in RETIRED_OPERATORS:
        return "support-only histogram distance" if op in SUPPORT else "equivalent to retained distance"
    if (i==43 and op in HIST_OPS) or (i==94 and op in TIME):
        return "identical representation and comparator in A26 or A93"
    if (i in (2,6,21) and op=="js") or (i in (18,50,74,79) and op=="tv"):
        return "equivalent to default probability distance"
    if i in (2,6,18,21,43,50,74,79) and op=="bray_curtis":
        return "equivalent to total variation on equal-mass probability vectors"
    if i==55 and op in DIRECT:
        return "scalar angular degeneracy or equivalent scalar default distance"
    if i in DEFAULT_ONLY and op!="default" and op not in FOLLOWUP_PAIRS.get(i,()) and not (
        (op=="kuiper" and i in KUIPER_HIST_IDS) or op in HIST_MOMENT_PAIRS.get(i,())
        or (i in CHANNEL_QUANTILE_IDS and op in CHANNEL_QUANTILE_OPS)
        or (i in ORDERED_HIST_DISTRIBUTION_IDS and op in ORDERED_HIST_DISTRIBUTION_OPS)
        or op in ALIGNED_VECTOR_METRICS.get(i,())
        or (op=="sinkhorn" and i in TYPED_SINKHORN_IDS)
        or (i in CONDITIONAL_HIST_IDS and op in CONDITIONAL_HIST_OPS)
    ):
        return "estimator reliability: default-only pilot"
    if op=="sinkhorn" and i not in (*SINKHORN_PILOTS,*TYPED_SINKHORN_IDS):
        return "cost: retained on representative A01 and A14 probes"
    return None

def native_operators(i):
    if i>=96:
        from .research_registry import research_operators
        supported=(*research_operators(i),*SHIFT_PAIRS.get(i,()),*FOLLOWUP_PAIRS.get(i,()),*HIST_MOMENT_PAIRS.get(i,()))
        return tuple(x for x in OPERATORS if x in supported or x in ALIGNED_VECTOR_METRICS.get(i,()) or
                     (x=="sinkhorn" and i in TYPED_SINKHORN_IDS) or
                     (i==136 and x in PERSISTENCE_IMAGE_OPS) or (i==239 and x in PERSISTENCE_CURVE_METRICS) or
                     (i in (*PSD_DISTANCE_IDS,*MOMENT_MATRIX_IDS) and x in PSD_DISTANCE_OPS) or
                     (i==232 and x=="shrinkage_bures") or
                     (i in CONDITIONAL_HIST_IDS and x in CONDITIONAL_HIST_OPS) or
                     (i in ORDERED_HIST_DISTRIBUTION_IDS and x in ORDERED_HIST_DISTRIBUTION_OPS) or
                     (i==181 and x=="tv") or
                     (x=="kuiper" and (i in KUIPER_HIST_IDS or i in ORDERED_MASS_METRICS)))
    out=set(DIRECT)|set(SHIFT_PAIRS.get(i,()))|set(FOLLOWUP_PAIRS.get(i,()))
    if i in TYPED_SINKHORN_IDS:out.add("sinkhorn")
    out.update(ALIGNED_VECTOR_METRICS.get(i,()))
    if i in (*PSD_DISTANCE_IDS,*MOMENT_MATRIX_IDS):out.update(PSD_DISTANCE_OPS)
    if i==67:out.update((*GAUSSIAN_DIVERGENCES,"gaussian_ot"))
    if i==62:out.update((*LOSS_GRADIENT_HIST_OPS,"affine_invariant"))
    if i in CONDITIONAL_HIST_IDS:out.update(CONDITIONAL_HIST_OPS)
    out.update(HIST_MOMENT_PAIRS.get(i,()))
    if i==21:out.update(COMPOSITION)
    if i in STANDARDIZED_IDS:out.add("standardized_max")
    if i in FULL_COV_IDS:out.update(("standardized_rms","shrinkage_bures","shrinkage_mahalanobis"))
    if i in PROB_IDS:out.update(PROBABILITY)
    if i in COV_IDS:out.update(MATRIX+("gaussian_ot","mahalanobis"))
    if i in PSD_IDS:out.update(MATRIX)
    if i in HIST_IDS:out.update(HIST_OPS)
    if i in ORDERED_HIST_DISTRIBUTION_IDS:out.update(ORDERED_HIST_DISTRIBUTION_OPS)
    if i in CHANNEL_QUANTILE_IDS:out.update(CHANNEL_QUANTILE_OPS)
    if i in KUIPER_HIST_IDS or i in ORDERED_MASS_METRICS:out.add("kuiper")
    if i in QUANTILE_IDS:out.update(QUANTILE_OPS)
    if i in SUBSPACE_IDS:out.update(SUBSPACE)
    if i in BINARY_IDS:out.update(BINARY)
    if i in TIME_IDS:out.update(TIME)
    if i in RFF_IDS:out.update(RFF_MMD_OPS)
    return tuple(x for x in OPERATORS if x in out and exclusion_reason(i,x) is None)
def comparison_entries(rows):
    for row in rows:
        i=int(row["id"].split("-")[0][1:])
        for op in native_operators(i):
            yield {**row,"id":row["id"]+"~"+op,"comparison":op,"comparison_view":"native",
                   "flags":[*row["flags"],"--sync-comparison",op,"--sync-comparison-view","native"]}

ORIGINAL_KINDS=("tier_a_features","tier_a_functional","tier_a_replay_loss","tier_a_interference",
                "tier_a_prototypes","tier_a_distributions","tier_a_cached_update","tier_a_gradients")
def signal_index(kind):
    from .expanded_registry import ALL_KINDS
    return ORIGINAL_KINDS.index(kind)+1 if kind in ORIGINAL_KINDS else ALL_KINDS.index(kind)+9

def compatible_block(op,metric,kind):
    try:i=signal_index(kind)
    except ValueError:return False
    if op not in native_operators(i):return False
    if op=="sinkhorn" and i in TYPED_SINKHORN_IDS:return metric=="tv"
    if i==136 and op in PERSISTENCE_IMAGE_OPS:return metric=="comparison_profile"
    if i==239 and op in PERSISTENCE_CURVE_METRICS:return metric==PERSISTENCE_CURVE_METRICS[op]
    if (i in PSD_DISTANCE_IDS and op in PSD_DISTANCE_OPS) or (i==232 and op=="shrinkage_bures"):
        return metric=="comparison_psd"
    if i in MOMENT_MATRIX_IDS and op in PSD_DISTANCE_OPS:return metric=="moments"
    if i==67 and op in (*GAUSSIAN_DIVERGENCES,"gaussian_ot"):return metric=="covmom"
    if (i==62 and op in LOSS_GRADIENT_HIST_OPS) or (i in CONDITIONAL_HIST_IDS and op in CONDITIONAL_HIST_OPS):
        return metric=={21:"js",185:"tv"}.get(i,"comparison_hist")
    if i==62 and op=="affine_invariant":return metric=="covmom"
    if i in ORDERED_HIST_DISTRIBUTION_IDS and op in ORDERED_HIST_DISTRIBUTION_OPS:return metric=="comparison_hist"
    if i==181 and op=="tv":return metric=="tv"
    if i in CHANNEL_QUANTILE_IDS and op in CHANNEL_QUANTILE_OPS:return metric=="comparison_quantile_rows"
    if op in ALIGNED_VECTOR_METRICS.get(i,()):return metric==ALIGNED_VECTOR_METRICS[i][op]
    if op in HIST_MOMENT_PAIRS.get(i,()) or (op=="kuiper" and i in ORDERED_MASS_METRICS):
        return metric==ORDERED_MASS_METRICS.get(i,"comparison_hist")
    if op in THIRTEENTH_AUDIT_PAIRS.get(i,()):
        if i==164:return metric==("comparison_location_scale" if op=="standardized_rms" else "tv")
        if op in ("profile_l1","profile_slope"):return metric=="comparison_profile"
        if i in (168,221):return metric=="tv"
        if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile"):return metric=="comparison_quantile_grid"
        return metric=="tv" if i==185 else metric=="comparison_hist"
    if op in TWELFTH_AUDIT_PAIRS.get(i,()):
        if i in (14,29):return metric=="comparison_quantile_grid"
        if i==18:return metric=="comparison_probability_rows"
        if i in (49,226):return metric==("comparison_quantile_grid" if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile") else "tv")
        if i==62:return metric=="moments"
        if i==65:return metric==("comparison_profile" if op=="profile_l1" else "tv")
        if i in (80,140):
            if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile"):return metric=="comparison_quantile_grid"
            if op in ("gaussian_kl","gaussian_jeffreys","gaussian_ot","standardized_rms"):return metric=="moments"
            return metric=="comparison_hist"
        return metric=="tv"
    if op in ELEVENTH_AUDIT_PAIRS.get(i,()):
        return metric==("comparison_location_scale" if i==164 else "comparison_quantile_grid" if i==195 else "tv")
    if op in TENTH_AUDIT_PAIRS.get(i,()):
        if i in (74,173,174,175,176):return metric=="tv"
        if i==195:return metric=="comparison_quantile_grid"
        return metric=="comparison_profile"
    if op in NINTH_AUDIT_PAIRS.get(i,()):
        if i==153:return metric=="comparison_probability_rows"
        if i==193:return metric=="tv"
        if i==234:return metric=="comparison_location_scale"
        return metric=="comparison_profile"
    if op in EIGHTH_AUDIT_PAIRS.get(i,()):
        if i==150:return metric=="comparison_quantile_grid"
        if i==153:return metric=="comparison_probability_rows"
        if i==193:return metric=="tv"
        return metric=="comparison_profile"
    if op in SEVENTH_AUDIT_PAIRS.get(i,()):
        if i in (169,170,171,172,67):return metric=="covmom"
        if i==192:return metric=="comparison_quantile_grid" if op in ("upper_tail_quantile","lower_tail_quantile") else metric=="comparison_hist"
        if i==212:return metric=="comparison_quantile_grid"
        if i==181:return metric=="tv"
        return metric=="cka" if i==28 else metric=="comparison_psd"
    if op in STRUCTURED_PAIRS.get(i,()):
        if i in (169,170,171,172):return metric==("relative" if op=="angular" else "covmom")
        if i==184:return metric=="relative" if op=="angular" else metric=="comparison_profile"
        if i in (191,220,250):return metric=="comparison_psd"
        if i==192:return metric=="comparison_quantile_grid" if op.startswith("quantile_") else metric=="comparison_hist"
        if i==212:return metric=="comparison_quantile_grid"
        if i in (230,231):return metric=="comparison_location_scale"
        return metric=="comparison_profile"
    if op in SIXTH_AUDIT_PAIRS.get(i,()):
        if i in (1,11):return metric=="moments"
        if op=="aitchison":return metric in ("js","tv")
        if i==181:return metric=="tv"
        if op=="multiscale_mmd":return metric=="comparison_hist"
        return metric=="comparison_quantile_grid"
    if op in FIFTH_AUDIT_PAIRS.get(i,()):
        if op in ("gaussian_mmd","laplacian_mmd","conditional_energy"):return metric=="comparison_hist"
        if op=="copula_tail_coexceedance":return metric=="tv"
        return metric=="relative"
    if op in FOURTH_AUDIT_PAIRS.get(i,()):return metric=="relative"
    if op in THIRD_AUDIT_PAIRS.get(i,()):
        if i==17:return metric=="comparison_quantiles"
        if i in (74,173,174,175):return metric=="tv"
        return metric=="comparison_psd"
    if op in SECOND_AUDIT_PAIRS.get(i,()):
        if op in CHI_OPERATORS:
            return metric in ("tv","js","comparison_probability_rows") if i in (2,6,18,21,50,74,79,173,174,175,181,251,) else metric=="comparison_hist"
        if op in ("upper_tail_quantile","lower_tail_quantile"):return metric=="comparison_quantile_grid"
        if op in ("sinkhorn","multiscale_mmd"):return metric=="comparison_hist"
        if op in ("directed_logdet","von_neumann"):return metric in ("moments","covmom")
    if op in EXTRA_AUDIT_PAIRS.get(i,()):
        if op in INFORMATION_OPERATORS:
            if i in (2,6,18,21,50,74,79,173,174,175,181,251):return metric in ("tv","js","comparison_probability_rows")
            return metric=="comparison_hist"
        if op in GAUSSIAN_DIVERGENCES:return metric in ("comparison_hist","covmom","moments")
        if op=="ball_divergence":return metric=="tv" if i in (74,181) else metric=="comparison_hist"
        if i==84:return metric=="comparison_quantile_grid"
        if i==102:return metric in ("unit_l1","comparison_quantile_grid")
        if i in (199,239):return metric=="relative"
    if op in AUDIT_PAIRS.get(i,()):
        if i in (15,28,32,52,67,86,87,159,200) and op in (*MATRIX,"directed_logdet","von_neumann"):
            return metric in ("comparison_psd","cka","covmom")
        if i in (84,85):return metric=="comparison_hist"
        if i in (74,173,174,175,181,251):return metric=="tv"
        if op=="sinkhorn":return metric=="comparison_hist"
    if op in FOLLOWUP_PAIRS.get(i,()):
        if i==144:return metric=="relative"
        if op in FINAL_OPERATORS:return metric=={"hellinger_kantorovich":"comparison_submass","unbalanced_w1":"comparison_submass","sobolev_path":"comparison_path","orthogonal_procrustes":"comparison_anchor_matrix","persistence_silhouette":"comparison_silhouette","resistance_matrix":"comparison_resistance","conditional_energy":"comparison_hist","uncertainty_lcb":"relative"}[op]
        if i in (84,85):return metric==("comparison_quantile_grid" if op in ("quantile_w1","quantile_w2") else "comparison_hist")
        if i in (86,87):return metric=="comparison_psd"
        if op in ("directed_logdet","von_neumann"):return metric=="covmom"
        if op=="persistence_landscape":return metric=="comparison_persistence_landscape"
        if op=="betti_curve":return metric=="comparison_betti"
        if op=="graph_diffusion":return metric=="comparison_graph_diffusion"
        if op=="graph_heat_trace":return metric=="comparison_heat_trace"
        if op in ("characteristic_l2","itakura_saito"):return metric=="relative"
        return metric=="tv"
    if op in SHIFT_COMPARATORS:
        if op=="kuiper" and i in KUIPER_HIST_IDS:return metric=="comparison_hist"
        return ((op in ("upper_tail_quantile","lower_tail_quantile") and metric=="comparison_quantile_grid")
                or (op=="max_sliced_wasserstein" and metric=="comparison_quantiles")
                or (op=="derivative_functional" and metric=="comparison_path")
                or (op in ("kuiper","density_power","pearson_chi2") and metric=="tv"))
    if i>=96:
        from .research_registry import HIST_RESEARCH_OPS
        return (metric=="comparison_hist" and op in HIST_RESEARCH_OPS) or (metric=="comparison_quantile_grid" and op in ("quantile_w1","quantile_w2")) or (metric=="relative" and op in (*DIRECT,"rank_spearman"))
    if op in COMPOSITION:return i==21 and metric=="js"
    if op=="standardized_max":return i in STANDARDIZED_IDS and metric in ("moments","covmom")
    if op in ("standardized_rms","shrinkage_bures","shrinkage_mahalanobis"):return i in FULL_COV_IDS and metric=="covmom"
    if op in DIRECT:return True
    if metric=="comparison_hist" and i in HIST_IDS and op in HIST_OPS:return True
    if op in PROBABILITY and metric in ("js","tv","comparison_probability_rows") and i in PROB_IDS:return True
    if op in MATRIX+("gaussian_ot","mahalanobis") and metric in ("covmom","moments") and i in COV_IDS+PSD_IDS:return True
    if op in MATRIX and metric in ("comparison_psd","cka") and i in PSD_IDS:return True
    if op in SUBSPACE and i in SUBSPACE_IDS and metric=="relative":return True
    if op in BINARY and i in BINARY_IDS and metric=="unit_l1":return True
    if op in RFF_MMD_OPS and metric=="comparison_rff" and i in RFF_IDS:return True
    if op in TIME and metric=="comparison_path" and i in TIME_IDS:return True
    return op in QUANTILE_OPS and metric=="comparison_quantiles" and i in QUANTILE_IDS

def lookup_comparison_entry(selector,rows):
    base,sep,op=selector.partition("~")
    if not sep:return None
    row=next((r for r in rows if r["id"]==base),None)
    if row is None or op not in native_operators(int(base.split("-")[0][1:])):return None
    return {**row,"id":selector,"comparison":op,"comparison_view":"native",
            "flags":[*row["flags"],"--sync-comparison",op,"--sync-comparison-view","native"]}
