"""Stable A09–A55 expansion; order is prespecified, not tuned on results."""
EXPANSION = ['virtual_transfer','gradient_covariance','conditional_gradients','joint_observables','kernel_mmd','loss_tails','fisher_structure','activation_gram','sliced_wasserstein','support_coverage','gradient_subspace','gradient_curvature','confusion','decision_geometry','gradient_cancellation','cluster_geometry','replay_age','preactivation','batchnorm_shift','anchor_similarity','robust_quantiles','perturbation','residual_paths','coactivation','temporal_trajectory']
LAYER_NAMES = ["layer_error","preactivation_joint","synaptic_contributions","relu_boundaries","gradient_propagation","gradient_activation","layer_parameter_gradients","normalization_transform","conditional_preactivation","neuron_divergence","synaptic_utilization","spatial_features","cross_layer_transform","gradient_weight","gradient_sparsity","activation_spectrum","activation_patterns","input_sensitivity","spatial_gram","pooling_response","spatial_frequency","cross_layer_similarity"]
EXPANSION += LAYER_NAMES
AUDIT_NAMES = ["model_data_decomposition","raw_input","conditional_raw_input","pca_residual","reference_knn","joint_mmd","loss_conditioned_gradient","paired_error_disagreement","bidirectional_transfer","calibration_errors","gradient_loss_tail","model_fisher","raw_spatial","robust_shape","energy_concentration","neural_information","hsic","distance_correlation","copula","cross_cumulants","higher_information","reference_density","density_ratio","mixture_occupancy","density_conditioned_loss","output_covariance","boundary_sensitivity","internal_intervention","hessian_spectrum","jacobian_spectrum","gauss_newton","neural_tangent","natural_gradient","learning_rate_response","neural_collapse","precision_structure","activation_graph","temporal_dependence","drift_path","input_attribution"]
EXPANSION += AUDIT_NAMES
KINDS = tuple("tier_a_ext_"+name for name in EXPANSION)
NATIVE = frozenset("tier_a_ext_"+name for name in (
    "virtual_transfer","gradient_covariance","conditional_gradients","joint_observables",
    "fisher_structure","gradient_subspace","gradient_curvature","gradient_cancellation"))

NATIVE = NATIVE | frozenset("tier_a_ext_"+name for name in ["layer_error","preactivation_joint","gradient_propagation","gradient_activation","layer_parameter_gradients","gradient_weight","gradient_sparsity","input_sensitivity"])

NATIVE = NATIVE | frozenset("tier_a_ext_"+name for name in ["joint_mmd","loss_conditioned_gradient","gradient_loss_tail","model_fisher","neural_information","hsic","distance_correlation","copula","cross_cumulants","higher_information","boundary_sensitivity","hessian_spectrum","jacobian_spectrum","gauss_newton","neural_tangent","natural_gradient","learning_rate_response","bidirectional_transfer","input_attribution"])

from .research_registry import RESEARCH_KINDS
ALL_KINDS = KINDS + RESEARCH_KINDS
