"""Opt-in ResNet-18/CIFAR-100 research expansion. Existing IDs are immutable."""
RESEARCH = [
  {
    "id": "A96",
    "name": "weight_distribution",
    "view": "hist",
    "source": "01;12",
    "description": "Fan-in scaled signed weights of a deterministic bounded per-tensor sample"
  },
  {
    "id": "A97",
    "name": "weight_spectrum",
    "view": "hist",
    "source": "02;12",
    "description": "Singular spectrum of a fixed sampled filter-row matrix"
  },
  {
    "id": "A98",
    "name": "filter_coherence",
    "view": "hist",
    "source": "12",
    "description": "Off-diagonal signed cosine similarities of sampled convolution filters"
  },
  {
    "id": "A99",
    "name": "reference_weight_displacement",
    "view": "vector",
    "source": "12;21",
    "description": "Magnitude and direction of displacement from the frozen post-bootstrap reference"
  },
  {
    "id": "A100",
    "name": "population_activity",
    "view": "hist",
    "source": "03;20",
    "description": "Per-image fraction of positive final-stage channels"
  },
  {
    "id": "A101",
    "name": "class_selectivity",
    "view": "vector",
    "source": "13;33",
    "description": "Class-conditioned channel response relative to other observed classes"
  },
  {
    "id": "A102",
    "name": "relu_hurdle",
    "view": "hurdle",
    "source": "03;52;76",
    "description": "Exact zero fraction and conditional positive activation distribution"
  },
  {
    "id": "A103",
    "name": "true_class_margin",
    "view": "hist",
    "source": "08;17",
    "description": "True-class logit minus strongest competing logit"
  },
  {
    "id": "A104",
    "name": "directional_gradient_concentration",
    "view": "vector",
    "source": "04;71",
    "description": "Equal-weight normalized projected-head-gradient resultant"
  },
  {
    "id": "A105",
    "name": "gradient_noise_ratio",
    "view": "vector",
    "source": "04;70",
    "description": "Projected-head-gradient noise-to-signal ratio and both energy components"
  },
  {
    "id": "A106",
    "name": "kernel_target_alignment",
    "view": "vector",
    "source": "07;24",
    "description": "Centered feature Gram alignment with one-hot label Gram"
  },
  {
    "id": "A107",
    "name": "neighborhood_purity",
    "view": "hist",
    "source": "07;65",
    "description": "Leave-one-out nearest-neighbor label agreement per image"
  },
  {
    "id": "A108",
    "name": "twonn_geometry",
    "view": "hist",
    "source": "07;88",
    "description": "Local TwoNN log-radius ratio distribution; reciprocal pooled mean is a separate estimator"
  },
  {
    "id": "A109",
    "name": "spatial_autocorrelation",
    "view": "hist",
    "source": "36;65",
    "description": "Per-image stage-1 Moran I under a four-neighbor spatial graph"
  },
  {
    "id": "A110",
    "name": "brightness_response",
    "view": "vector",
    "source": "36;42",
    "description": "Paired loss and probability-displacement curves under bounded additive brightness perturbations"
  },
  {
    "id": "A111",
    "name": "anchor_forgetting_events",
    "view": "vector",
    "source": "09;14;33",
    "description": "Cumulative correct-to-incorrect transitions on fixed labelled public probes"
  },
  {
    "id": "A112",
    "name": "anchor_retention",
    "view": "vector",
    "source": "09;33",
    "description": "Current accuracy, best prior accuracy, and observed forgetting gap on fixed public probes"
  },
  {
    "id": "A113",
    "name": "virtual_plasticity_retention",
    "view": "vector",
    "source": "33;64",
    "description": "Disjoint current-data virtual SGD step and current/historical loss changes"
  },
  {
    "id": "A114",
    "name": "weight_rank_profile",
    "view": "vector",
    "source": "02;12",
    "description": "Stable and entropy ranks and normalized spectral magnitude of bounded filter-row matrices"
  },
  {
    "id": "A115",
    "name": "activation_statistic_heterogeneity",
    "view": "hist",
    "source": "109.01–109.02",
    "description": "Distributions of per-channel activation means and variances across channels"
  },
  {
    "id": "A116",
    "name": "activation_correlation_profile",
    "view": "hist",
    "source": "109.04;65",
    "description": "Signed off-diagonal correlation distribution of nonconstant selected feature channels"
  },
  {
    "id": "A117",
    "name": "representation_anisotropy",
    "view": "hist",
    "source": "07;71",
    "description": "Pairwise cosine similarity distribution of nonzero image embeddings"
  },
  {
    "id": "A118",
    "name": "selective_risk_profile",
    "view": "vector",
    "source": "08;68",
    "description": "Error rate at prespecified confidence-ranked coverage fractions"
  },
  {
    "id": "A119",
    "name": "anchor_probabilistic_loss",
    "view": "vector",
    "source": "59;68",
    "description": "Aligned per-image true-label negative log likelihood on reserved public probes"
  },
  {
    "id": "A120",
    "name": "translation_response",
    "view": "vector",
    "source": "36;42",
    "description": "Paired prediction and loss responses to one-, two- and four-pixel shifts"
  },
  {
    "id": "A121",
    "name": "frequency_response",
    "view": "vector",
    "source": "36;42;94",
    "description": "Paired loss and prediction responses to low/high spatial frequency attenuation"
  },
  {
    "id": "A122",
    "name": "residual_branch_effect",
    "view": "vector",
    "source": "26;32;36",
    "description": "Signed loss and prediction changes under individual residual-branch removal"
  },
  {
    "id": "A123",
    "name": "joint_residual_interaction",
    "view": "vector",
    "source": "26;32",
    "description": "Factorial loss interaction of stage-2 and stage-3 final residual branches"
  },
  {
    "id": "A124",
    "name": "frozen_anchor_patch",
    "view": "vector",
    "source": "26;29",
    "description": "Paired stage-2 activation replacement using the frozen bootstrap model on the same images"
  },
  {
    "id": "A125",
    "name": "completed_update_allocation",
    "view": "vector",
    "source": "04;15;21",
    "description": "Actual completed local update energy allocation and relative stage displacement"
  },
  {
    "id": "A126",
    "name": "completed_update_turning",
    "view": "pilot",
    "source": "15;21",
    "description": "Angle and magnitude change between consecutive completed local updates in shared sketch coordinates"
  },
  {
    "id": "A127",
    "name": "completed_update_function",
    "view": "vector",
    "source": "15;33",
    "description": "Actual before/after public-anchor prediction change, loss improvement, and parameter-normalized efficiency"
  },
  {
    "id": "A128",
    "name": "reference_interpolation_barrier",
    "view": "pilot",
    "source": "05;12;34",
    "description": "Loss barrier along interpolation between frozen bootstrap and local model states"
  },
  {
    "id": "A129",
    "name": "effective_receptive_field",
    "view": "pilot",
    "source": "36;42",
    "description": "Spatial second moments and anisotropy of input-gradient energy for a selected stage-center response"
  },
  {
    "id": "A130",
    "name": "occlusion_response",
    "view": "vector",
    "source": "25;36;42",
    "description": "Paired functional responses to fixed central image masks of different sizes"
  },
  {
    "id": "A131",
    "name": "contrast_response",
    "view": "vector",
    "source": "36;42",
    "description": "Paired functional responses to fixed contrast changes"
  },
  {
    "id": "A132",
    "name": "blur_response",
    "view": "vector",
    "source": "36;42",
    "description": "Paired functional responses to fixed spatial smoothing kernels"
  },
  {
    "id": "A133",
    "name": "nonlinear_response_remainder",
    "view": "vector",
    "source": "05;16",
    "description": "Finite-difference local linear prediction residual for a fixed brightness perturbation"
  },
  {
    "id": "A134",
    "name": "anchor_margin_erosion",
    "view": "hist",
    "source": "09;14;33",
    "description": "Observed per-anchor historical peak minus current true-label margin"
  },
  {
    "id": "A135",
    "name": "anchor_learning_latency",
    "view": "vector",
    "source": "09;14;33",
    "description": "Observed first-correct and sustained-correct acquisition latency with explicit unlearned fraction"
  },
  {
    "id": "A136",
    "name": "feature_rips_persistence",
    "view": "pilot",
    "source": "88;103",
    "description": "Bounded exact H0/H1 Vietoris–Rips finite persistence summaries on normalized local embeddings"
  },
  {
    "id": "A137",
    "name": "feature_graph_signal_energy",
    "view": "pilot",
    "source": "104;105",
    "description": "Class-label smoothness and Laplacian spectral energy on local feature kNN graph"
  },
  {
    "id": "A138",
    "name": "threeway_kernel_dependence",
    "view": "pilot",
    "source": "92;93",
    "description": "Three-way dHSIC on fixed projected activation coordinates with permuted reference"
  },
  {
    "id": "A139",
    "name": "conditional_coding_gain",
    "view": "pilot",
    "source": "66;85",
    "description": "Disjoint held-out regularized feature decoder versus smoothed class prior"
  },
  {
    "id": "A140",
    "name": "uncertainty_adjusted_margin",
    "view": "uncertain",
    "source": "59;60;70",
    "description": "Mean and second moment of bounded true-class margin with support-aware standardized distance"
  },
  {
    "id": "A141",
    "name": "adaptive_brightness_acquisition",
    "view": "vector",
    "source": "79;84;101",
    "description": "Cheap disjoint pilot determines expensive paired perturbation probe size"
  },
  {
    "id": "A142",
    "name": "anchor_procrustes_geometry",
    "view": "pilot",
    "source": "07;34;74",
    "description": "Matched public anchor feature Procrustes residual relative to frozen reference"
  },
  {
    "id": "A143",
    "name": "spatial_variogram_profile",
    "view": "vector",
    "source": "65;94",
    "description": "Directional stage-one spatial semivariograms at fixed lags"
  },
  {
    "id": "A144",
    "name": "feature_split_half_reliability",
    "view": "pilot",
    "source": "68;109",
    "description": "Within-observation split-half stability of activation moments and class-kernel alignment"
  },
  {
    "id": "A145",
    "name": "replay_aware_virtual_utility",
    "view": "pilot",
    "source": "33.10;33.11",
    "description": "Disjoint evaluation of virtual current plus pooled-replay SGD"
  },
  {
    "id": "A146",
    "name": "backbone_head_plasticity",
    "view": "pilot",
    "source": "33.10;33.11",
    "description": "Separate backbone-only and task-head-only virtual ER effects"
  },
  {
    "id": "A147",
    "name": "batchnorm_state_substitution",
    "view": "pilot",
    "source": "32.08",
    "description": "Isolated substitution of reference running means and variances"
  },
  {
    "id": "A148",
    "name": "conv_bn_folded_drift",
    "view": "pilot",
    "source": "12.08;34.08",
    "description": "Aligned inference-equivalent folded convolution weights and biases"
  },
  {
    "id": "A149",
    "name": "restricted_model_stitching",
    "view": "pilot",
    "source": "29.01",
    "description": "Held-out local downstream compatibility of reference stage-two features with a fitted diagonal affine adapter"
  },
  {
    "id": "A150",
    "name": "persistent_example_difficulty",
    "view": "pilot",
    "source": "14.02",
    "description": "Observed cumulative and mean loss on aligned public anchors"
  },
  {
    "id": "A151",
    "name": "temporal_activation_turnover",
    "view": "pilot",
    "source": "13.06;18.12",
    "description": "Consecutive-round aligned anchor preactivation sign turnover outside deadband"
  },
  {
    "id": "A152",
    "name": "feature_equivariance",
    "view": "pilot",
    "source": "36.06",
    "description": "Spatially aligned stage-one response under a fixed translation"
  },
  {
    "id": "A153",
    "name": "activation_region_crossing",
    "view": "pilot",
    "source": "19.05",
    "description": "Sampled activation sign crossings along a brightness path"
  },
  {
    "id": "A154",
    "name": "intervention_dose_response",
    "view": "pilot",
    "source": "32.12",
    "description": "Paired loss response under increasing fixed-channel suppression"
  },
  {
    "id": "A155",
    "name": "attribution_faithfulness",
    "view": "pilot",
    "source": "25.10",
    "description": "Matched gradient-ranked, random and low-ranked input deletion"
  },
  {
    "id": "A156",
    "name": "functional_low_rank_sensitivity",
    "view": "pilot",
    "source": "11.05",
    "description": "Paired functional effect of two low-rank reconstructions of a fixed convolution"
  },
  {
    "id": "A157",
    "name": "batch_order_sensitivity",
    "view": "pilot",
    "source": "21.04",
    "description": "Two-step replay-aware virtual update with reversed identical minibatch order"
  },
  {
    "id": "A158",
    "name": "historical_update_influence",
    "view": "pilot",
    "source": "10.09;21.12",
    "description": "Current loss gradient alignment with sketches of actual preceding completed shared updates"
  },
  {
    "id": "A159",
    "name": "class_adjusted_covariance",
    "view": "pilot",
    "source": "13.08;57.01",
    "description": "Class-indexed projected within-class covariance matrices, equal outer class weighting over common support"
  },
  {
    "id": "A160",
    "name": "robust_projection_outlyingness",
    "view": "pilot",
    "source": "76.08",
    "description": "Maximum robust outlyingness across common frozen-feature projections"
  },
  {
    "id": "A161",
    "name": "spatial_occlusion_interaction",
    "view": "pilot",
    "source": "42.12",
    "description": "Factorial nonadditivity of disjoint spatial masks"
  },
  {
    "id": "A162",
    "name": "backbone_classifier_compatibility",
    "view": "pilot",
    "source": "34.06",
    "description": "Crossed reference/local backbone and classifier functional effects"
  },
  {
    "id": "A163",
    "name": "last_download_interpolation",
    "view": "pilot",
    "source": "34.07",
    "description": "Loss barrier from actually downloaded client checkpoint to current local state"
  },
  {
    "id": "A164",
    "name": "composition_conditional_loss",
    "view": "pilot",
    "source": "distribution-shift-report 11.2",
    "description": "Class composition and within-class loss change with unsupported mass"
  },
  {
    "id": "A165",
    "name": "gradient_drift_factorization",
    "view": "pilot",
    "source": "distribution-shift-report 4.3",
    "description": "Exact projected head-gradient mean and covariance decomposition"
  },
  {
    "id": "A166",
    "name": "reference_conditioned_residual",
    "view": "pilot",
    "source": "distribution-shift-report 11.2",
    "description": "Held-out loss residual from frozen reference ridge regression"
  },
  {
    "id": "A167",
    "name": "standardized_predictive_residual",
    "view": "pilot",
    "source": "distribution-shift-report 5.3",
    "description": "Reference-standardized class-conditional predictive residuals"
  },
  {
    "id": "A168",
    "name": "class_prior_adjusted_prediction",
    "view": "pilot",
    "source": "distribution-shift-report 11.2",
    "description": "Common class-weighted output means"
  },
  {
    "id": "A169",
    "name": "uniform_target_gradient",
    "view": "pilot",
    "source": "distribution-shift-report 4.4",
    "description": "Projected head gradient of KL(uniform||prediction)"
  },
  {
    "id": "A170",
    "name": "entropy_gradient",
    "view": "pilot",
    "source": "distribution-shift-report 4.4",
    "description": "Projected head gradient of predictive entropy"
  },
  {
    "id": "A171",
    "name": "teacher_disagreement_gradient",
    "view": "pilot",
    "source": "distribution-shift-report 4.4",
    "description": "Projected head gradient of frozen-teacher KL"
  },
  {
    "id": "A172",
    "name": "augmentation_consistency_gradient",
    "view": "pilot",
    "source": "distribution-shift-report 4.4",
    "description": "Projected head gradient of paired translation consistency KL"
  },
  {
    "id": "A173",
    "name": "local_binary_texture",
    "view": "pilot",
    "source": "distribution-shift-report 2",
    "description": "Eight-neighbor local binary pattern code histogram"
  },
  {
    "id": "A174",
    "name": "graylevel_cooccurrence",
    "view": "pilot",
    "source": "distribution-shift-report 2",
    "description": "Horizontal and vertical fixed-bin gray-level co-occurrence"
  },
  {
    "id": "A175",
    "name": "edge_orientation",
    "view": "pilot",
    "source": "distribution-shift-report 2",
    "description": "Magnitude-weighted unsigned edge orientation histogram"
  },
  {
    "id": "A176",
    "name": "activation_pattern_rarity",
    "view": "pilot",
    "source": "distribution-shift-report 3.3",
    "description": "Reference-smoothed binary activation code surprisal and novelty"
  },
  {
    "id": "A177",
    "name": "reference_channel_exceedance",
    "view": "pilot",
    "source": "distribution-shift-report 3.2",
    "description": "Frozen reference channel tail exceedance"
  },
  {
    "id": "A178",
    "name": "sparse_neuron_drift",
    "view": "pilot",
    "source": "distribution-shift-report 25.1",
    "description": "Channel-wise quantile discrepancy concentration"
  },
  {
    "id": "A179",
    "name": "cross_layer_drift_amplification",
    "view": "pilot",
    "source": "distribution-shift-report 3.3",
    "description": "Stage-wise reference standardized quantile drift"
  },
  {
    "id": "A180",
    "name": "neighborhood_hubness",
    "view": "pilot",
    "source": "distribution-shift-report 9",
    "description": "Within-window kNN assignment hubness"
  },
  {
    "id": "A181",
    "name": "reference_pit",
    "view": "pilot",
    "source": "distribution-shift-report 13.1",
    "description": "Reference empirical midrank PIT histogram"
  },
  {
    "id": "A182",
    "name": "reference_surprisal",
    "view": "pilot",
    "source": "distribution-shift-report 14.1",
    "description": "Reference-fit Gaussian surprisal profile"
  },
  {
    "id": "A183",
    "name": "density_ratio_ess",
    "view": "pilot",
    "source": "distribution-shift-report 13.2",
    "description": "Held-out density-ratio importance-weight ESS"
  },
  {
    "id": "A184",
    "name": "reference_stein_features",
    "view": "pilot",
    "source": "distribution-shift-report 13.2",
    "description": "Gaussian reference score Stein test-function moments"
  },
  {
    "id": "A185",
    "name": "conditional_quantile_residual",
    "view": "pilot",
    "source": "distribution-shift-report 11.2",
    "description": "Class-conditional reference quantile residuals"
  },
  {
    "id": "A186",
    "name": "directional_reference_coverage",
    "view": "pilot",
    "source": "distribution-shift-report 13.2",
    "description": "Bidirectional calibrated nearest-neighbor coverage"
  },
  {
    "id": "A187", "name": "reference_normalized_fusion", "view": "pilot", "source": "distribution-shift-report 28.2;28.4", "description": "Reference-standardized multichannel drift with held-out acquisition gate"
  }
]
RESEARCH.extend([
  {
    "id": "A188",
    "name": "conditional_neural_dependence",
    "view": "pilot",
    "source": "distribution-shift 11.2; quantitative 55",
    "description": "Class-stratified binary-rank conditional activation/gradient/loss mutual information"
  },
  {
    "id": "A189",
    "name": "nonlinear_predictive_moments",
    "view": "pilot",
    "source": "distribution-shift 11.2",
    "description": "Class-balanced nonlinear residual-feature cross-moment discrepancy"
  },
  {
    "id": "A190",
    "name": "curvature_adjusted_task_influence",
    "view": "pilot",
    "source": "quantitative 10.08;33.10",
    "description": "Damped exact softmax curvature in shared feature gain coordinates and cross-task influence"
  },
  {
    "id": "A191",
    "name": "task_gradient_subspace_interference",
    "view": "pilot",
    "source": "quantitative 15.07;33.10",
    "description": "Current/replay gradient covariance subspace overlap in shared gain coordinates"
  },
  {
    "id": "A192",
    "name": "feature_task_specialization",
    "view": "pilot",
    "source": "quantitative 33.04",
    "description": "Task-share and entropy of fixed-channel activity on balanced public anchors"
  },
  {
    "id": "A193",
    "name": "feature_birth_death",
    "view": "pilot",
    "source": "quantitative 33.01–33.03",
    "description": "Consecutive observed-round channel threshold events on aligned anchors"
  },
  {
    "id": "A194",
    "name": "subnetwork_sufficiency_frontier",
    "view": "pilot",
    "source": "quantitative 29.02;29.03",
    "description": "Head-ranked final feature retention versus deterministic random controls"
  },
  {
    "id": "A195",
    "name": "sparse_reference_dictionary",
    "view": "pilot",
    "source": "quantitative 27.06;28.08",
    "description": "Reference-fit sparse nonnegative dictionary coding and reconstruction residual"
  },
  {
    "id": "A196",
    "name": "conditional_residual_utilization",
    "view": "pilot",
    "source": "quantitative 32.09",
    "description": "Class-balanced residual block identity substitution effects"
  },
  {
    "id": "A197",
    "name": "reference_kernel_stein",
    "view": "pilot",
    "source": "distribution-shift 13.2;19.2",
    "description": "IMQ kernel Stein U-statistic with fitted Gaussian reference score"
  },
  {
    "id": "A198",
    "name": "conformal_set_behavior",
    "view": "pilot",
    "source": "quantitative 08.10",
    "description": "Reference-calibrated prediction set size, observed coverage and nonconformity"
  },
  {
    "id": "A199",
    "name": "characteristic_function_features",
    "view": "pilot",
    "source": "distribution-shift 13.1;21.1",
    "description": "Fixed-frequency empirical characteristic function residual in frozen feature coordinates"
  },
  {
    "id": "A200",
    "name": "regional_channel_covariance",
    "view": "pilot",
    "source": "quantitative 42.08",
    "description": "Image-level channel covariance within fixed spatial quadrants"
  },
  {
    "id": "A201",
    "name": "haar_multiscale_energy",
    "view": "pilot",
    "source": "distribution-shift 17.2;quantitative 42.07",
    "description": "Two-level orthonormal Haar detail energy per color channel"
  },
  {
    "id": "A202",
    "name": "orientation_frequency_response",
    "view": "pilot",
    "source": "quantitative 42.01–42.04",
    "description": "Matched sinusoidal perturbations over orientations frequencies and phases"
  },
  {
    "id": "A203",
    "name": "downsampling_phase_sensitivity",
    "view": "pilot",
    "source": "quantitative 36.10;42.09",
    "description": "One-pixel phase shift response with and without fixed low-pass filtering"
  },
  {
    "id": "A204",
    "name": "cross_stage_gain_curvature",
    "view": "pilot",
    "source": "quantitative 16.09",
    "description": "Mixed central finite differences of CE in three stage gain coordinates"
  },
  {
    "id": "A205",
    "name": "fake_quantization_response",
    "view": "pilot",
    "source": "quantitative 11.06;22.10",
    "description": "Separate activation and head-weight symmetric fake quantization response at 4/8 bits"
  }
])
RESEARCH.extend([
  {
    "id": "A206",
    "name": "reference_persistence_bottleneck",
    "view": "pilot",
    "source": "distribution-shift 22.3;23.2",
    "description": "Finite H0/H1 bottleneck distance to matched frozen-reference point cloud"
  },
  {
    "id": "A207",
    "name": "reference_persistence_w1",
    "view": "pilot",
    "source": "distribution-shift 22.3;23.2",
    "description": "Finite H0/H1 persistence Wasserstein-1 distance to matched frozen-reference point cloud"
  },
  {
    "id": "A208",
    "name": "reference_persistence_w2",
    "view": "pilot",
    "source": "distribution-shift 22.3;23.2",
    "description": "Finite H0/H1 persistence Wasserstein-2 distance to matched frozen-reference point cloud"
  },
  {
    "id": "A209",
    "name": "reference_mst_crossmatch",
    "view": "pilot",
    "source": "distribution-shift 22.3;23.2",
    "description": "Reference MST cross-edge mixing fraction and permutation-standardized effect (legacy identifier; not minimum matching)"
  },
  {
    "id": "A210",
    "name": "reference_knn_crossmatch",
    "view": "pilot",
    "source": "distribution-shift 22.3;23.2",
    "description": "Reference weighted KNN cross-edge mixing fraction and permutation-standardized effect (legacy identifier; not minimum matching)"
  }
])
RESEARCH.extend([
  {
    "id": "A211",
    "name": "gauge_canonicalized_drift",
    "view": "pilot",
    "source": "12.08",
    "description": "Folded internal Conv-BN-ReLU positive-scale canonicalization and reference displacement"
  },
  {
    "id": "A212",
    "name": "singular_vector_leverage",
    "view": "pilot",
    "source": "12.02",
    "description": "Top-mode row and column leverage concentration"
  },
  {
    "id": "A213",
    "name": "weight_orthogonality_defect",
    "view": "pilot",
    "source": "12.04",
    "description": "Normalized sampled filter-row Gram orthogonality defect"
  },
  {
    "id": "A214",
    "name": "layer_jacobian_transport",
    "view": "pilot",
    "source": "06.02",
    "description": "Direct and composed restricted stage Jacobian directional energy"
  },
  {
    "id": "A215",
    "name": "restricted_dynamical_isometry",
    "view": "pilot",
    "source": "06.03",
    "description": "Restricted end-to-end feature Jacobian singular values and log-isometry deviation"
  },
  {
    "id": "A216",
    "name": "head_parameter_sharpness",
    "view": "pilot",
    "source": "05.07",
    "description": "Projected gradient ascent in bounded task-head parameter ball"
  },
  {
    "id": "A217",
    "name": "searched_decision_boundary",
    "view": "pilot",
    "source": "06;10",
    "description": "Bounded input-gradient boundary search with explicit censoring"
  },
  {
    "id": "A218",
    "name": "downstream_compensation",
    "view": "pilot",
    "source": "32",
    "description": "Paired early feature disruption and later relative response attenuation"
  },
  {
    "id": "A219",
    "name": "pathway_restoration",
    "view": "pilot",
    "source": "32",
    "description": "Held-out ranked versus random downstream channel restoration"
  },
  {
    "id": "A220",
    "name": "stimulus_noise_correlation",
    "view": "pilot",
    "source": "13;20",
    "description": "Within-image repeated-view versus between-image covariance"
  },
  {
    "id": "A221",
    "name": "discrete_pid_imin",
    "view": "pilot",
    "source": "85;shift 11",
    "description": "Two-source discrete I_min partial information decomposition"
  },
  {
    "id": "A222",
    "name": "local_tangent_geometry",
    "view": "pilot",
    "source": "07;105",
    "description": "Local feature-neighbor tangent spectra and principal subspace overlap"
  },
  {
    "id": "A223",
    "name": "geodesic_distortion",
    "view": "pilot",
    "source": "07;105",
    "description": "Connected-pair geodesic to Euclidean distortion in local kNN graph"
  },
  {
    "id": "A224",
    "name": "activation_effective_resistance",
    "view": "pilot",
    "source": "105;shift 16",
    "description": "Effective resistance on connected fixed-coordinate activation graph"
  },
  {
    "id": "A225",
    "name": "conditional_domain_classifier",
    "view": "pilot",
    "source": "shift 23",
    "description": "Class-balanced held-out within-class domain classification"
  },
  {
    "id": "A226",
    "name": "weight_sign_magnitude_coupling",
    "view": "pilot",
    "source": "12.10",
    "description": "Positive/negative magnitude quantile and sign fraction profiles"
  },
  {
    "id": "A227",
    "name": "rate_matched_synchrony",
    "view": "pilot",
    "source": "13;20",
    "description": "Coactivation excess relative to independent fixed-marginal Bernoulli rates"
  },
  {
    "id": "A228",
    "name": "reference_partial_transport",
    "view": "pilot",
    "source": "shift 20",
    "description": "Matched mass partial optimal transport on bounded frozen-feature clouds"
  },
  {
    "id": "A229",
    "name": "reference_gromov_wasserstein",
    "view": "pilot",
    "source": "shift 20",
    "description": "Approximate squared Gromov-Wasserstein geometry on equal-weight reference clouds"
  },
  {
    "id": "A230",
    "name": "median_of_means_location",
    "view": "pilot",
    "source": "shift 12",
    "description": "Deterministic randomized-block median-of-means projected location"
  },
  {
    "id": "A231",
    "name": "huber_reference_location",
    "view": "pilot",
    "source": "shift 12",
    "description": "Reference-scaled Huber M-location of projected activations"
  },
  {
    "id": "A232",
    "name": "adaptive_covariance_shrinkage",
    "view": "pilot",
    "source": "shift 15",
    "description": "OAS shrinkage covariance with estimated shrinkage intensity"
  },
  {
    "id": "A233",
    "name": "conditional_permutation_dependence",
    "view": "pilot",
    "source": "shift 23",
    "description": "Within-label permutation-adjusted rank dependence"
  },
  {
    "id": "A234",
    "name": "heldout_projection_drift",
    "view": "pilot",
    "source": "shift 20;23",
    "description": "Discovery-fit sparse direction evaluated on disjoint local/reference samples"
  },
  {
    "id": "A235",
    "name": "bootstrap_descriptor_uncertainty",
    "view": "pilot",
    "source": "shift 28",
    "description": "Reference-relative projected mean discrepancy, bootstrap width and descriptive studentized effect"
  },
  {
    "id": "A236",
    "name": "temporal_extreme_clustering",
    "view": "pilot",
    "source": "shift 12;17",
    "description": "Consecutive observed-window gradient-tail events relative to frozen reference"
  },
  {
    "id": "A237",
    "name": "heldout_regularized_cca",
    "view": "pilot",
    "source": "quantitative 07;88",
    "description": "Reference-fit paired ridge CCA evaluated on disjoint paired views"
  },
  {
    "id": "A238",
    "name": "conditional_residual_dependence",
    "view": "pilot",
    "source": "shift 11;23",
    "description": "Cross-fit nonlinear feature dependence after conditioning on label"
  },
  {
    "id": "A239",
    "name": "persistence_image_profile",
    "view": "pilot",
    "source": "shift 16;22",
    "description": "Fixed-grid lifetime-weighted finite persistence image"
  }
])
RESEARCH.extend([
  {
    "id": "A240",
    "name": "feature_lineage",
    "view": "pilot",
    "source": "33.03",
    "description": "Anchor-response matching with held-out functional agreement and split/merge candidates"
  },
  {
    "id": "A241",
    "name": "feature_differentiation",
    "view": "pilot",
    "source": "33.05",
    "description": "Divergence of reference-similar channels on held-out anchors"
  },
  {
    "id": "A242",
    "name": "module_formation_stability",
    "view": "pilot",
    "source": "33.06",
    "description": "Fixed-threshold activation graph community co-membership stability"
  },
  {
    "id": "A243",
    "name": "task_interference_matrix",
    "view": "pilot",
    "source": "33.10",
    "description": "Directed held-out task loss changes after individual task SGD steps"
  },
  {
    "id": "A244",
    "name": "backbone_curvature_influence",
    "view": "pilot",
    "source": "10.08",
    "description": "Damped projected shared-backbone Hessian influence and solve residual"
  },
  {
    "id": "A245",
    "name": "checkpoint_tracin",
    "view": "pilot",
    "source": "10.09",
    "description": "Learning-rate-weighted paired public-anchor gradient inner products at actual completed local checkpoints"
  },
  {
    "id": "A246",
    "name": "feature_necessity_frontier",
    "view": "pilot",
    "source": "32",
    "description": "Held-out ranked versus random feature removal at three fractions"
  },
  {
    "id": "A247",
    "name": "circuit_transferability",
    "view": "pilot",
    "source": "32.11",
    "description": "Cross-task transfer of pilot-discovered feature intervention"
  },
  {
    "id": "A248",
    "name": "kronecker_separability",
    "view": "pilot",
    "source": "12.05",
    "description": "Rank-one Kronecker residual of declared convolution reshape"
  },
  {
    "id": "A249",
    "name": "backbone_curvature_alignment",
    "view": "pilot",
    "source": "05.08",
    "description": "Gradient energy along signed Ritz modes in shared-backbone coordinates"
  },
  {
    "id": "A250",
    "name": "empirical_model_fisher_gap",
    "view": "pilot",
    "source": "05.04;05.05",
    "description": "Direct projected empirical-versus-model Fisher discrepancy"
  },
  {
    "id": "A251",
    "name": "confusion_label_shift",
    "view": "pilot",
    "source": "shift 1.2",
    "description": "Regularized confusion inversion of unlabeled prediction frequencies with fit diagnostics"
  },
  {
    "id": "A252",
    "name": "calibration_slope_intercept",
    "view": "pilot",
    "source": "68.01",
    "description": "Disjoint reference-fit top-label log-odds calibration and local residual diagnostics"
  },
  {
    "id": "A253",
    "name": "conditional_conformal_coverage",
    "view": "pilot",
    "source": "68.07",
    "description": "Class-conditioned empirical coverage and set width at fixed marginal conformal thresholds"
  },
  {
    "id": "A254",
    "name": "conditional_activation_gradient_information",
    "view": "pilot",
    "source": "85.04;shift 11",
    "description": "Discretized activation-gradient MI conditional on loss bin and label"
  }
])
RESEARCH.extend([
  {
    "id": "A255",
    "name": "label_availability_monitor",
    "view": "pilot",
    "source": "shift 4.4;28.2",
    "description": "Fixed-sentinel label-free and timestamped delayed supervised observations"
  },
  {
    "id": "A256",
    "name": "multiscale_observation_monitor",
    "view": "pilot",
    "source": "shift 24;28.5",
    "description": "Short/long contiguous rolling feature-mean observation windows"
  },
  {
    "id": "A257",
    "name": "diagnostic_escalation",
    "view": "pilot",
    "source": "shift 28.2;28.5",
    "description": "Cheap pilot gating of bounded curvature, Jacobian and topology diagnostics"
  }
])
RESEARCH_NAMES = tuple(x["name"] for x in RESEARCH)
RESEARCH_KINDS = tuple("tier_a_ext_"+name for name in RESEARCH_NAMES)
# Histograms are one normalized row per block. No TV variant: default is TV.
HIST_RESEARCH_OPS = ("kl","reverse_kl","jeffreys","js","hellinger","triangular","renyi","ks","cvm","anderson_darling","w1","w2","energy")
# Signed vectors retain magnitude; angular is not universally informative.
VECTOR_RESEARCH_OPS = ("canberra","bray_curtis")
def research_operators(i):
    if not 96 <= i < 96+len(RESEARCH):
        return ()
    entry=RESEARCH[i-96]
    if entry["view"]=="hist":
        return HIST_RESEARCH_OPS+("quantile_w1","quantile_w2")
    if entry["view"] in ("hurdle","pilot","uncertain"):
        return ()  # dedicated zero-mass plus conditional-positive default
    # Scalar alignment/concentration: alternate normalized scalar distances duplicate default.
    if entry["name"] in ("directional_gradient_concentration","kernel_target_alignment"):
        return ()
    return VECTOR_RESEARCH_OPS+("rank_spearman",) if entry["name"] in ("class_selectivity","anchor_probabilistic_loss") else VECTOR_RESEARCH_OPS
