"""Stable A09–A33 expansion; order is prespecified, not tuned on results."""
EXPANSION = ['virtual_transfer','gradient_covariance','conditional_gradients','joint_observables','kernel_mmd','loss_tails','fisher_structure','activation_gram','sliced_wasserstein','support_coverage','gradient_subspace','gradient_curvature','confusion','decision_geometry','gradient_cancellation','cluster_geometry','replay_age','preactivation','batchnorm_shift','anchor_similarity','robust_quantiles','perturbation','residual_paths','coactivation','temporal_trajectory']
KINDS = tuple("tier_a_ext_"+name for name in EXPANSION)
NATIVE = frozenset("tier_a_ext_"+name for name in (
    "virtual_transfer","gradient_covariance","conditional_gradients","joint_observables",
    "fisher_structure","gradient_subspace","gradient_curvature","gradient_cancellation"))
