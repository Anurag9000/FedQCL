"""Stable A09–A55 expansion; order is prespecified, not tuned on results."""
EXPANSION = ['virtual_transfer','gradient_covariance','conditional_gradients','joint_observables','kernel_mmd','loss_tails','fisher_structure','activation_gram','sliced_wasserstein','support_coverage','gradient_subspace','gradient_curvature','confusion','decision_geometry','gradient_cancellation','cluster_geometry','replay_age','preactivation','batchnorm_shift','anchor_similarity','robust_quantiles','perturbation','residual_paths','coactivation','temporal_trajectory']
LAYER_NAMES = ["layer_error","preactivation_joint","synaptic_contributions","relu_boundaries","gradient_propagation","gradient_activation","layer_parameter_gradients","normalization_transform","conditional_preactivation","neuron_divergence","synaptic_utilization","spatial_features","cross_layer_transform","gradient_weight","gradient_sparsity","activation_spectrum","activation_patterns","input_sensitivity","spatial_gram","pooling_response","spatial_frequency","cross_layer_similarity"]
EXPANSION += LAYER_NAMES
KINDS = tuple("tier_a_ext_"+name for name in EXPANSION)
NATIVE = frozenset("tier_a_ext_"+name for name in (
    "virtual_transfer","gradient_covariance","conditional_gradients","joint_observables",
    "fisher_structure","gradient_subspace","gradient_curvature","gradient_cancellation"))

NATIVE = NATIVE | frozenset("tier_a_ext_"+name for name in ["layer_error","preactivation_joint","gradient_propagation","gradient_activation","layer_parameter_gradients","gradient_weight","gradient_sparsity","input_sensitivity"])
