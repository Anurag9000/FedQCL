# Statistical audit v2 — A01–A95

Read against the 42-page distribution-shift report and previous 401-entry coverage register. This is an implementation specification, not a claim of experimental efficacy or complete mathematical observability.

## Inventory

95 independent primary families; 285 selectors (M1/M2/M3) + one shared random and one shared full-participation baseline = 287 screening trajectories. Compact: 360 + 22 scale = 382 trajectories, 438 jobs. Exhaustive: 665 selectors across seven mechanisms, 957960 planned trajectories, 958105 jobs. Legacy extended: 8718 training jobs (including 18 optional coalition-gradient ablations); utility-OFF generators use the expanded inventory while the learned utility/RMP objectives retain their own definitions. The exhaustive generator is opt-in and is not a completed run ledger.

- A56: model_data_decomposition
- A57: raw_input
- A58: conditional_raw_input
- A59: pca_residual
- A60: reference_knn
- A61: joint_mmd
- A62: loss_conditioned_gradient
- A63: paired_error_disagreement
- A64: bidirectional_transfer
- A65: calibration_errors
- A66: gradient_loss_tail
- A67: model_fisher
- A68: raw_spatial
- A69: robust_shape
- A70: energy_concentration
- A71: neural_information
- A72: hsic
- A73: distance_correlation
- A74: copula
- A75: cross_cumulants
- A76: higher_information
- A77: reference_density
- A78: density_ratio
- A79: mixture_occupancy
- A80: density_conditioned_loss
- A81: output_covariance
- A82: boundary_sensitivity
- A83: internal_intervention
- A84: hessian_spectrum
- A85: jacobian_spectrum
- A86: gauss_newton
- A87: neural_tangent
- A88: natural_gradient
- A89: learning_rate_response
- A90: neural_collapse
- A91: precision_structure
- A92: activation_graph
- A93: temporal_dependence
- A94: drift_path
- A95: input_attribution

## Corrected estimator contracts

- A10/A12/A16/A35 use first and raw second moments. Weighted pooling reconstructs population covariance, including between-client differences. Nonlinear summaries (quantiles, eigenspaces, density descriptors) are descriptor centroids, not exact pooled distributions. Covariance comparison uses mean and reconstructed covariance distances.
- A15 is empirical observed-label gradient second moment (legacy signal key fisher_structure); A67 is the exact expectation over predicted labels for a projected linear-head parameter space. A88 uses a damped solve in that same space. Do not describe either as dense full-network Fisher.
- A10/A15/A40/A47/A48 use up to 32 fixed coordinates per active parameter tensor, including BN and task head, with at most eight observations per task. A48 uses normalized Hoyer sparsity. A49 zero spectrum has zero effective rank. A54 uses conjugate-frequency multiplicity for real FFT energy and finite-difference Haar-like features, not a full wavelet transform.
- A17 uses unit directions and a five-quantile grid, not exact continuous OT. A23 uses within-client gradient cancellation; zero gradient evidence does not imply maximal conflict. Optional exact fixed-count M3 A08 gradient_match and gradient_cancellation_match objectives match population gradient mean and, for the second objective, cancellation. Neither overrides the default facility objective.
- A56 compares current native versus frozen bootstrap models on current private versus fixed public reference data (synthetic common fallback only when no public manifest exists). It is a four-cell decomposition relative to that reference, not a pure causal claim or necessarily a client's previous private window. A59/A60/A77–80 use frozen reference embeddings. A63 compares correctness on aligned public anchors. Model drift is intentionally included in other native descriptors.
- A61 uses a finite joint random-feature kernel mean; A71/A76 use fixed binary discretization; A72 uses biased RBF HSIC; A73 uses biased distance correlation; A74 uses a 4-bin rank copula; A75 uses central mixed moments and fourth-order cumulant. These finite summaries do not characterize arbitrary joint laws.
- A78 fits a small ridge domain classifier with disjoint held-out rows; its logits are approximate equal-prior domain log odds, not a proven calibrated density ratio. A79 uses common class prototypes rather than unsupervised mixture fitting. A65 emits global and class-conditional reliability-bin mass/confidence/correctness, Brier, CE and error.
- A82 local margin/gradient norm is a boundary-distance proxy. A83 masks fixed channels in five normalization stages, not exhaustive neural causal interventions. A84 full-active-network Hessian-vector directional moments and two-step Lanczos Ritz values are approximate, not complete eigenspectra. A85 input-logit Jacobian singular summaries use two examples. A86 GGN and A87 NTK use fixed sampled coordinates in all active parameter tensors. A95 four-point integrated gradient quadrature uses a zero-input baseline. A93/A94 have short causal history and are not calibrated alarms.
- Probe sizes, reference coordinates, exact layouts and report version identifiers are recorded; missing blocks are explicit. For new audit signals sample_count counts distinct evidence groups rather than repeated descriptor blocks. Support is not an IID effective sample size. Native gradient coordinates have model-state confounding; do not compare their scores as pure source drift.
- M1 compares last completed evidence; M2 uses delivered aggregate reference; M3 transmits one report per available client and caches pairwise comparisons. Missing telemetry cannot enter a central hybrid's future local reference. All seven mechanism paths are covered by expanded-report tests, binary serialization and missing-report checks. CI status must be verified separately.
- Shared controls are one random and one full per fixed screening setting, not repeated for each method. Threshold-specific realized-count and byte controls remain separate where schedules differ. Historical results are not rewritten.

## Remaining limits

Alternative divergences, formal sequential testing/e-processes, estimator confidence intervals, full tensor topology, higher-order exhaustive variants, and additional architecture families are not included in the 95-family matrix. Test all new paths and compare utility, probe overhead and false alarms at matched budgets; no finite family list covers all possible statistical compositions. Full campaign execution and independent numerical validation of every estimator are not asserted here.
