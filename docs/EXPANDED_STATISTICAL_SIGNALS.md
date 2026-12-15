> **Superseded inventory:** A01–A95 and the corrected estimator contracts are documented in [STATISTICAL_AUDIT_V2.md](STATISTICAL_AUDIT_V2.md). The earlier counts and estimator descriptions below refer to previous revisions.

# Expanded statistical selection (A09–A55)

All 47 additional signal families are added to the original A01–A08 registry. They are bounded pre-training descriptors, with explicit task/class support, full-precision reports and the existing M1/M2/M3 selection protocol. M3 sends one report per available client. Historical artifacts retain their source commit.

- A09: virtual_transfer
- A10: gradient_covariance
- A11: conditional_gradients
- A12: joint_observables
- A13: kernel_mmd
- A14: loss_tails
- A15: fisher_structure
- A16: activation_gram
- A17: sliced_wasserstein
- A18: support_coverage
- A19: gradient_subspace
- A20: gradient_curvature
- A21: confusion
- A22: decision_geometry
- A23: gradient_cancellation
- A24: cluster_geometry
- A25: replay_age
- A26: preactivation
- A27: batchnorm_shift
- A28: anchor_similarity
- A29: robust_quantiles
- A30: perturbation
- A31: residual_paths
- A32: coactivation
- A33: temporal_trajectory
- A34: layer_error
- A35: preactivation_joint
- A36: synaptic_contributions
- A37: relu_boundaries
- A38: gradient_propagation
- A39: gradient_activation
- A40: layer_parameter_gradients
- A41: normalization_transform
- A42: conditional_preactivation
- A43: neuron_divergence
- A44: synaptic_utilization
- A45: spatial_features
- A46: cross_layer_transform
- A47: gradient_weight
- A48: gradient_sparsity
- A49: activation_spectrum
- A50: activation_patterns
- A51: input_sensitivity
- A52: spatial_gram
- A53: pooling_response
- A54: spatial_frequency
- A55: cross_layer_similarity

Implementation scope: fixed projections (16 dimensions or smaller), native projected linear-head gradients, frozen bootstrap feature encoder, finite virtual SGD step on a disjoint current probe, shared public anchors, task-wise support. M2 pools descriptor centroids; nonlinear descriptors are not claimed to be exact pooled-population statistics. A17 uses a finite projection/quantile descriptor; A18 is fixed-bin projected support occupancy; A28 uses linear centered Gram similarity plus CCA/SVCCA/PWCCA relative to a paired common anchor; A31 uses the first residual block. The descriptors are bounded approximations, not exhaustive variants of each statistical family. No raw samples are sent. Signal extraction cost is logged. No experimental superiority is claimed.

## Active campaign inventory

55 families × 3 primary mechanisms = 165 selectors. One shared random and one shared full baseline = 167 screening trajectories. Compact staged expansion: 240 primary + 22 scale = 262 training trajectories, 318 total jobs. Exhaustive: 55 × 7 mechanisms = 385 selectors; 24 settings, three seeds, four fixed budgets, four thresholds, matched count and byte controls where necessary: 554760 planned trajectories, 554905 jobs. The legacy extended and utility-OFF generators consume the same expanded registry. Historical experiments and conventional Task-IL are unchanged.

## Layer-resolved estimator contract (A34–A55)

Convolution and BatchNorm hooks plus actual residual block outputs preserve the forward graph. All residual blocks and convolution/normalization stages are traced. Pre-ReLU residual sums are reconstructed from the main and skip branches. Fixed actual channel coordinates (up to eight per layer) and fixed sampled parameter coordinates (up to 32 per convolution) bound report sizes. Up to eight private examples per task for backward/parameter probes and 32 for forward probes; spatial positions are not counted as independent client samples. Shared anchors are used for paired comparisons; synthetic anchors are a legacy fallback. Backward probes use eval copies and do not update model parameters or running statistics. Input sensitivity uses loss and true-class-logit gradients, not a full dense Jacobian. Spatial frequency uses Fourier energy and finite-difference Haar-like summaries, not a complete wavelet transform. Activation patterns use fixed-channel occupancy distributions; entropy and coverage can be derived from these distributions. Neuron divergence uses fixed-bin histograms, not an exhaustive set of hypothesis tests. Nonlinear pooled reports are support-weighted descriptor centroids. A10/A15/A16/A26–A29/A31/A32 now use layerwise versions; their coordinate identifier changes to layer_observatory_v1, so old numerical reports cannot be pooled with new ones. A01 and the other original definitions remain unchanged. No claim of full per-neuron/per-parameter coverage or experimental superiority.
