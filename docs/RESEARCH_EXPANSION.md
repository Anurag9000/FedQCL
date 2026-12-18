# ResNet-18 / CIFAR-100 research expansion — tranches 1–13

This opt-in comparison campaign retains the existing vanilla SGD + ER, task heads,
full-state FedAvg, controlled stream, validation/test isolation and M1/M2/M3
mechanisms. Historical compact and extended suites keep their original definitions.

**Naming note:** A/M codes used throughout this historical expansion are legacy
aliases. Current selector names and generated job IDs separate the measured
signal, descriptor mode, reference mode, comparison operator, and methodology
variant. See [the complete signal/comparison catalog](SIGNAL_COMPARISON_CATALOG.md).

## Source and scope

Derived from *Quantitative Analysis of Neural Networks* (chapters 1–4, 7–9,
12–14, 20–21, 24, 33, 36, 42, 52, 65, 70–71, 76, 88).
Stable IDs A96–A187 are implemented in research_registry.py and research_signals.py.
This implements thirteen tranches. The comparison campaign adds 1,197 training configurations, and the separate utility campaign adds 24 fitted-selector configurations relative to the pruned baseline. Qualification, calibration on real training trajectories, and broader advanced candidates remain subject to actual execution.

- A96 weight_distribution: Fan-in scaled signed weights of a deterministic bounded per-tensor sample (chapters 01;12).
- A97 weight_spectrum: Singular spectrum of a fixed sampled filter-row matrix (chapters 02;12).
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

- A114 weight_rank_profile: Stable and entropy ranks and normalized spectral magnitude of bounded filter-row matrices (chapters 02;12).
- A115 activation_statistic_heterogeneity: Distributions of per-channel activation means and variances across channels (chapters 109.01–109.02).
- A116 activation_correlation_profile: Signed off-diagonal correlation distribution of nonconstant selected feature channels (chapters 109.04;65).
- A117 representation_anisotropy: Pairwise cosine similarity distribution of nonzero image embeddings (chapters 07;71).
- A118 selective_risk_profile: Error rate at prespecified confidence-ranked coverage fractions (chapters 08;68).
- A119 anchor_probabilistic_loss: Aligned per-image true-label negative log likelihood on reserved public probes (chapters 59;68).
- A120 translation_response: Paired prediction and loss responses to one-, two- and four-pixel shifts (chapters 36;42).
- A121 frequency_response: Paired loss and prediction responses to low/high spatial frequency attenuation (chapters 36;42;94).
- A122 residual_branch_effect: Signed loss and prediction changes under individual residual-branch removal (chapters 26;32;36).
- A123 joint_residual_interaction: Factorial loss interaction of stage-2 and stage-3 final residual branches (chapters 26;32).
- A124 frozen_anchor_patch: Paired stage-2 activation replacement using the frozen bootstrap model on the same images (chapters 26;29).

- A125 completed_update_allocation: Actual completed local update energy allocation and relative stage displacement (chapters 04;15;21).
- A126 completed_update_turning: Angle and magnitude change between consecutive completed local updates in shared sketch coordinates (chapters 15;21).
- A127 completed_update_function: Actual before/after public-anchor prediction change, loss improvement, and parameter-normalized efficiency (chapters 15;33).
- A128 reference_interpolation_barrier: Loss barrier along interpolation between frozen bootstrap and local model states (chapters 05;12;34).
- A129 effective_receptive_field: Spatial second moments and anisotropy of input-gradient energy for a selected stage-center response (chapters 36;42).
- A130 occlusion_response: Paired functional responses to fixed central image masks of different sizes (chapters 25;36;42).
- A131 contrast_response: Paired functional responses to fixed contrast changes (chapters 36;42).
- A132 blur_response: Paired functional responses to fixed spatial smoothing kernels (chapters 36;42).
- A133 nonlinear_response_remainder: Finite-difference local linear prediction residual for a fixed brightness perturbation (chapters 05;16).
- A134 anchor_margin_erosion: Observed per-anchor historical peak minus current true-label margin (chapters 09;14;33).
- A135 anchor_learning_latency: Observed first-correct and sustained-correct acquisition latency with explicit unlearned fraction (chapters 09;14;33).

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

187 families, 1166 pairs, 3945 fixed-budget screening training jobs (including 2 controls).
Net +1197 versus the pruned baseline. Historical compact
and extended inventories are unchanged; comparison_exhaustive uses the same typed
matrix. Generate via python scripts/build_job_ledger.py --suite comparisons.
Tests cover inventory, mathematical fixtures, actual extractor reports, comparison
compatibility, pooling and unchanged live model state. Real CIFAR-100 campaign
outcomes and estimator reliability still require execution.

## Deferred

Additional calibrated sequential tests, broader coalition utility objectives,
predictive model extensions, compression and statistical validation campaigns
require separate implementation and calibration. No placeholder selectors or
unimplemented IDs are admitted to this matrix.

Tranche 2 adds fixed domain-specific histogram scaling, 21-point quantile grids with trapezoidal W1/W2 quadrature, and tied-rank Spearman on aligned vectors. Parameter histogram weights are fan-in scaled; spectra use singular values of sampled rows (no extra fan-in division). Quantile pooling is an aligned descriptor centroid. Residual interventions and frozen-anchor patching are pre-admission, on local observation samples only, never on held-out test data.

## Tranche 3: decision methodologies

64 additional S14 seed-42 k=3 configurations, separate from signal/comparator Cartesian pairs. EWMA, one-sided descriptive CUSUM and positive score velocity on M1/M2; exact minimax omission and squared omission (RMS ranking) on M3. Eight prespecified complementary signal families. Filters reset on task boundaries, gaps, unavailable evidence and M1 reference changes. CUSUM baseline .1 and allowance .05 are predeclared descriptive design constants, not calibrated false-alarm guarantees. M2 monitors scores relative to the changing accepted report bank. Raw and filtered scores are logged and offline decision audit recomputes causal state. The minimax and RMS policies preserve mandatory client constraints and unknown-evidence priority; only fixed-count central exact M3 is allowed. Exhaustive threshold campaigns do not automatically cross these decision objectives.

## Artifact validation

The run validator resolves every generated selector (including D/U policies), checks flags against the registered execution contract, and verifies causal decisions using pre-admission reports. The analysis uses the actual required setting/seed groups: one for a comparison screen or single exhaustive shard, seven for compact, and 72 for full comprehensive campaigns. Single-seed analyses do not manufacture inferential confidence intervals. New tests enumerate selector-resolution contracts and mathematical comparator cases.

## Tranche 4: actual update and additional response signals

Completed-update reports use only cached actual training events before model download, with explicit age/source round and same-task validity; the functional efficiency probe uses fixed public anchors and exact parameter displacement. Reference interpolation is against the locally available frozen bootstrap, not an oracle pairwise fusion test. Receptive-field moments use at most four local examples and remain default-only pilots. The standardized coordinate scores are descriptive pooled-variance effect sizes, not tests of statistical significance; covariance shrinkage uses fixed 20% isotropic target, not estimated Ledoit–Wolf. No new architecture, dataset, or optimizer is introduced.

### Decision-quality diagnostics

The comparison screen writes `research_decision_diagnostics.jsonl` in its existing analysis job. It reports post-bootstrap equal-budget exact coalition agreement and mean slot replacement versus each selector's native default and the shared random control, alongside observed report availability and measured probe-cost totals. These are descriptive trajectory diagnostics, not independent seed replications. Acquisition latency preserves zero acquisition fractions and treats unobserved first-correct and sustained-correct times as censored/missing rather than zero.

## Tranche 5: model-based sequential evidence and resolution/resource ablations

D04: exact Beta-Bernoulli online run-length posterior, constant .1 hazard, thresholded bounded novelty. The output ranks posterior mass on segment lengths 1–2 after at least four observations. This is a model-dependent change detector, not an unconditional change-point probability. D05: fixed positive betting mixture on bounded novelty with prespecified conditional null mean bound .15. The wealth is an e-process only under that conditional null; restarting per reference/task/gap limits the guarantee to an individual segment. Fixed-budget selection uses a monotone transform of log wealth, not a significance test or a claim of calibrated real-data detection. Resource variants R01–R06 test 11/41 versus 21 quantiles, 32/64 versus 128 observation cap, and 4/8 versus 16 effective sketch/channel dimensions on explicitly compatible signals. These are actual independently trained selector variants. Report sizes are changed by representation resolution rather than unsafe quantization of support counts. The analysis compares R variants to the same native comparator at reference resolution and records probe costs. The earlier smoke-test failure was caused by a missing test import path; this is repaired.

## Tranche 6: advanced bounded observables and acquisition controls

- A136: Bounded exact H0/H1 Vietoris–Rips finite persistence summaries on normalized local embeddings (88;103).
- A137: Class-label smoothness and Laplacian spectral energy on local feature kNN graph (104;105).
- A138: Three-way dHSIC on fixed projected activation coordinates with permuted reference (92;93).
- A139: Disjoint held-out regularized feature decoder versus smoothed class prior (66;85).
- A140: Mean and second moment of bounded true-class margin with support-aware standardized distance (59;60;70).
- A141: Cheap disjoint pilot determines expensive paired perturbation probe size (79;84;101).
- A142: Matched public anchor feature Procrustes residual relative to frozen reference (07;34;74).
- A143: Directional stage-one spatial semivariograms at fixed lags (65;94).
- A144: Within-observation split-half stability of activation moments and class-kernel alignment (68;109).

R07/R08 compare fixed-low and fixed-high acquisition to the adaptive default on A141. The gate uses four disjoint cheap examples; the expensive paired perturbation is measured on up to four or sixteen other examples. No incompatible signal substitution. Topology uses exact finite H0/H1 on at most 16 points, not a full network topology claim. Joint independence uses a biased three-kernel V-statistic with eight permuted descriptive controls, not calibrated p-values. Coding gain uses a disjoint regularized decoder against a smoothed prior. Advanced small-support methods are default-only pilots. Uncertainty-adjusted margins use support and bounded moment estimates; the variance floor and conditional-independence approximation are descriptive. No guarantee of nominal coverage on non-IID client data.

## Tranche 7: learned utility extensions

Two portable fitted model classes (Huber robust regression and regularized quadratic interaction regression) augment the existing ridge model. The same six verified development trajectories are split by setting: S14 fit and S04 calibration; the same six seed-43 held-out-setting/seed combinations receive each new learned selector. Model transforms and robust scales are fit only on training rows. Qualification uses held-setting same-size retention-safe candidate groups, empirical residuals, and the existing random fallback for unqualified models. JSON models are checked by schema, feature order, finite coefficients, and artifact hash. Adds 12 training jobs and two fitting jobs to the separate utility ledger, not the statistical comparison count. These models require actual development results; no fabricated fitted weights or performance is supplied.

## Tranche 8: statistical validation and rate-distortion

The comparison ledger contains an independent research-validation job, executable before training. The deterministic receipt simulates bounded IID and dependent conditional-null sequences and persistent alternatives, checks production betting recursion, calibrates a BOCPD threshold on separate simulated paths, and reports binomial uncertainty. It also measures quantile W1/W2 estimator bias, SD and RMSE against known normal-location alternatives at multiple sample sizes and resolutions. These are synthetic results, not calibration on actual FedCL trajectories. The separate paired-inference CLI accepts predeclared independent candidate/reference pairs and margins (at least five unique groups), reports paired t and bootstrap intervals, TOST/noninferiority and Holm/BH/BY adjustments. It rejects insufficient or duplicate groups and refuses zero-variance inferential claims. Do not use the single-seed screen as confirmatory input.

The comparison analysis additionally emits same-state M3 rate-distortion on stored R02 41-point quantile reports reduced to 21 and 11 points. Exact fine-grid causal decision replay, payload sizes, pairwise distance errors and coalition slot replacement are measured; training quality is evaluated separately on the independently trained R variants. Cached research update references now use actual source-training age in bank aggregation, not resend age.

Run synthetic validation alone: `python scripts/run_campaign.py --ledger experiments/job_ledger_comparisons.jsonl --stage research-validation --device cpu`.

## Tranche 9: learning-effect and functional probes

- A145: Disjoint evaluation of virtual current plus pooled-replay SGD (33.10;33.11).
- A146: Separate backbone-only and task-head-only virtual ER effects (33.10;33.11).
- A147: Isolated substitution of reference running means and variances (32.08).
- A148: Aligned inference-equivalent folded convolution weights and biases (12.08;34.08).
- A149: Held-out local downstream compatibility of reference stage-two features with a fitted diagonal affine adapter (29.01).
- A150: Observed cumulative and mean loss on aligned public anchors (14.02).
- A151: Consecutive-round aligned anchor preactivation sign turnover outside deadband (13.06;18.12).
- A152: Spatially aligned stage-one response under a fixed translation (36.06).
- A153: Sampled activation sign crossings along a brightness path (19.05).
- A154: Paired loss response under increasing fixed-channel suppression (32.12).
- A155: Matched gradient-ranked, random and low-ranked input deletion (25.10).
- A156: Paired functional effect of two low-rank reconstructions of a fixed convolution (11.05).
- A157: Two-step replay-aware virtual update with reversed identical minibatch order (21.04).
- A158: Current loss gradient alignment with sketches of actual preceding completed shared updates (10.09;21.12).
- A159: Class-balanced within-class projected feature covariance (13.08;57.01).
- A160: Maximum robust outlyingness across common frozen-feature projections (76.08).
- A161: Factorial nonadditivity of disjoint spatial masks (42.12).
- A162: Crossed reference/local backbone and classifier functional effects (34.06).
- A163: Loss barrier from actually downloaded client checkpoint to current local state (34.07).

All 19 signals have default-only comparisons (57 additional screening runs). A145/A146/A157 use the actual current plus pooled replay sample-mean objective on disjoint observed splits, with fixed eval-mode BN; they approximate SGD+ER, not full local train-mode trajectories. A148 folds BN into convolution in inference coordinates; it does not claim general parameter gauge canonicalization. A149 is a restricted channelwise affine stitching probe. A158 uses actual completed update sketches, not fabricated attribution; causal historical influence requires separate intervention studies. A163 caches only the actually downloaded local state, checkpoints it locally, and never accesses an undelivered server model. Extra storage and computation must be included in resource assessment. No comparator Cartesian sweep is added for these pilots. Comparison inventory: 163 families, 1134 pairs, 3626 training runs.

## Tranche 10: coalition and reference objectives

Twelve fixed-count experiments: U03 population-centroid matching (A02/A06/A10/A21), U04 worst-task coverage (A03/A05/A64/A112), U05/U06 public-anchor ensemble balanced and worst-past loss (A02), and U07 categorical Aitchison-center aggregate references (A06/A21). Coalition objectives operate on received compatible reports, enforce deadlines and deterministic ties, and do not claim ensemble outputs equal FedAvg. Aitchison centers preserve coordinates that are zero in every observed composition, with fixed 1e-6 smoothing for other zeros. Delivery uses the existing M2 protocol; offline audit reconstructs the geometric aggregate from accepted delivered reports. The comparison screen now has 3638 training configurations, including 234 separate variants.

## Tranche 11: lower-tail and direct ranking utility models

Add two fitted utility models and twelve independent learned-selector training configurations (six predeclared confirmation cases per model), plus two fitting jobs. Lower-quantile regression targets the 0.2 conditional quantile of the existing combined current/past utility, with fixed L1 regularization and exact pinball linear program. It is not a guarantee against past-task degradation. Pairwise logistic ranking compares candidates only within the same development trajectory, round and coalition size, preferring retention-safe groups, and uses a nonnegative affine training-only mapping into utility units. Qualification and residual diagnostics use held-setting validation trajectories; the existing unqualified-model random fallback remains. The 12 runs are separate from the 3,638 comparison runs. No fitted weights are claimed until development artifacts exist.

## Tranche 12: actual artifact outcome diagnostics

Seven predeclared five-client screen configurations enable the existing exact all-subsets counterfactual procedure at the declared checkpoints (B-RANDOM, all three A145 mechanisms, A146-M3, U03-A06-M3, U04-A112-M3). This increases offline candidate evaluation, not independent training-trajectory count. Exact Shapley and second-order interaction indices are emitted for current, mean-past and each task's negative validation loss; incomplete lattices are rejected. The screen additionally emits within-trajectory novelty/utility lead-lag associations with reversed-within-task negative controls, worst/best-case bounded missing pair-distance means, grouped multiclass Brier reliability/resolution/uncertainty with explicit grouping residual, and public-anchor first/sustained-correct survival tables with censoring at the first observation gap. These are descriptive, not independent seed-level inference. No test-set information enters selection. Report aggregation weights now equal actual declared current-sample FedAvg masses for centroid and ensemble objectives. A163 records local download provenance and retained-state byte size; A158 records completed-training source rounds.

## Tranche 13: independent-panel statistical analysis

The comparison screen records an eligibility receipt instead of claiming cross-run inference from one setting/seed. The separate executable `python scripts/research_panel.py --spec PANEL.json --output RESULT.json` supports grouped fit/holdout ridge prediction, training-only leave-group-out cost-aware feature selection, held-out conditional leave-one-feature-out importance, metric correlation, setting-stratified predictive invariance, group-reassignment negative controls, ICC(A,1) measurement repeatability, Bland–Altman limits, and balanced finite crossed variance decomposition. Input must contain preregistered independent groups and provenance, same-run early measurements, and later validation targets; the tool checks split disjointness and sample-size minima. It does not manufacture multi-signal measurements from independent selector trajectories. The variance decomposition is descriptive, not mixed-effects REML inference. Ground-truth audit distinguishes native unfiltered A06 JS from alternative comparators/filters and labels the arithmetic truth analogue for geometric references; actual geometric payloads are independently reconstructed in decision audit.

## Tranche 14: distribution-shift report observables

- A164: Class composition and within-class loss change with unsupported mass.
- A165: Exact projected head-gradient mean and covariance decomposition.
- A166: Held-out loss residual from frozen reference ridge regression.
- A167: Reference-standardized class-conditional predictive residuals.
- A168: Common class-weighted output means.
- A169: Projected head gradient of KL(uniform||prediction).
- A170: Projected head gradient of predictive entropy.
- A171: Projected head gradient of frozen-teacher KL.
- A172: Projected head gradient of paired translation consistency KL.
- A173: Eight-neighbor local binary pattern code histogram.
- A174: Horizontal and vertical fixed-bin gray-level co-occurrence.
- A175: Magnitude-weighted unsigned edge orientation histogram.
- A176: Reference-smoothed binary activation code surprisal and novelty.
- A177: Frozen reference channel tail exceedance.
- A178: Channel-wise quantile discrepancy concentration.
- A179: Stage-wise reference standardized quantile drift.
- A180: Within-window kNN assignment hubness.
- A181: Reference empirical midrank PIT histogram.
- A182: Reference-fit Gaussian surprisal profile.
- A183: Held-out density-ratio importance-weight ESS.
- A184: Gaussian reference score Stein test-function moments.
- A185: Class-conditional reference quantile residuals.
- A186: Bidirectional calibrated nearest-neighbor coverage.

23 default-only research pilots, 69 new fixed-budget runs. A183 reuses the held-out domain-classifier principle but measures importance weight degeneracy, rather than adding comparator variants to A78. A184 uses explicit finite Stein test functions under a fitted diagonal Gaussian, not an omnibus KSD or a calibrated p-value. A164 is exact on the intersection of observed classes and reports excluded current mass. A169–A172 are projected head gradients (the consistency target is stop-gradient); no full-model gradient claim. All reference-relative probes use declared reserved public data, no test-set access. Reference-adjusted descriptors are support-weighted centroids under M2, not exact nonlinear pooled estimators. 3707 comparison trajectories.

## Tranche 15: causal reference and sequential ranking variants

64 targeted new M1/M2 scalar detector configurations (D06–D13 on A01/A03/A06/A103): Page–Hinkley, MOSUM, bounded mean split (ADWIN-inspired), adjacent-window KS, Bernoulli Shiryaev–Roberts, suffix GLR, variance scan and e-detector recursion. These are bounded ranking variants; no nominal false-alarm guarantee is asserted for adaptive FedCL scores. Eight local reference policies (R09–R16) on three signals add 24 M1 runs. The first valid task report, consecutive report, dual max, exponential descriptor centroid, gated refresh, bounded recurring regime bank, age discount, and two/five-window centroid references are computed strictly before inserting the new report. Decision replay independently reconstructs the same state. New source references are audited; composite descriptor distances are not mistaken for exact raw JS. Comparison inventory 3795 training runs, 322 methodology variants.

## Tranche 16: targeted typed comparison operators

Seven new operators on eight compatible pairs (24 new trajectories): upper-tail loss quantile distance (A14), lower-tail margin quantile distance (A103), maximum over existing fixed sliced projections (A17), derivative curve comparison (A33), Kuiper circular cumulative discrepancy (A175), discrete density-power discrepancy (A173/A174), smoothed Pearson chi-squared discrepancy (A181). These compare actual typed reports; the two directed density discrepancies are marked asymmetric. No inferential calibration is implied. The max-sliced operator is a fixed-direction maximum, not an optimized projection search. New count: 3819.

## Tranche 17: controlled synthetic shift and finite-horizon calibration benchmark

An independent comparison-ledger analysis job, `--stage shift-validation`, measures 11 complementary feature diagnostics, five score fusions and all registered scalar sequential filters on 21 known synthetic alternatives and four stable regimes. Fit/calibration/evaluation paths are independent. Calibration uses whole-path maxima and a conservative finite-sample order statistic, with strict rejection; the iid-null result does not imply validity under other stable regimes or adaptive trained models. The benchmark includes eight analytic worked examples, iid exchangeable permutation tests (Welch-type, Brown–Forsythe-type, covariance, unbiased MMD, energy, MST, kNN and refitted held-out classifier), finite-horizon alarm rates, restricted run lengths, detection delay, misses, and independent-path binomial intervals. Synthetic feature laws are not fabricated CIFAR observations. No training-trajectory count is added by this analysis job.

## Tranche 18: global versus relative central M3

Nine additional fixed-budget runs on A06/A103/A164 (U08–U10). Central M3 uses only actually delivered current reports and first-valid per-task historical reports. Compare absolute novelty ranking, exact joint absolute-plus-relative coverage, and a joint objective weighted by population-centroid displacement. Log common versus client-specific arithmetic descriptor displacement on aligned fully-supported blocks and global centroid distance. Independent causal audit reconstructs the historical reference state and verifies diagnostics. No synchronization-count change is made in these matched-count experiments. New comparison inventory: 3828 trajectories.

## Tranche 19: real CIFAR-100 domain generalization panel

Six new domain settings DS01–DS06 use class-conditional equal-frequency source-image ranks on contrast, red-blue color, local binary pattern occupancy, Laplacian high-frequency energy, directional edge anisotropy and central-patch intensity. The source pixels and labels remain unchanged. Independent shard reconstruction ranks recovered integer pixels on the declared domain, retaining the original brightness axis name for historical settings. No claim of controlled pure marginal-preserving covariance or concept shift on natural CIFAR pixels is made. Those mechanisms are currently exercised in the synthetic benchmark.

The separate `python scripts/build_job_ledger.py --suite shift_domains` ledger contains 384 real training configurations: six new settings plus S01/S09 stable/common-shift controls, 3 partition/training seeds, 14 selected mechanisms and two baselines per group. The six new settings alone account for 288 configurations; the 96 control configurations may overlap other existing campaigns. Dataset/source validation and analysis dependencies are explicit, with matched random/full baseline deltas and seed summaries. Total ledger jobs: 435 (384 train, 48 data, two synthetic validation, one analysis). No main-screen count change.

## Tranche 20: multisignal acquisition and shift-aware utility

A187 reports a reference-standardized bounded discrepancy fused across acquired channels (raw brightness/contrast; frozen-feature norm and predictive entropy; exact supervised linear-head gradient norm and paired translation response). A local held-out raw pilot selects acquisition depth; the evaluation sample excludes pilot rows. The reference is reserved public data, not a calibrated null. Cheap/medium/full/random controls and max/top-two fusion variants add 18 methodology runs in addition to the three A187 defaults. Record per-task depth, gate, channel scores, sample counts and forward-example costs. A187 is an acquisition-policy comparison, not a claim that differently acquired scalar summaries are equal estimators of the same fixed multichannel statistic.

The independent utility ledger adds ten analytical fixed-count server selectors (S04/S14, seed43; novelty, joint, harm-weighted, retention and delay). Causal within-task label TV uses previously delivered telemetry; missing evidence has no positive novelty credit. Existing retention screening, uncertainty fallback and deadline enforcement remain in force. Historical novelty is replayed from wire payloads in the decision audit. The harm-weighted objective uses analytical utility, not measured future regret. No fitted calibration or statistical harm guarantee is implied.

## Current inventory and qualification boundary

- Main comparison screen: 187 families, 49 comparison operators, 1166 pairs, 3498 primary selectors, 349 methodology selectors, 2 baselines, 3849 training trajectories and 3854 total jobs.
- Separate shift-domain panel: 384 training trajectories / 435 jobs; 288 on new DS01–DS06 domains and 96 in existing control settings (may overlap another ledger).
- Ten additional analytical utility experiments. Relative to the 3638-run pre-document comparison baseline, this is 211 additional comparison trajectories, plus 384 domain-panel trajectories and ten utility configurations (605 scheduled entries, not 605 proven unique cross-ledger experiments).
- Still deferred: real-image corruption, exact marginal-preserving image interventions, concept-label changes, multivariate sequential evidence, anytime-valid conformal and alpha-spending procedures, additional graph/persistence comparators and the remaining estimator upgrades. No such method is represented by a placeholder experiment ID. Synthetic law experiments and ranking-only algorithms do not establish live false-alarm control. Full real-data runs and independent statistical qualification remain necessary.

## Tranche 21: estimator correctness and acquisition reliability

A164 now decomposes the *unconditional* aggregate mean loss exactly into common-class composition, within-class change, entering support and exiting support contributions, and reports entry/exit probability masses. A165 appends an unprojected bias coordinate to the projected feature vector; its identity covers the projected linear-head gradient including bias. A176 uses eight deterministic common channel subsets and reference-median thresholds, excluding constant reference coordinates. A183 uses two-fold randomized cross-fitting, out-of-fold predictions and ESS under three clipping caps. A187 adds cheap spatial and interchannel dependence summaries, 20% full-depth exploration, and depth-matched reference resampling for a descriptive rank scale. The resamples are not independent, so no p-value or conditional null guarantee is claimed. These changes revise descriptor layouts/semantics at the new source commit; prior artifacts must not be mixed with revised runs. No new trajectory IDs are counted for these corrections.

## Tranche 22: controlled real-image intervention campaign

The separate `--suite shift_interventions` ledger contains 300 training configurations (10 new settings IS00–IS09, 3 seeds, 8 prespecified selectors plus random/full controls), 363 jobs. All settings use the same near-IID source allocation, task heads, training seed, clean public references and clean evaluation. Interventions begin at window 5 within each task; IS00 is identity, IS01–IS07 are blur, bounded uniform noise, 90° rotation, central occlusion, high-frequency enhancement, contrast and color. Rotation is a stress intervention, not a guaranteed semantic invariant. IS08/IS09 inject balanced binary patch coordinates before and after onset; complete within-class blocks of eight preserve each coordinate's empirical marginal exactly, and parity preserves all pairwise marginals exactly. Neutral leftover rows preserve the intended balance, without claiming the natural-image joint law is unchanged. Actual window hashes are logged before selection and checked against independent reconstruction from source shards. Replay capture recomputes the exact originally revealed pixels. The offline oracle is excluded from controller inputs. Source-rank ground truth remains the original image allocation and must not be interpreted as corruption magnitude. Concept-label interventions are not yet implemented because they require separate observed-label ground truth and clean/changed-rule evaluation targets.

## Tranche 23: persistent scalar sequential scoring and support ablations

Add 24 fixed/dual-reference scalar sequential variants (EWMA, CUSUM, BOCPD on A06/A103/A164/A165) and 60 observation-budget variants (16/64 vs default on ten shift probes). Fixed reference survives successful sync; dual-reference scalar scores intentionally preserve history across rolling-reference changes, but missing observations, gaps and task changes still reset it. Causal decision replay uses the same reference-reset rule. Main comparison matrix: 3933 trajectories, 433 methodology variants. Corrected the stale methodology inventory assertion found in CI.

## Tranche 24: multivariate sequential ranking

Twelve fixed-reference M1 variants on A06/A103/A164/A165: shrinkage-whitened MEWMA, directional multivariate CUSUM and adjacent-window Gaussian-kernel scan. Warm-up uses the first three valid comparable observations; no nominal multivariate significance or ARL guarantee is claimed. Missing support or gaps reset the score state, while successful synchronization alone does not change the task-fixed reference. Main comparison matrix: 3945 trajectories, 445 methodology variants.

## Tranche 25: adaptive participation under matched budgets

`--suite shift_budgets` schedules 156 trajectories (171 jobs): S09 common drift and IS09 patch parity, 3 seeds, four prespecified adaptive selectors and two practical thresholds (.1/.25), yielding 48 variable-participation trajectories. Each receives two dependent random controls, one matched to its realized count schedule, one to its communication budget; fixed random and full baselines add 12. Actual participation is determined by existing causal threshold admission and deadlines, not an oracle or significance claim. All matched controls use the source's verified schedule, unchanged dataset, and matched seed. The independent panel analysis reuses actual paired outcome/byte deltas and seed summaries.

## Tranche 26: independent real-stream alarm panel and calibrated evidence tests

`--suite shift_alarms` contains 160 fixed-budget trajectories / 323 jobs. Two prespecified selectors, 20 clean calibration seeds, 20 disjoint clean evaluation seeds and matched evaluation seeds on blur/parity interventions. Calibrate the maximum across all clients and all rounds per independent clean trajectory; use a conservative finite-sample order statistic and strict rejection. Evaluate whole-path alarm fractions, binomial uncertainty, delay, missing evidence, and descriptive repeated-task detection. This is offline calibration for the exact fixed selection policy, not an alarm-triggered training guarantee. With only 20 calibration paths, per-look 5%/50 alpha spending cannot produce attainable p-values; the analysis explicitly reports ineligibility rather than inventing evidence. Independent synthetic validation now includes alpha spending, whole-path max calibration under matched IID/dependent nulls, and randomized insertion-rank power-betting mixtures under scalar-score exchangeability, including tied and dependence-violation stress tests. No conformal guarantee is claimed for adaptive FedCL scores.

### Intervention harm and reference controls

IS00–IS09 counterfactual checkpoints now bracket each task's intervention onset (windows 3 and 6). The intervention analysis writes `intervention_harm.jsonl`, comparing actual selection with full participation, the exact mean over same-size subsets, and the best same-size subset from the same pre-round model state. Loss differences are descriptive validation outcomes, not admission signals. A187 uses a shared class-stratified reference split and the same reference fit for observed and resampled comparisons; its ranks remain descriptive, not calibrated p-values.

### Current ledger inventory after the intervention and calibration expansion

| Suite | Training configurations | Total jobs |
|---|---:|---:|
| comparisons | 3945 | 3950 |
| shift_domains | 384 | 435 |
| shift_interventions | 540 | 651 |
| shift_budgets | 156 | 171 |
| shift_alarms | 400 | 563 |

The expansion adds 96 main-screen entries and 616 entries in the three new panels (712 scheduled training entries, not necessarily unique across suites). No production performance results or statistically validated winning method are asserted. Concept-label changes, full multivariate dependence preservation for natural images, additional high-dimensional geometry estimators, and live alarm-controlled admission require separate implementation and verification.


## Tranche 27: bounded follow-up signal pilots

- A188 `conditional_neural_dependence`: Class-stratified binary-rank conditional activation/gradient/loss mutual information. Source: distribution-shift 11.2; quantitative 55.
- A189 `nonlinear_predictive_moments`: Class-balanced nonlinear residual-feature cross-moment discrepancy. Source: distribution-shift 11.2.
- A190 `curvature_adjusted_task_influence`: Damped exact softmax curvature in shared feature gain coordinates and cross-task influence. Source: quantitative 10.08;33.10.
- A191 `task_gradient_subspace_interference`: Current/replay gradient covariance subspace overlap in shared gain coordinates. Source: quantitative 15.07;33.10.
- A192 `feature_task_specialization`: Task-share and entropy of fixed-channel activity on balanced public anchors. Source: quantitative 33.04.
- A193 `feature_birth_death`: Consecutive observed-round channel threshold events on aligned anchors. Source: quantitative 33.01–33.03.
- A194 `subnetwork_sufficiency_frontier`: Head-ranked final feature retention versus deterministic random controls. Source: quantitative 29.02;29.03.
- A195 `sparse_reference_dictionary`: Reference-fit sparse nonnegative dictionary coding and reconstruction residual. Source: quantitative 27.06;28.08.
- A196 `conditional_residual_utilization`: Class-balanced residual block identity substitution effects. Source: quantitative 32.09.
- A197 `reference_kernel_stein`: IMQ kernel Stein U-statistic with fitted Gaussian reference score. Source: distribution-shift 13.2;19.2.
- A198 `conformal_set_behavior`: Reference-calibrated prediction set size, observed coverage and nonconformity. Source: quantitative 08.10.
- A199 `characteristic_function_features`: Fixed-frequency empirical characteristic function residual in frozen feature coordinates. Source: distribution-shift 13.1;21.1.
- A200 `regional_channel_covariance`: Image-level channel covariance within fixed spatial quadrants. Source: quantitative 42.08.
- A201 `haar_multiscale_energy`: Two-level orthonormal Haar detail energy per color channel. Source: distribution-shift 17.2;quantitative 42.07.
- A202 `orientation_frequency_response`: Matched sinusoidal perturbations over orientations frequencies and phases. Source: quantitative 42.01–42.04.
- A203 `downsampling_phase_sensitivity`: One-pixel phase shift response with and without fixed low-pass filtering. Source: quantitative 36.10;42.09.
- A204 `cross_stage_gain_curvature`: Mixed central finite differences of CE in three stage gain coordinates. Source: quantitative 16.09.
- A205 `fake_quantization_response`: Separate activation and head-weight symmetric fake quantization response at 4/8 bits. Source: quantitative 11.06;22.10.

54 default-only fixed-budget trajectories (M1/M2/M3); 205 families, 1184 pairs, 3552 selectors, 445 methodology variants, two controls: 3999 screening trajectories / 4004 jobs. Original 3945 IDs retain their semantics. A188 is discretized conditional rank dependence, A190/A191 use shared gain coordinates rather than full parameter Hessians/subspaces, A193 records threshold events rather than feature lineage, A195 learns a two-atom dictionary, A197 uses a fitted Gaussian score and signed IMQ U-statistics, A198 reports empirical coverage without exchangeability guarantees, A204 estimates a three-coordinate finite-difference Hessian, A205 simulates quantization without hardware savings claims. A203 measures phase sensitivity, not a unique identification of aliasing. Nonlinear reports pool as descriptor centroids. Additional operators and sequential methodology extensions are not included in this tranche. Full real-data execution and calibration remain outstanding.


## Tranche 28: typed comparator and sequential additions

52 additional retained signal–comparison pairs; 156 comparison trajectories; 16 fixed-reference descriptive M1 methodology trajectories (D23–D26 on A06/A103/A164/A165). Directed LogDet and Von Neumann use regularized covmom objects on five predeclared families. Neyman chi-square uses fixed denominator smoothing, circular W1 uses median cycle flux, characteristic L2 uses fixed-frequency complex embeddings, Itakura–Saito compares Haar band means only. Persistence landscape (two orders per H0/H1) and finite Betti curves use common filtration grids, no diagram averaging. A92 supplies a diffusion matrix or heat trace; A137 supplies a size-normalized kNN heat trace. Typed report validation checks each new view. D23 Hotelling-type squared whitened norm, D24 covariance window scan, D25 multiscale kernel max, D26 ridge AR innovation are ranking scores, not significance or ARL claims. Split reference fits for A195/A197/A199 are now class-stratified. Unequal-rank gradient overlap divides by larger rank. Current inventory 205 families / 59 operators / 1236 pairs / 3708 primary selectors / 461 methodology variants / 4171 planned screening trajectories / 4977 jobs. Diagram matchers requiring non-poolable objects and additional joint-window tests, acquisition policies and formal online evidence are deferred, not represented by placeholder IDs.


## Tranche 29: joint-window geometry and native spectral comparisons

A206–A208 compute exact finite-diagram bottleneck/W1/W2 matching with diagonal copies and L-infinity ground metric, on equal-size current/reference frozen-feature clouds. A209/A210 compute MST/kNN mixing and exact conditional random-label mean/variance on bounded pooled local clouds (not calibrated p-values). The transmitted objects are two-dimensional local-reference descriptors, not raw diagrams or private point clouds. M2 averages these descriptors, M3 measures descriptor coverage, not direct cross-client diagram matching. A74 gains JS/Hellinger, rank-grid multiscale MMD and exact discrete rank-grid transport, with descriptive low-support caveat. A84 uses two Rademacher four-step stochastic Lanczos quadrature probes for signed spectral bin masses (one image, not exact full Hessian). A85 preserves actual input-Jacobian singular-value histogram/quantile views on two images. A86 compares projected output-space GGN factor matrices, and A87 compares ordered four-anchor projected NTK Gram matrices. These are opt-in native views; existing default IDs retain semantics. Added 5 families, 25 alternative pairs, 90 trajectories. Current inventory 210 families / 61 operators / 1266 pairs / 3798 selectors / 461 methodology variants / 4261 screening trajectories / 4266 jobs. Real-data estimator reliability and cost remain to be established.


### Follow-up: graph, rank-power and acquisition methodology

D27 adds an adjacent-window MST edge-deficit ranking on four fixed-reference signals, D28 adds a randomized insertion-rank power mixture with reproducible seed/client/task/round randomization on the same four. These are descriptive admission scores, not anytime-valid guarantees for adaptive training data. R25–R27 on A187 add a prespecified pilot gain-per-forward-cost proxy, inverse-correlation redundancy weighting, and channelwise empirical rank averaging; fusion fit resamples are distinct draws from score-calibration resamples, but overlapping reference observations preclude independent-sample significance claims. Acquisition uses disjoint local pilot/evaluation data and counts extra pilot inference. The alarm panel now contains five selectors and 400 trajectories / 563 jobs, with independent calibration and evaluation seeds; thresholds and actual alarm rates remain unmeasured until the panel runs. Current comparison inventory: 210 families, 61 operators, 1266 pairs, 3798 primary selectors, 478 methodology variants, 4278 planned training trajectories / 4283 jobs. No production outcomes are supplied.


## Tranche 30: remaining bounded invariance, geometry, robust-estimation pilots

- A211 `gauge_canonicalized_drift`: Folded internal Conv-BN-ReLU positive-scale canonicalization and reference displacement. Source: 12.08.
- A212 `singular_vector_leverage`: Top-mode row and column leverage concentration. Source: 12.02.
- A213 `weight_orthogonality_defect`: Normalized sampled filter-row Gram orthogonality defect. Source: 12.04.
- A214 `layer_jacobian_transport`: Restricted stage Jacobian directional energy and cross-stage transport. Source: 06.02.
- A215 `restricted_dynamical_isometry`: Restricted end-to-end feature Jacobian singular values and log-isometry deviation. Source: 06.03.
- A216 `head_parameter_sharpness`: Projected gradient ascent in bounded task-head parameter ball. Source: 05.07.
- A217 `searched_decision_boundary`: Bounded input-gradient boundary search with explicit censoring. Source: 06;10.
- A218 `downstream_compensation`: Paired early feature disruption and later relative response attenuation. Source: 32.
- A219 `pathway_restoration`: Held-out ranked versus random downstream channel restoration. Source: 32.
- A220 `stimulus_noise_correlation`: Within-image repeated-view versus between-image covariance. Source: 13;20.
- A221 `discrete_pid_imin`: Two-source discrete I_min partial information decomposition. Source: 85;shift 11.
- A222 `local_tangent_geometry`: Local feature-neighbor tangent spectra and principal subspace overlap. Source: 07;105.
- A223 `geodesic_distortion`: Connected-pair geodesic to Euclidean distortion in local kNN graph. Source: 07;105.
- A224 `activation_effective_resistance`: Effective resistance on connected fixed-coordinate activation graph. Source: 105;shift 16.
- A225 `conditional_domain_classifier`: Class-balanced held-out within-class domain classification. Source: shift 23.
- A226 `weight_sign_magnitude_coupling`: Positive/negative magnitude quantile and sign fraction profiles. Source: 12.10.
- A227 `rate_matched_synchrony`: Coactivation excess relative to independent fixed-marginal Bernoulli rates. Source: 13;20.
- A228 `reference_partial_transport`: Matched mass partial optimal transport on bounded frozen-feature clouds. Source: shift 20.
- A229 `reference_gromov_wasserstein`: Approximate squared Gromov-Wasserstein geometry on equal-weight reference clouds. Source: shift 20.
- A230 `median_of_means_location`: Deterministic randomized-block median-of-means projected location. Source: shift 12.
- A231 `huber_reference_location`: Reference-scaled Huber M-location of projected activations. Source: shift 12.
- A232 `adaptive_covariance_shrinkage`: OAS shrinkage covariance with estimated shrinkage intensity. Source: shift 15.
- A233 `conditional_permutation_dependence`: Within-label permutation-adjusted rank dependence. Source: shift 23.
- A234 `heldout_projection_drift`: Discovery-fit sparse direction evaluated on disjoint local/reference samples. Source: shift 20;23.
- A235 `bootstrap_descriptor_uncertainty`: Reference-relative projected mean discrepancy and bootstrap width. Source: shift 28.
- A236 `temporal_extreme_clustering`: Consecutive observed-window gradient-tail events relative to frozen reference. Source: shift 12;17.
- A237 `heldout_regularized_cca`: Reference-fit paired ridge CCA evaluated on disjoint paired views. Source: quantitative 07;88.
- A238 `conditional_residual_dependence`: Cross-fit nonlinear feature dependence after conditioning on label. Source: shift 11;23.
- A239 `persistence_image_profile`: Fixed-grid lifetime-weighted finite persistence image. Source: shift 16;22.

All 29 families use default-only relative descriptor comparisons, crossed with M1/M2/M3. No raw samples or point clouds leave clients; existing IDs are unchanged. A211 removes only the aligned internal positive rescaling gauge, not arbitrary network permutations. A214 uses direct and composed restricted JVPs, not a full dense layer Jacobian; A215 is restricted isometry. A216 is a task-head ball ascent lower bound, A217 is a bounded gradient search with censored failures, A218 is descriptive attenuation, A219 ranks restoration channels on disjoint pilot rows. A221 uses the I_min PID convention. A228 solves fixed-mass partial OT; A229 is a multistart local GW optimum, not globally exact. A230–A239 are estimator-focused signal pilots rather than modifications of earlier IDs. No p-values, inferential coverage, or production efficacy claims are made. The fixed-budget screen has 4365 trajectories (3885 primary, 478 methodology, two controls); 4370 jobs.


## Tranche 31: real-stream controlled morphology and concept settings

IS10–IS17 add in-task cyclic label rule, incremental blur strength, gradual exact-count blur mixture, transient blur, recurring blur, periodic blur, alternating patch-window control, and clustered patch-window alternative. The last pair has the same pre-phase and matched post-phase window-level binary marginal, not a claim of equal natural-image sample laws. Incremental/gradual/recurring/periodic schedules each have nominal cumulative blur dose 3 over five post-onset windows; transient dose 2, original abrupt dose 5. Realized mixture count and strength are recorded. Concept changes observed labels only, stores independently reconstructed observed-label joint counts alongside original source counts and evaluates both original and changed-rule accuracy/loss on identical held-out examples; counterfactual and selection utility remain based on original clean validation labels. Replay recomputes the label rule for each originally revealed window. Eight additional settings × three seeds × ten existing selector/control configurations = 240 planned trajectories; intervention panel now 540 trajectories / 651 jobs. Existing settings and selector IDs retain their semantics. Full real-data execution is outstanding.


## Tranche 32: exact-equivalence control and estimator refinements

The main comparison ledger now has a separate offline reparameterization job depending on the trained B-FULL checkpoint and validated public-anchor shards. It checks compensated BN affine rescaling, internal channel permutation, their composition, and an uncompensated scaling negative control on copied models. Raw parameter drift, unaligned canonical drift, known-permutation-aligned canonical drift, per-task maximum logit error and feature drift are reported. No additional training trajectory or test access. Main screen: 4,365 planned trajectories / 4,371 jobs. The job is independently re-executable for artifact validation. A230/A231 preserve aligned location vectors; A214/A215 use common seeded input directions; reference-dependent pilots no longer substitute the local model when a frozen encoder is unavailable. The concept evaluation receipt includes changed-rule correct counts and loss; artifact validation checks these against the aggregate. Prior checkpoint serialization failure motivated test-only cleanup of no-longer-needed model files.

A214 now includes four independent direct stage JVP gain estimates as well as the composed input-to-stage gains. A211 excludes a redundant average of its two canonical drift coordinates. A235 adds a descriptive effect/(bootstrap SD + fixed floor) coordinate, not a calibrated test. A237 fits ridge CCA on paired reserved reference views and evaluates on separate local paired views.


## Tranche 33: continual-learning mechanism and identifiability probes

- A240 `feature_lineage`: Anchor-response matching with held-out functional agreement and split/merge candidates. Source: 33.03.
- A241 `feature_differentiation`: Divergence of reference-similar channels on held-out anchors. Source: 33.05.
- A242 `module_formation_stability`: Fixed-threshold activation graph community co-membership stability. Source: 33.06.
- A243 `task_interference_matrix`: Directed held-out task loss changes after individual task SGD steps. Source: 33.10.
- A244 `backbone_curvature_influence`: Damped projected shared-backbone Hessian influence and solve residual. Source: 10.08.
- A245 `checkpoint_tracin`: Learning-rate-weighted paired public-anchor gradient inner products at actual completed local checkpoints. Source: 10.09.
- A246 `feature_necessity_frontier`: Held-out ranked versus random feature removal at three fractions. Source: 32.
- A247 `circuit_transferability`: Cross-task transfer of pilot-discovered feature intervention. Source: 32.11.
- A248 `kronecker_separability`: Rank-one Kronecker residual of declared convolution reshape. Source: 12.05.
- A249 `backbone_curvature_alignment`: Gradient energy along signed Ritz modes in shared-backbone coordinates. Source: 05.08.
- A250 `empirical_model_fisher_gap`: Direct projected empirical-versus-model Fisher discrepancy. Source: 05.04;05.05.
- A251 `confusion_label_shift`: Regularized confusion inversion of unlabeled prediction frequencies with fit diagnostics. Source: shift 1.2.
- A252 `calibration_slope_intercept`: Disjoint reference-fit top-label log-odds calibration and local residual diagnostics. Source: 68.01.
- A253 `conditional_conformal_coverage`: Class-conditioned empirical coverage and set width at fixed marginal conformal thresholds. Source: 68.07.
- A254 `conditional_activation_gradient_information`: Discretized activation-gradient MI conditional on loss bin and label. Source: 85.04;shift 11.

45 additional planned default-only trajectories. A240/A241 compare disjoint reserved anchor halves and consecutive observed states; A240 matches sampled channels only and split/merge candidates are descriptive. A243/A247 use fixed disjoint local subsets, not live optimization changes. A244/A249 use a four-step Krylov subspace of the last residual stage, not a full-backbone Hessian; damped solve residual is reported. A245 accumulates actual completed local pre-download checkpoint contributions for fixed public anchor pairs; current contribution is a separate diagnostic and is not included in history. A251 solves a regularized simplex moment fit from unlabeled current predictions; identifiability depends on stable conditional predictions and confusion conditioning. A252 fits reference top-label log-odds calibration; A253 reports class-specific empirical coverage under marginal thresholds, not conditional validity. A254 uses finite loss/label bins and reports supported mass. Current inventory: 4410 planned main trajectories / 4416 jobs. All additions are bounded pilots; scientific qualification requires completed runs.


## Tranche 34: typed native comparisons

Seven new comparator names on eight prespecified pairs. A102 emits the actual positive activation subprobability histogram (zero mass is valid), for finite entropy-transport HK and flat-metric unbalanced W1. HK checks primal/dual gap; fixed angular bin scale is part of the definition. A33/A93 compare levels and derivatives jointly. A142 uses four fixed ordered public anchors and sampled aligned feature coordinates, with orthogonal Procrustes alignment; M2 is an aligned anchor-matrix centroid, not quotient-space barycenter. A136 compares H0/H1 lifetime-weighted silhouettes; A224 emits the full fixed-coordinate resistance matrix; A58 compares within-class raw feature histograms using energy distance and existing equal-block aggregation. Existing sinkhorn is already self-cost debiased; no duplicate registered. 1318 pairs, 68 operators, 4434 planned screen runs.


## Tranche 35: localized shift, shortcut, proxy and task-order controls

IS18–IS23 introduce single-client blur, first-quarter within-task class blur, reversed and removed label-coded patch shortcuts, matched border and center patch perturbations. The receipt records affected sample/class support. Shortcut patches are intentionally strong synthetic cues; clean held-out data remain unchanged. Border/center is a matched perturbation comparison, not an assertion that one is ignored. IS24–IS26 are identity, reverse and fixed permuted task-order controls; source class-block labels are remapped to the task slot, source-label seeded split IDs and source-task allocation RNG are preserved, and source validation reconstructs the mapping. A199 and A251 additionally test frozen representations and unlabeled prior estimation on the nine new settings. 324 additional planned training trajectories, 864 intervention trajectories / 1029 jobs. Existing 18 settings keep their selector IDs.


## Tranche 36: label lag, multiscale windows, escalation and compaction

A255 implements a fixed-sentinel label-availability monitor. Delayed labels are queued with the prediction-time score and released only at the prespecified observation lag; training labels remain normal. Queue state stays local, is checkpointed, and is reset at task boundaries. Label-free and delayed-only controls plus immediate/four-round hybrid variants are tested on the main screen and four matched CIFAR conditions (60 additional intervention trajectories). A256 uses two/four consecutive-window accumulated feature moments, with fixed short/long and adaptive selection controls, equal per-round sampling and report dimensions. A257 gates bounded HVP/JVP/topology probes with disjoint pilot/evaluation rows; full and cheap controls are explicit. These acquisition scores are descriptive and not calibrated alarms. A96/A100/A103 gain two seeded bounded-per-level quantile compactors against the exact grid comparator; compaction mass is preserved and retained counts are recorded. This is KLL-style, not a claim of formal KLL error bounds or fully streaming upstream extraction. Added 9 default trajectories and 42 methodology trajectories. Main screen 4485; intervention panel 924 trajectories / 1089 jobs.


## Tranche 37: offline paired forward-transfer and same-state controls

B-FULL/B-RANDOM in the main screen and matched task-order settings receive a pre-task audit: reset the new task head to the exact original initialization, compare previously trained vs scratch backbone after 0–3 matched eval-mode SGD steps on revealed observations, evaluate on disjoint reserved public anchors. B-RANDOM on the main screen and IS00/09/10/18 additionally captures eight same-client same-round descriptors before selection, matched to the existing complete counterfactual subset lattice. A channel-removal support audit compares original and patched features against separately split public-anchor neighbor radii. Diagnostics are offline-only receipts stored in the round log. A235 gains uncertainty_lcb, a lower-margin effect disagreement comparator with descriptive bootstrap-SD penalty, not a confidence bound. Main inventory 38133 trajectories / 4494 jobs. Stable-ID test updated to A257; label lag integer flags are checked by artifact validation.


## Tranche 38: independent statistical qualification and actual campaign analytics

New independent final-validation ledger job evaluates Hoeffding confidence sequences with summable spending under a bounded constant conditional-mean null, exact paired-sign maxT and gated hierarchical localization under joint sign symmetry, leave-entire-shift-family-out regularized fusion with independent path-max calibration/evaluation, and sample-size/compactor/RFF convergence against analytic targets. Uses the same pure NumPy compactor as live report extraction. The intervention campaign now emits verified actual learning-curve FPCA, balanced four-factor selector/task/seed/setting and selector/client/seed/setting variance decompositions, pre-task forward-transfer contrasts, known affected-client localization, paired channel-removal support diagnostics, and leave-entire-setting-out co-measured utility regression with equal trajectory weights and conditional feature ablations. The alarm campaign adds event-window Kaplan–Meier detection-delay summaries, with explicit right censoring and separate pre-onset alarms. No live anytime-valid evidence or test-set selection is claimed. Main 38133 planned trajectories / 38140 jobs; intervention 924 trajectories / 1089 jobs.
