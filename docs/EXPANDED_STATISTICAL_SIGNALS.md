> **Superseded inventory:** A01–A95 and the corrected estimator contracts are documented in [STATISTICAL_AUDIT_V2.md](STATISTICAL_AUDIT_V2.md). The earlier counts and estimator descriptions below refer to previous revisions.

# Expanded statistical selection (A09–A33)

All 25 proposed Tier S/A families are added to the original A01–A08 registry. They are bounded pre-training descriptors, with explicit task/class support, full-precision reports and the existing M1/M2/M3 selection protocol. M3 sends one report per available client. Historical artifacts retain their source commit.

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

Implementation scope: fixed projections (16 dimensions or smaller), native projected linear-head gradients, frozen bootstrap feature encoder, finite virtual SGD step on a disjoint current probe, shared public anchors, task-wise support. M2 pools descriptor centroids; nonlinear descriptors are not claimed to be exact pooled-population statistics. A17 uses a finite projection/quantile descriptor; A18 is fixed-bin projected support occupancy; A28 uses linear centered Gram similarity plus CCA/SVCCA/PWCCA relative to a paired common anchor; A31 uses the first residual block. The descriptors are bounded approximations, not exhaustive variants of each statistical family. No raw samples are sent. Signal extraction cost is logged. No experimental superiority is claimed.

## Active campaign inventory

Compact: 99 M1–M3 selectors + 3 baseline screening runs; 176 primary and 22 scale training trajectories after validation-only shortlisting (198 total). Exhaustive: 33 families × 7 mechanisms (M1, M2, M3, M12, M13, M23, M123), 24 settings, 3 seeds, four fixed budgets and four thresholds with matched controls; 333288 training trajectories, 333433 total jobs. Legacy extended suite: 1575 extra new-family runs across three regimes, three seeds and seven mechanisms. Utility suite: additional fixed statistical OFF comparisons; utility objectives remain separate. Conventional non-selective Task-IL baselines and historical receipts are unchanged. Large exhaustive ledger generation may require substantial RAM and disk.
