# Signal and comparison operator catalog

This catalog is generated from `configs/sync/comparison_matrix.json` and describes the current comparison registry. It keeps the measured signal separate from the operator applied to its descriptor.

## Canonical naming convention

A comparison selector is represented by independent named fields. The signal/operator pair is an explicit subkey; reference mode and selection policy are separate axes around that pair:

- `signal_name`: the measured information family.
- `descriptor_mode`: the form emitted by that signal (for example histogram, vector, matrix, trajectory, or a signal-defined native representation).
- `reference_mode`: which reference is used: `client_history_last_sync`, `server_aggregate_history`, or `peer_reports`.
- `comparison_operator`: the operation applied to descriptors. `native_default` means the signal-specific default behavior; it is not an operator in the registered operator menu.
- `signal_operator_pair`: the readable pair key formed from `signal_key` and `comparison_operator`.
- `selection_policy`: the selector policy applied to the evidence, recorded separately from the reference used to measure it.
- `selector_variant`: any additional filter, objective, precision, sampling, or acquisition setting.

Canonical selector names use `signal-<name>__descriptor-<mode>__reference-<mode>__operator-<name>__policy-<selection-policy>__variant-<settings>`. Full run paths prepend setting, seed, client count, selection mode, fixed k or threshold, and fresh/retained start. Baselines use `selection-random`, `selection-full`, or an explicit matched-control name. New ledgers record the previous A/M and experiment IDs in `legacy_selector_id` and `legacy_experiment_id`.

On 2026-12-18, all **1,163** local result directories with saved selective-synchronization configs were moved to canonical semantic paths. Each new directory has a `canonical_naming.json` sidecar recording its axes and the original config hash. The old result paths remain as relative symlinks for compatibility. The complete old-to-new map is [CANONICAL_RUN_NAME_MAP.jsonl](CANONICAL_RUN_NAME_MAP.jsonl). Run contents and source-provenance fields were left unchanged.

`Axx` is a legacy signal-family code; `M1/M2/M3` are legacy reference-mode codes. Neither is a comparison operator. The separate `~operator` suffix in old IDs names the operator. Some signal definitions also carry an observable descriptor/view; that is recorded as `descriptor_mode`, not mistaken for the statistical comparison operator. The source registry retains legacy IDs as lookup aliases; generated run IDs and migrated result paths use semantic names.

For example, old ID `A26-M3~ks` means signal `preactivation`, peer-report reference, and operator `ks`; its separate pair key is `signal-preactivation__operator-ks`. The descriptor and selection policy are also explicit in the new name/config.

## All signal families and their registered comparison operators

`native default` is included as an available choice for each family. The remaining entries are the compatible, explicitly registered operators for that signal.

| Legacy code | Signal name | Display name | Registered comparisons |
|---|---|---|---|
| A01 | `activation_distribution` | Activation Distribution | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `density_power`, `pearson_chi2`, `directed_logdet`, `von_neumann`, `neyman_chi2`, `conditional_energy`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A02 | `functional_predictions` | Functional Predictions | `native default`, `kl`, `reverse_kl`, `jeffreys`, `tv`, `hellinger`, `triangular`, `renyi`, `angular`, `canberra`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A03 | `replay_loss_forgetting` | Replay Loss Forgetting | `native default`, `angular`, `canberra`, `bray_curtis` |
| A04 | `gradient_interference` | Gradient Interference | `native default`, `angular`, `canberra`, `bray_curtis` |
| A05 | `class_conditional_prototypes` | Class Conditional Prototypes | `native default`, `angular`, `canberra`, `bray_curtis` |
| A06 | `current_historical_js` | Current Historical Js | `native default`, `kl`, `reverse_kl`, `jeffreys`, `tv`, `hellinger`, `triangular`, `renyi`, `angular`, `canberra`, `aitchison`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A07 | `model_update_similarity` | Model Update Similarity | `native default`, `angular`, `canberra`, `bray_curtis` |
| A08 | `replay_aware_gradients` | Replay Aware Gradients | `native default`, `angular`, `canberra`, `bray_curtis` |
| A09 | `virtual_transfer` | Virtual Transfer | `native default`, `angular`, `canberra`, `bray_curtis` |
| A10 | `gradient_covariance` | Gradient Covariance | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A11 | `conditional_gradients` | Conditional Gradients | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A12 | `joint_observables` | Joint Observables | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A13 | `kernel_mmd` | Kernel Mmd | `native default`, `multiscale_mmd`, `conditional_mmd`, `angular`, `canberra`, `bray_curtis` |
| A14 | `loss_tails` | Loss Tails | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `conditional_energy`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A15 | `fisher_structure` | Fisher Structure | `native default`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A16 | `activation_gram` | Activation Gram | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A17 | `sliced_wasserstein` | Sliced Wasserstein | `native default`, `sliced_wasserstein`, `angular`, `canberra`, `bray_curtis`, `max_sliced_wasserstein`, `sliced_wasserstein2`, `max_sliced_wasserstein2` |
| A18 | `support_coverage` | Support Coverage | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `multiscale_mmd`, `energy`, `angular`, `canberra`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A19 | `gradient_subspace` | Gradient Subspace | `native default`, `angular`, `canberra`, `bray_curtis`, `principal_angles`, `chordal` |
| A20 | `gradient_curvature` | Gradient Curvature | `native default`, `angular`, `canberra`, `bray_curtis` |
| A21 | `confusion` | Confusion | `native default`, `kl`, `reverse_kl`, `jeffreys`, `tv`, `hellinger`, `triangular`, `renyi`, `angular`, `canberra`, `aitchison`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A22 | `decision_geometry` | Decision Geometry | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A23 | `gradient_cancellation` | Gradient Cancellation | `native default`, `angular`, `canberra`, `bray_curtis` |
| A24 | `cluster_geometry` | Cluster Geometry | `native default`, `angular`, `canberra`, `bray_curtis` |
| A25 | `replay_age` | Replay Age | `native default`, `angular`, `canberra`, `bray_curtis` |
| A26 | `preactivation` | Preactivation | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A27 | `batchnorm_shift` | Batchnorm Shift | `native default`, `angular`, `canberra`, `bray_curtis` |
| A28 | `anchor_similarity` | Anchor Similarity | `native default`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A29 | `robust_quantiles` | Robust Quantiles | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A30 | `perturbation` | Perturbation | `native default`, `angular`, `canberra`, `bray_curtis` |
| A31 | `residual_paths` | Residual Paths | `native default`, `angular`, `canberra`, `bray_curtis` |
| A32 | `coactivation` | Coactivation | `native default`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A33 | `temporal_trajectory` | Temporal Trajectory | `native default`, `angular`, `canberra`, `bray_curtis`, `functional`, `dtw`, `frechet`, `derivative_functional`, `sobolev_path` |
| A34 | `layer_error` | Layer Error | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A35 | `preactivation_joint` | Preactivation Joint | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A36 | `synaptic_contributions` | Synaptic Contributions | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A37 | `relu_boundaries` | Relu Boundaries | `native default`, `angular`, `canberra`, `bray_curtis` |
| A38 | `gradient_propagation` | Gradient Propagation | `native default`, `angular`, `canberra`, `bray_curtis` |
| A39 | `gradient_activation` | Gradient Activation | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A40 | `layer_parameter_gradients` | Layer Parameter Gradients | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A41 | `normalization_transform` | Normalization Transform | `native default`, `angular`, `canberra`, `bray_curtis` |
| A42 | `conditional_preactivation` | Conditional Preactivation | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `conditional_energy`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A43 | `neuron_divergence` | Neuron Divergence | `native default`, `angular`, `canberra` |
| A44 | `synaptic_utilization` | Synaptic Utilization | `native default`, `angular`, `canberra`, `bray_curtis` |
| A45 | `spatial_features` | Spatial Features | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A46 | `cross_layer_transform` | Cross Layer Transform | `native default`, `angular`, `canberra`, `bray_curtis` |
| A47 | `gradient_weight` | Gradient Weight | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A48 | `gradient_sparsity` | Gradient Sparsity | `native default`, `angular`, `canberra`, `bray_curtis` |
| A49 | `activation_spectrum` | Activation Spectrum | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `angular`, `canberra`, `bray_curtis`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A50 | `activation_patterns` | Activation Patterns | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `multiscale_mmd`, `energy`, `angular`, `canberra`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `lbp_hamming_w1`, `gaussian_mmd`, `laplacian_mmd` |
| A51 | `input_sensitivity` | Input Sensitivity | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A52 | `spatial_gram` | Spatial Gram | `native default`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A53 | `pooling_response` | Pooling Response | `native default`, `angular`, `canberra`, `bray_curtis` |
| A54 | `spatial_frequency` | Spatial Frequency | `native default`, `angular`, `canberra`, `bray_curtis` |
| A55 | `cross_layer_similarity` | Cross Layer Similarity | `native default` |
| A56 | `model_data_decomposition` | Model Data Decomposition | `native default`, `angular`, `canberra`, `bray_curtis` |
| A57 | `raw_input` | Raw Input | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A58 | `conditional_raw_input` | Conditional Raw Input | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `conditional_energy`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A59 | `pca_residual` | Pca Residual | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A60 | `reference_knn` | Reference Knn | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A61 | `joint_mmd` | Joint Mmd | `native default`, `multiscale_mmd`, `conditional_mmd`, `angular`, `canberra`, `bray_curtis` |
| A62 | `loss_conditioned_gradient` | Loss Conditioned Gradient | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A63 | `paired_error_disagreement` | Paired Error Disagreement | `native default`, `angular`, `canberra`, `bray_curtis`, `jaccard`, `dice` |
| A64 | `bidirectional_transfer` | Bidirectional Transfer | `native default`, `angular`, `canberra`, `bray_curtis` |
| A65 | `calibration_errors` | Calibration Errors | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `profile_l1` |
| A66 | `gradient_loss_tail` | Gradient Loss Tail | `native default`, `angular`, `canberra`, `bray_curtis` |
| A67 | `model_fisher` | Model Fisher | `native default`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A68 | `raw_spatial` | Raw Spatial | `native default`, `angular`, `canberra`, `bray_curtis` |
| A69 | `robust_shape` | Robust Shape | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A70 | `energy_concentration` | Energy Concentration | `native default`, `angular`, `canberra`, `bray_curtis` |
| A71 | `neural_information` | Neural Information | `native default` |
| A72 | `hsic` | Hsic | `native default`, `angular`, `canberra`, `bray_curtis` |
| A73 | `distance_correlation` | Distance Correlation | `native default`, `angular`, `canberra`, `bray_curtis`, `distance_covariance_profile` |
| A74 | `copula` | Copula | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `multiscale_mmd`, `energy`, `density_power`, `pearson_chi2`, `neyman_chi2`, `copula_mmd`, `copula_w1`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `copula_w2`, `copula_sinkhorn`, `gaussian_mmd`, `laplacian_mmd`, `copula_tail_coexceedance` |
| A75 | `cross_cumulants` | Cross Cumulants | `native default` |
| A76 | `higher_information` | Higher Information | `native default` |
| A77 | `reference_density` | Reference Density | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A78 | `density_ratio` | Density Ratio | `native default` |
| A79 | `mixture_occupancy` | Mixture Occupancy | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `angular`, `canberra`, `aitchison`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A80 | `density_conditioned_loss` | Density Conditioned Loss | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `multiscale_mmd`, `energy`, `angular`, `canberra`, `bray_curtis`, `quantile_w1`, `quantile_w2`, `standardized_rms`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A81 | `output_covariance` | Output Covariance | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A82 | `boundary_sensitivity` | Boundary Sensitivity | `native default` |
| A83 | `internal_intervention` | Internal Intervention | `native default`, `angular`, `canberra`, `bray_curtis` |
| A84 | `hessian_spectrum` | Hessian Spectrum | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A85 | `jacobian_spectrum` | Jacobian Spectrum | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A86 | `gauss_newton` | Gauss Newton | `native default`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A87 | `neural_tangent` | Neural Tangent | `native default`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A88 | `natural_gradient` | Natural Gradient | `native default`, `angular`, `canberra`, `bray_curtis` |
| A89 | `learning_rate_response` | Learning Rate Response | `native default`, `angular`, `canberra`, `bray_curtis` |
| A90 | `neural_collapse` | Neural Collapse | `native default`, `angular`, `canberra`, `bray_curtis` |
| A91 | `precision_structure` | Precision Structure | `native default`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A92 | `activation_graph` | Activation Graph | `native default`, `graph_diffusion`, `graph_heat_trace` |
| A93 | `temporal_dependence` | Temporal Dependence | `native default`, `angular`, `canberra`, `bray_curtis`, `functional`, `dtw`, `frechet`, `sobolev_path` |
| A94 | `drift_path` | Drift Path | `native default`, `angular`, `canberra`, `bray_curtis` |
| A95 | `input_attribution` | Input Attribution | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `gaussian_ot`, `sinkhorn`, `multiscale_mmd`, `conditional_mmd`, `energy`, `mahalanobis`, `angular`, `canberra`, `bray_curtis`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `gaussian_kl`, `gaussian_jeffreys`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A96 | `weight_distribution` | Weight Distribution | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A97 | `weight_spectrum` | Weight Spectrum | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A98 | `filter_coherence` | Filter Coherence | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A99 | `reference_weight_displacement` | Reference Weight Displacement | `native default`, `canberra`, `bray_curtis` |
| A100 | `population_activity` | Population Activity | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A101 | `class_selectivity` | Class Selectivity | `native default`, `canberra`, `bray_curtis`, `rank_spearman` |
| A102 | `relu_hurdle` | Relu Hurdle | `native default`, `hellinger_kantorovich`, `unbalanced_w1`, `hurdle_quantile_w1`, `hurdle_quantile_w2` |
| A103 | `true_class_margin` | True Class Margin | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A104 | `directional_gradient_concentration` | Directional Gradient Concentration | `native default` |
| A105 | `gradient_noise_ratio` | Gradient Noise Ratio | `native default`, `canberra`, `bray_curtis` |
| A106 | `kernel_target_alignment` | Kernel Target Alignment | `native default` |
| A107 | `neighborhood_purity` | Neighborhood Purity | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A108 | `twonn_geometry` | Twonn Geometry | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A109 | `spatial_autocorrelation` | Spatial Autocorrelation | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A110 | `brightness_response` | Brightness Response | `native default`, `canberra`, `bray_curtis` |
| A111 | `anchor_forgetting_events` | Anchor Forgetting Events | `native default`, `canberra`, `bray_curtis` |
| A112 | `anchor_retention` | Anchor Retention | `native default`, `canberra`, `bray_curtis` |
| A113 | `virtual_plasticity_retention` | Virtual Plasticity Retention | `native default`, `canberra`, `bray_curtis` |
| A114 | `weight_rank_profile` | Weight Rank Profile | `native default`, `canberra`, `bray_curtis` |
| A115 | `activation_statistic_heterogeneity` | Activation Statistic Heterogeneity | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A116 | `activation_correlation_profile` | Activation Correlation Profile | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A117 | `representation_anisotropy` | Representation Anisotropy | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A118 | `selective_risk_profile` | Selective Risk Profile | `native default`, `canberra`, `bray_curtis` |
| A119 | `anchor_probabilistic_loss` | Anchor Probabilistic Loss | `native default`, `canberra`, `bray_curtis`, `rank_spearman` |
| A120 | `translation_response` | Translation Response | `native default`, `canberra`, `bray_curtis` |
| A121 | `frequency_response` | Frequency Response | `native default`, `canberra`, `bray_curtis` |
| A122 | `residual_branch_effect` | Residual Branch Effect | `native default`, `canberra`, `bray_curtis` |
| A123 | `joint_residual_interaction` | Joint Residual Interaction | `native default`, `canberra`, `bray_curtis` |
| A124 | `frozen_anchor_patch` | Frozen Anchor Patch | `native default`, `canberra`, `bray_curtis` |
| A125 | `completed_update_allocation` | Completed Update Allocation | `native default`, `canberra`, `bray_curtis` |
| A126 | `completed_update_turning` | Completed Update Turning | `native default` |
| A127 | `completed_update_function` | Completed Update Function | `native default`, `canberra`, `bray_curtis` |
| A128 | `reference_interpolation_barrier` | Reference Interpolation Barrier | `native default`, `profile_l1`, `profile_slope` |
| A129 | `effective_receptive_field` | Effective Receptive Field | `native default` |
| A130 | `occlusion_response` | Occlusion Response | `native default`, `canberra`, `bray_curtis` |
| A131 | `contrast_response` | Contrast Response | `native default`, `canberra`, `bray_curtis` |
| A132 | `blur_response` | Blur Response | `native default`, `canberra`, `bray_curtis` |
| A133 | `nonlinear_response_remainder` | Nonlinear Response Remainder | `native default`, `canberra`, `bray_curtis` |
| A134 | `anchor_margin_erosion` | Anchor Margin Erosion | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A135 | `anchor_learning_latency` | Anchor Learning Latency | `native default`, `canberra`, `bray_curtis` |
| A136 | `feature_rips_persistence` | Feature Rips Persistence | `native default`, `persistence_landscape`, `betti_curve`, `persistence_silhouette` |
| A137 | `feature_graph_signal_energy` | Feature Graph Signal Energy | `native default`, `graph_heat_trace` |
| A138 | `threeway_kernel_dependence` | Threeway Kernel Dependence | `native default`, `lancaster_profile_l2` |
| A139 | `conditional_coding_gain` | Conditional Coding Gain | `native default` |
| A140 | `uncertainty_adjusted_margin` | Uncertainty Adjusted Margin | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `standardized_rms`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A141 | `adaptive_brightness_acquisition` | Adaptive Brightness Acquisition | `native default`, `canberra`, `bray_curtis` |
| A142 | `anchor_procrustes_geometry` | Anchor Procrustes Geometry | `native default`, `orthogonal_procrustes` |
| A143 | `spatial_variogram_profile` | Spatial Variogram Profile | `native default`, `canberra`, `bray_curtis` |
| A144 | `feature_split_half_reliability` | Feature Split Half Reliability | `native default` |
| A145 | `replay_aware_virtual_utility` | Replay Aware Virtual Utility | `native default` |
| A146 | `backbone_head_plasticity` | Backbone Head Plasticity | `native default` |
| A147 | `batchnorm_state_substitution` | Batchnorm State Substitution | `native default` |
| A148 | `conv_bn_folded_drift` | Conv Bn Folded Drift | `native default` |
| A149 | `restricted_model_stitching` | Restricted Model Stitching | `native default` |
| A150 | `persistent_example_difficulty` | Persistent Example Difficulty | `native default`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile` |
| A151 | `temporal_activation_turnover` | Temporal Activation Turnover | `native default` |
| A152 | `feature_equivariance` | Feature Equivariance | `native default` |
| A153 | `activation_region_crossing` | Activation Region Crossing | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A154 | `intervention_dose_response` | Intervention Dose Response | `native default`, `profile_l1`, `profile_slope` |
| A155 | `attribution_faithfulness` | Attribution Faithfulness | `native default`, `profile_l1`, `profile_slope` |
| A156 | `functional_low_rank_sensitivity` | Functional Low Rank Sensitivity | `native default`, `profile_l1`, `profile_slope` |
| A157 | `batch_order_sensitivity` | Batch Order Sensitivity | `native default` |
| A158 | `historical_update_influence` | Historical Update Influence | `native default` |
| A159 | `class_adjusted_covariance` | Class Adjusted Covariance | `native default`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A160 | `robust_projection_outlyingness` | Robust Projection Outlyingness | `native default` |
| A161 | `spatial_occlusion_interaction` | Spatial Occlusion Interaction | `native default` |
| A162 | `backbone_classifier_compatibility` | Backbone Classifier Compatibility | `native default` |
| A163 | `last_download_interpolation` | Last Download Interpolation | `native default`, `profile_l1`, `profile_slope` |
| A164 | `composition_conditional_loss` | Composition Conditional Loss | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `standardized_rms`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `profile_l1`, `robust_standardized_rms` |
| A165 | `gradient_drift_factorization` | Gradient Drift Factorization | `native default`, `angular`, `profile_l1` |
| A166 | `reference_conditioned_residual` | Reference Conditioned Residual | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A167 | `standardized_predictive_residual` | Standardized Predictive Residual | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A168 | `class_prior_adjusted_prediction` | Class Prior Adjusted Prediction | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `profile_l1` |
| A169 | `uniform_target_gradient` | Uniform Target Gradient | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A170 | `entropy_gradient` | Entropy Gradient | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A171 | `teacher_disagreement_gradient` | Teacher Disagreement Gradient | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A172 | `augmentation_consistency_gradient` | Augmentation Consistency Gradient | `native default`, `gaussian_ot`, `mahalanobis`, `angular`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `standardized_max`, `standardized_rms`, `shrinkage_bures`, `shrinkage_mahalanobis`, `directed_logdet`, `von_neumann`, `gaussian_kl`, `gaussian_jeffreys` |
| A173 | `local_binary_texture` | Local Binary Texture | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `multiscale_mmd`, `energy`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `lbp_hamming_w1`, `gaussian_mmd`, `laplacian_mmd` |
| A174 | `graylevel_cooccurrence` | Graylevel Cooccurrence | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `multiscale_mmd`, `energy`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `glcm_w1`, `glcm_w2`, `gaussian_mmd`, `laplacian_mmd` |
| A175 | `edge_orientation` | Edge Orientation | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `multiscale_mmd`, `energy`, `kuiper`, `density_power`, `pearson_chi2`, `neyman_chi2`, `circular_w1`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `circular_w2`, `gaussian_mmd`, `laplacian_mmd` |
| A176 | `activation_pattern_rarity` | Activation Pattern Rarity | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `multiscale_mmd`, `energy`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `lbp_hamming_w1`, `gaussian_mmd`, `laplacian_mmd` |
| A177 | `reference_channel_exceedance` | Reference Channel Exceedance | `native default`, `higher_criticism`, `berk_jones` |
| A178 | `sparse_neuron_drift` | Sparse Neuron Drift | `native default`, `higher_criticism`, `berk_jones` |
| A179 | `cross_layer_drift_amplification` | Cross Layer Drift Amplification | `native default`, `profile_l1` |
| A180 | `neighborhood_hubness` | Neighborhood Hubness | `native default` |
| A181 | `reference_pit` | Reference Pit | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A182 | `reference_surprisal` | Reference Surprisal | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A183 | `density_ratio_ess` | Density Ratio Ess | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd`, `profile_l1`, `profile_slope` |
| A184 | `reference_stein_features` | Reference Stein Features | `native default`, `angular`, `profile_l1` |
| A185 | `conditional_quantile_residual` | Conditional Quantile Residual | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A186 | `directional_reference_coverage` | Directional Reference Coverage | `native default`, `profile_l1`, `profile_slope` |
| A187 | `reference_normalized_fusion` | Reference Normalized Fusion | `native default` |
| A188 | `conditional_neural_dependence` | Conditional Neural Dependence | `native default`, `conditional_distance_covariance` |
| A189 | `nonlinear_predictive_moments` | Nonlinear Predictive Moments | `native default`, `profile_l1` |
| A190 | `curvature_adjusted_task_influence` | Curvature Adjusted Task Influence | `native default` |
| A191 | `task_gradient_subspace_interference` | Task Gradient Subspace Interference | `native default`, `principal_angles`, `chordal` |
| A192 | `feature_task_specialization` | Feature Task Specialization | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A193 | `feature_birth_death` | Feature Birth Death | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A194 | `subnetwork_sufficiency_frontier` | Subnetwork Sufficiency Frontier | `native default`, `profile_l1`, `profile_slope` |
| A195 | `sparse_reference_dictionary` | Sparse Reference Dictionary | `native default`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile` |
| A196 | `conditional_residual_utilization` | Conditional Residual Utilization | `native default`, `profile_l1` |
| A197 | `reference_kernel_stein` | Reference Kernel Stein | `native default` |
| A198 | `conformal_set_behavior` | Conformal Set Behavior | `native default`, `profile_l1`, `profile_slope` |
| A199 | `characteristic_function_features` | Characteristic Function Features | `native default`, `characteristic_l2`, `characteristic_weighted_l2` |
| A200 | `regional_channel_covariance` | Regional Channel Covariance | `native default`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A201 | `haar_multiscale_energy` | Haar Multiscale Energy | `native default`, `itakura_saito` |
| A202 | `orientation_frequency_response` | Orientation Frequency Response | `native default`, `profile_l1`, `frequency_weighted_l1` |
| A203 | `downsampling_phase_sensitivity` | Downsampling Phase Sensitivity | `native default`, `profile_l1`, `phase_contrast` |
| A204 | `cross_stage_gain_curvature` | Cross Stage Gain Curvature | `native default`, `profile_l1` |
| A205 | `fake_quantization_response` | Fake Quantization Response | `native default`, `profile_l1`, `profile_slope` |
| A206 | `reference_persistence_bottleneck` | Reference Persistence Bottleneck | `native default` |
| A207 | `reference_persistence_w1` | Reference Persistence W1 | `native default` |
| A208 | `reference_persistence_w2` | Reference Persistence W2 | `native default` |
| A209 | `reference_mst_crossmatch` | Reference Mst Crossmatch | `native default`, `exact_crossmatch`, `generalized_graph_edge_count` |
| A210 | `reference_knn_crossmatch` | Reference Knn Crossmatch | `native default`, `generalized_graph_edge_count` |
| A211 | `gauge_canonicalized_drift` | Gauge Canonicalized Drift | `native default` |
| A212 | `singular_vector_leverage` | Singular Vector Leverage | `native default`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile` |
| A213 | `weight_orthogonality_defect` | Weight Orthogonality Defect | `native default` |
| A214 | `layer_jacobian_transport` | Layer Jacobian Transport | `native default`, `profile_l1` |
| A215 | `restricted_dynamical_isometry` | Restricted Dynamical Isometry | `native default`, `profile_l1` |
| A216 | `head_parameter_sharpness` | Head Parameter Sharpness | `native default` |
| A217 | `searched_decision_boundary` | Searched Decision Boundary | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `profile_l1`, `profile_slope` |
| A218 | `downstream_compensation` | Downstream Compensation | `native default`, `compensation_profile` |
| A219 | `pathway_restoration` | Pathway Restoration | `native default`, `profile_l1` |
| A220 | `stimulus_noise_correlation` | Stimulus Noise Correlation | `native default`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A221 | `discrete_pid_imin` | Discrete Pid Imin | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A222 | `local_tangent_geometry` | Local Tangent Geometry | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A223 | `geodesic_distortion` | Geodesic Distortion | `native default` |
| A224 | `activation_effective_resistance` | Activation Effective Resistance | `native default`, `resistance_matrix` |
| A225 | `conditional_domain_classifier` | Conditional Domain Classifier | `native default` |
| A226 | `weight_sign_magnitude_coupling` | Weight Sign Magnitude Coupling | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A227 | `rate_matched_synchrony` | Rate Matched Synchrony | `native default`, `profile_l1` |
| A228 | `reference_partial_transport` | Reference Partial Transport | `native default`, `profile_l1`, `profile_slope` |
| A229 | `reference_gromov_wasserstein` | Reference Gromov Wasserstein | `native default` |
| A230 | `median_of_means_location` | Median Of Means Location | `native default`, `robust_standardized_rms`, `robust_standardized_max` |
| A231 | `huber_reference_location` | Huber Reference Location | `native default`, `robust_standardized_rms`, `robust_standardized_max` |
| A232 | `adaptive_covariance_shrinkage` | Adaptive Covariance Shrinkage | `native default`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `directed_logdet`, `von_neumann` |
| A233 | `conditional_permutation_dependence` | Conditional Permutation Dependence | `native default` |
| A234 | `heldout_projection_drift` | Heldout Projection Drift | `native default`, `robust_standardized_rms` |
| A235 | `bootstrap_descriptor_uncertainty` | Bootstrap Descriptor Uncertainty | `native default`, `uncertainty_lcb` |
| A236 | `temporal_extreme_clustering` | Temporal Extreme Clustering | `native default` |
| A237 | `heldout_regularized_cca` | Heldout Regularized Cca | `native default`, `cca_profile_l2` |
| A238 | `conditional_residual_dependence` | Conditional Residual Dependence | `native default` |
| A239 | `persistence_image_profile` | Persistence Image Profile | `native default`, `persistence_image_l1`, `persistence_image_l2` |
| A240 | `feature_lineage` | Feature Lineage | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A241 | `feature_differentiation` | Feature Differentiation | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `ks`, `cvm`, `anderson_darling`, `w1`, `w2`, `sinkhorn`, `multiscale_mmd`, `energy`, `quantile_w1`, `quantile_w2`, `upper_tail_quantile`, `lower_tail_quantile`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya`, `ball_divergence`, `gaussian_mmd`, `laplacian_mmd` |
| A242 | `module_formation_stability` | Module Formation Stability | `native default`, `profile_l1` |
| A243 | `task_interference_matrix` | Task Interference Matrix | `native default`, `profile_l1` |
| A244 | `backbone_curvature_influence` | Backbone Curvature Influence | `native default` |
| A245 | `checkpoint_tracin` | Checkpoint Tracin | `native default` |
| A246 | `feature_necessity_frontier` | Feature Necessity Frontier | `native default`, `profile_l1`, `profile_slope` |
| A247 | `circuit_transferability` | Circuit Transferability | `native default`, `profile_l1` |
| A248 | `kronecker_separability` | Kronecker Separability | `native default` |
| A249 | `backbone_curvature_alignment` | Backbone Curvature Alignment | `native default` |
| A250 | `empirical_model_fisher_gap` | Empirical Model Fisher Gap | `native default`, `bures`, `log_euclidean`, `affine_invariant`, `logdet`, `shrinkage_bures`, `directed_logdet`, `von_neumann` |
| A251 | `confusion_label_shift` | Confusion Label Shift | `native default`, `kl`, `reverse_kl`, `jeffreys`, `js`, `tv`, `hellinger`, `triangular`, `renyi`, `aitchison`, `density_power`, `pearson_chi2`, `neyman_chi2`, `chernoff`, `jensen_renyi`, `bhattacharyya` |
| A252 | `calibration_slope_intercept` | Calibration Slope Intercept | `native default`, `profile_l1`, `profile_slope` |
| A253 | `conditional_conformal_coverage` | Conditional Conformal Coverage | `native default`, `profile_l1`, `profile_slope` |
| A254 | `conditional_activation_gradient_information` | Conditional Activation Gradient Information | `native default` |
| A255 | `label_availability_monitor` | Label Availability Monitor | `native default` |
| A256 | `multiscale_observation_monitor` | Multiscale Observation Monitor | `native default` |
| A257 | `diagnostic_escalation` | Diagnostic Escalation | `native default` |

## All registered comparison operators

There are **106 distinct operator names**. The operator menu includes divergence measures, distances, transport/kernel discrepancies, test statistics, geometry measures, and other comparison operators; these categories are not interchangeable.

| Operator key | Display name |
|---|---|
| `kl` | Kl |
| `reverse_kl` | Reverse Kl |
| `jeffreys` | Jeffreys |
| `js` | Js |
| `tv` | Tv |
| `hellinger` | Hellinger |
| `triangular` | Triangular |
| `renyi` | Renyi |
| `ks` | Ks |
| `cvm` | Cvm |
| `anderson_darling` | Anderson Darling |
| `w1` | W1 |
| `w2` | W2 |
| `sliced_wasserstein` | Sliced Wasserstein |
| `gaussian_ot` | Gaussian Ot |
| `sinkhorn` | Sinkhorn |
| `multiscale_mmd` | Multiscale Mmd |
| `conditional_mmd` | Conditional Mmd |
| `energy` | Energy |
| `mahalanobis` | Mahalanobis |
| `angular` | Angular |
| `canberra` | Canberra |
| `bray_curtis` | Bray Curtis |
| `bures` | Bures |
| `log_euclidean` | Log Euclidean |
| `affine_invariant` | Affine Invariant |
| `logdet` | Logdet |
| `principal_angles` | Principal Angles |
| `chordal` | Chordal |
| `jaccard` | Jaccard |
| `dice` | Dice |
| `functional` | Functional |
| `dtw` | Dtw |
| `frechet` | Frechet |
| `aitchison` | Aitchison |
| `quantile_w1` | Quantile W1 |
| `quantile_w2` | Quantile W2 |
| `rank_spearman` | Rank Spearman |
| `standardized_max` | Standardized Max |
| `standardized_rms` | Standardized Rms |
| `shrinkage_bures` | Shrinkage Bures |
| `shrinkage_mahalanobis` | Shrinkage Mahalanobis |
| `upper_tail_quantile` | Upper Tail Quantile |
| `lower_tail_quantile` | Lower Tail Quantile |
| `max_sliced_wasserstein` | Max Sliced Wasserstein |
| `kuiper` | Kuiper |
| `density_power` | Density Power |
| `pearson_chi2` | Pearson Chi2 |
| `derivative_functional` | Derivative Functional |
| `directed_logdet` | Directed Logdet |
| `von_neumann` | Von Neumann |
| `neyman_chi2` | Neyman Chi2 |
| `circular_w1` | Circular W1 |
| `characteristic_l2` | Characteristic L2 |
| `itakura_saito` | Itakura Saito |
| `persistence_landscape` | Persistence Landscape |
| `betti_curve` | Betti Curve |
| `graph_diffusion` | Graph Diffusion |
| `graph_heat_trace` | Graph Heat Trace |
| `copula_mmd` | Copula Mmd |
| `copula_w1` | Copula W1 |
| `sobolev_path` | Sobolev Path |
| `conditional_energy` | Conditional Energy |
| `hellinger_kantorovich` | Hellinger Kantorovich |
| `unbalanced_w1` | Unbalanced W1 |
| `persistence_silhouette` | Persistence Silhouette |
| `orthogonal_procrustes` | Orthogonal Procrustes |
| `resistance_matrix` | Resistance Matrix |
| `uncertainty_lcb` | Uncertainty Lcb |
| `chernoff` | Chernoff |
| `jensen_renyi` | Jensen Renyi |
| `bhattacharyya` | Bhattacharyya |
| `gaussian_kl` | Gaussian Kl |
| `gaussian_jeffreys` | Gaussian Jeffreys |
| `ball_divergence` | Ball Divergence |
| `hurdle_quantile_w1` | Hurdle Quantile W1 |
| `hurdle_quantile_w2` | Hurdle Quantile W2 |
| `characteristic_weighted_l2` | Characteristic Weighted L2 |
| `persistence_image_l1` | Persistence Image L1 |
| `persistence_image_l2` | Persistence Image L2 |
| `sliced_wasserstein2` | Sliced Wasserstein2 |
| `max_sliced_wasserstein2` | Max Sliced Wasserstein2 |
| `circular_w2` | Circular W2 |
| `copula_w2` | Copula W2 |
| `copula_sinkhorn` | Copula Sinkhorn |
| `glcm_w1` | Glcm W1 |
| `glcm_w2` | Glcm W2 |
| `lbp_hamming_w1` | Lbp Hamming W1 |
| `lancaster_profile_l2` | Lancaster Profile L2 |
| `exact_crossmatch` | Exact Crossmatch |
| `generalized_graph_edge_count` | Generalized Graph Edge Count |
| `compensation_profile` | Compensation Profile |
| `cca_profile_l2` | Cca Profile L2 |
| `gaussian_mmd` | Gaussian Mmd |
| `laplacian_mmd` | Laplacian Mmd |
| `copula_tail_coexceedance` | Copula Tail Coexceedance |
| `distance_covariance_profile` | Distance Covariance Profile |
| `conditional_distance_covariance` | Conditional Distance Covariance |
| `higher_criticism` | Higher Criticism |
| `berk_jones` | Berk Jones |
| `profile_l1` | Profile L1 |
| `profile_slope` | Profile Slope |
| `frequency_weighted_l1` | Frequency Weighted L1 |
| `phase_contrast` | Phase Contrast |
| `robust_standardized_rms` | Robust Standardized Rms |
| `robust_standardized_max` | Robust Standardized Max |

## Registry counts

- Signal families: **257**.
- Distinct comparison operators: **106** (`default` is a separate native-default choice, not one of these operators).
- Compatible signal/operator pairings including each signal's native default: **2638**.
- Non-default compatible pairings: **2381**.
- Three primary reference modes crossed with the pairings: **7914** base selectors.
- Additional methodology screen variants: **185530**.
- Narrow comparison screen: **193446** planned trajectories.
- Exhaustive setting/seed/budget plan: **26591400** planned training trajectories.

The trajectory counts describe generated plans, not proof that jobs were launched or completed. The signal/operator compatibility table is authoritative; the experiment is not a blind Cartesian product of every signal with every operator.

Archived experiment folders use the same canonical experiment IDs. The result
folder mapping is in `CANONICAL_RUN_NAME_MAP.jsonl`; archived mirror and
server-sync paths are mapped in `CANONICAL_ARCHIVE_PATH_MAP.jsonl`. Old paths
remain as symlink aliases, and raw run configurations retain their original
`sync_output` values as provenance.
