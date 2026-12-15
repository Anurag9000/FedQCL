# ResNet-18 / CIFAR-100 research expansion — tranche 1

This opt-in comparison campaign retains the existing vanilla SGD + ER, task heads,
full-state FedAvg, controlled stream, validation/test isolation and M1/M2/M3
mechanisms. Historical compact and extended suites keep their original definitions.

## Source and scope

Derived from *Quantitative Analysis of Neural Networks* (chapters 1–4, 7–9,
12–14, 20–21, 24, 33, 36, 42, 52, 65, 70–71, 76, 88).
Stable IDs A96–A113 are implemented in research_registry.py and research_signals.py.
This is a first tranche, not an implementation of every proposed research method.

- A96 weight_distribution: Signed weights of a deterministic bounded per-tensor sample (chapters 01;12).
- A97 weight_spectrum: Singular spectrum of a fixed sampled filter-row matrix, normalized by sqrt(input dimension) (chapters 02;12).
- A98 filter_coherence: Off-diagonal signed cosine similarities of sampled convolution filters (chapters 12).
- A99 reference_weight_displacement: Magnitude and direction of displacement from the frozen post-bootstrap reference (chapters 12;21).
- A100 population_activity: Per-image fraction of positive final-stage channels (chapters 03;20).
- A101 class_selectivity: Class-conditioned channel response relative to other observed classes (chapters 13;33).
- A102 relu_hurdle: Exact zero fraction and conditional positive activation distribution (chapters 03;52;76).
- A103 true_class_margin: True-class logit minus strongest competing logit (chapters 08;17).
- A104 directional_gradient_concentration: Equal-weight normalized projected-head-gradient resultant (chapters 04;71).
- A105 gradient_noise_ratio: Projected-head-gradient noise-to-signal ratio and both energy components (chapters 04;70).
- A106 kernel_target_alignment: Centered feature Gram alignment with one-hot label Gram (chapters 07;24).
- A107 neighborhood_purity: Leave-one-out nearest-neighbor label agreement per image (chapters 07;65).
- A108 twonn_geometry: Local TwoNN log-radius ratio distribution; reciprocal pooled mean is a separate estimator (chapters 07;88).
- A109 spatial_autocorrelation: Per-image stage-1 Moran I under a four-neighbor spatial graph (chapters 36;65).
- A110 brightness_response: Paired loss and probability-displacement curves under bounded additive brightness perturbations (chapters 36;42).
- A111 anchor_forgetting_events: Cumulative correct-to-incorrect transitions on fixed labelled public probes (chapters 09;14;33).
- A112 anchor_retention: Current accuracy, best prior accuracy, and observed forgetting gap on fixed public probes (chapters 09;33).
- A113 virtual_plasticity_retention: Disjoint current-data virtual SGD step and current/historical loss changes (chapters 33;64).

### Comparison and pooling

One histogram block per scalar observation distribution; the default is TV.
Alternative binned ordered distances retain the existing signed-log fixed bin
definition. Aitchison uses fixed additive smoothing only for A21's categorical
conditional distributions. M2 pools probability mass by support; vector summaries
are descriptor centroids, not exact pooled nonlinear estimators. The hurdle
representation keeps zero mass and nonzero distribution separately. Missing
evidence remains explicitly unsupported. Parameter spectra are spectra of fixed
sampled filter-row matrices, not exact full convolution operator spectra.
TwoNN reports valid log-radius ratios rather than asserting a local pointwise
dimension estimate. Class selectivity uses balanced between/within class variance
for classes with at least two observations. Public anchor forgetting requires
consecutive rounds and ignores unobserved transitions. Public probes are not
test or counterfactual validation samples. Brightness perturbations are defined
in normalized input coordinates, not claimed physical luminance.

## Inventory

113 families, 950 pairs, 2852 fixed-budget screening training jobs (including 2 controls).
Net +411 versus the pruned baseline. Historical compact
and extended inventories are unchanged; comparison_exhaustive uses the same typed
matrix. Generate via python scripts/build_job_ledger.py --suite comparisons.
Tests cover inventory, mathematical fixtures, actual extractor reports, comparison
compatibility, pooling and unchanged live model state. Real CIFAR-100 campaign
outcomes and estimator reliability still require execution.

## Deferred

Sequential decision policies, new coalition objectives, causal interventions,
predictive model extensions, compression and statistical validation campaigns
require separate implementation and calibration. No placeholder selectors or
unimplemented IDs are admitted to this matrix.
