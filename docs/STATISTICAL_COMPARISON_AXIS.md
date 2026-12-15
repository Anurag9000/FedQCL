# Typed statistical comparison axis

The A01–A257 comparison-campaign inventory is crossed with **retained, compatible, scientifically distinct comparators** from the typed operator menu (69 active operators). The source of truth is `configs/sync/comparison_matrix.json`; the generator checks it against `comparison_registry.py`. 1,649 signal-comparator pairs include 257 defaults and 1,065 alternatives. All three primary mechanisms use identical comparator semantics. IDs retain their original meaning, e.g. `A26-M3~ks`. 20,822 fixed-budget S14 seed-42 training trajectories include 4,947 signal/comparator selectors, 15873 separate methodology variants, one random and one full control. The screening ledger has 20,829 jobs including dataset generation, validation, three synthetic validation jobs, a checkpoint-dependent reparameterization control and analysis. The existing staged compact campaign is unchanged.

## Run
```bash
python scripts/build_job_ledger.py --suite comparisons --output experiments/job_ledger_comparisons.jsonl
python scripts/run_campaign.py --ledger experiments/job_ledger_comparisons.jsonl --estimate-only
python scripts/run_campaign.py --ledger experiments/job_ledger_comparisons.jsonl --resume
```
For all settings, seeds, fixed and threshold budgets and seven mechanisms, the comparison_exhaustive profile contains 9,247 selectors and 13,316,040 planned training trajectories, including shared and schedule-matched controls. Do not materialize all jobs at once on a memory-limited machine. Use 72 independent setting/seed shards, e.g.
```bash
python scripts/build_job_ledger.py --suite comparison_exhaustive --comparison-shard S14:42 --output experiments/comparison_S14_seed42.jsonl
```
Each shard plans 184,945 trajectories plus three non-training jobs; all 24 settings x three seeds are covered. Legacy extended, utility optimization and nonselective Task-IL suites retain their original definitions; the controlled comparison profiles are the new factorial experiment. Shard results use distinct analysis directories.

## Audit pruning policy
The original 1,004 pairs were reduced by 191 (573 screening trajectories). All 95 distinct original signals and both controls remain. This is a design audit, not a measured performance claim.

- Retire occupied-bin-only nearest coverage, Chamfer and Hausdorff everywhere; they discard probability mass. Retire projection (A19 chordal equivalent) and Hamming (A63 default equivalent). Retain primitive functions for historical analysis and analytic regression tests, not as runnable selectors.
- Remove A43 histogram variants (same extractor as A26), A94 temporal path variants (same extractor as A93), duplicate default JS/TV and normalized Bray–Curtis, and all A55 alternate direct distances (scalar angular degeneracy and scalar Canberra/Bray–Curtis equivalence).
- Retain only original/default definitions for A71, A74–A76, A78, A82, A84–A87, A91 and A92 until estimator reliability is demonstrated. This includes all two-example A82 histogram variants and the expensive derivative-probe alternatives.
- Retain Sinkhorn on all declared eligible histogram views; cost is an experimental outcome. Other costly but distinct signals are retained; judge them by measured total compute and communication, not accuracy alone.
- All exclusions are enforced by the registry in the generator, lookup, direct CLI validation and report compatibility. Regenerate comparison ledgers from the current source commit; previously generated ledgers are not valid for this version. Historical results, compact/utility/nonselective suites and source provenance are unchanged.

## Representation contract
- Aligned descriptor vectors: angular, mean Canberra and signed Bray–Curtis (absolute magnitude denominator). These compare descriptors, not raw probability laws.
- Categorical probabilities: KL and reverse KL (additive 1e-8 mass smoothing), Jeffreys, JS divided by log(2), TV, Hellinger, half triangular discrimination and Renyi order 2. Unordered label/category IDs are never given arbitrary transport geometry. A02 is a joint law over equally weighted public anchors and predicted class.
- Ordered histogram probes: signed log1p actual observation values, eight fixed bins per actual sampled channel/coordinate. Comparisons estimate **binned marginal distributions**, not continuous or arbitrary high-dimensional joint laws. Exact discrete 1D W1/W2, discrete pooled-midpoint CvM/AD discrepancies (not test p-values), KS, Gaussian approximation OT, regularized Mahalanobis, multiscale RBF kernel mean difference, energy, Sinkhorn divergence (squared ground cost, epsilon 1 in compressed coordinates, 4,000 iterations and marginal tolerance 1e-5), with Sinkhorn enabled on the audited compatible histogram views. Class/task/layer conditions remain separate; conditional MMD uses RMS kernel discrepancy across condition blocks, with equal current/past group weighting, not a conditional embedding operator. M2 pools observed histogram masses by support; binning, sampling and coordinate selection can lose information.
- Covariance: first/raw second moments where available, diagonal Gaussian for marginal moments, native PSD Gram/Fisher/coactivation/NTK matrices for Bures, log-Euclidean, affine-invariant and symmetric Jensen–LogDet. Ridge 1e-5 for SPD geometry; PSD projection handles numerical roundoff. Gaussian OT includes means; Mahalanobis uses pooled covariance plus ridge.
- Gradient subspace: fixed rank min(3,d-1), principal-angle RMS, normalized chordal distance (projection is retired because it is mathematically equivalent); pooled top eigenspace is a descriptor centroid, missing eigengap is unknown.
- A17: sliced W1 five-quantile quadrature on fixed shared unit projections. A13/A61: shared multibandwidth RFF means (0.2,0.5,1), not raw point clouds.
- A63: paired common-anchor correctness bits; M2 pools Bernoulli occupancy, so the default Hamming-equivalent distance and Jaccard/Dice use fuzzy extensions on aggregate references, not arbitrary private bit alignment.
- A33/A93: six consecutive observed rounds of actual ordered trajectory features, signed log compression, no invented trajectory for other signals. Functional pointwise mean Euclidean discrepancy, DTW (length normalized), discrete Frechet. M2 uses aligned trajectory centroids; no future samples; insufficient support is unknown.
- Unbounded discrepancies are mapped by d/(1+d). Fixed-count rankings and thresholds are not directly comparable across raw scales; threshold sweep is an operating-point ablation, not calibrated statistical significance. M3 caches both directions for KL, reverse KL and Renyi and sends one report per available client. The omitted-client direction is D(omitted || representative). Missing support never becomes a fabricated zero report.

The experiment matrix lists registered choices, not every conceivable new measurement representation or parameter choice. Native histogram variants change the representation of the same observable; comparisons of these runs with original moment summaries are representation-and-comparator ablations. The report's formal tests, unbalanced/Gromov transport, graph edit and topology families are outside this requested comparator menu. Tests cover the generated screening inventory, analytic comparisons, directed M3 equivalence and actual special representation extraction; successful CI and production runs must be checked independently.

See [RESEARCH_EXPANSION.md](RESEARCH_EXPANSION.md) for A96–A257 and D/U methodology variants. The compact and historical expanded suites retain their original inventories. Only the comparison screen includes the 15873 prespecified fixed-count methodology variants.

### Typed audit expansion
The additional registered pairings use native PSD matrices, isolated estimated class priors, finite spectral histograms, PIT bin centers and declared histogram Sinkhorn views. Conditional energy now uses RMS across conditional blocks. All are finite-summary discrepancies rather than raw-distribution guarantees. M2 orthogonal Procrustes aligns reports before pooling; uncertainty margins use a conservative arbitrary-dependence SD bound.

The methodology interaction screen exhausts EWMA, CUSUM, velocity, minimax and RMS over registered compatible signal/comparator pairs. More assumption-sensitive sequential evidence methods cross the declared representative families and compatible native comparisons; no universal null calibration is implied. Quantile resolution is crossed with W1 and W2 on extractors with variable grids.

U11 is a separate geometry-aware M2 reference ablation (arithmetic M2 remains the control). It uses ridge-conditioned bounded-iteration Bures/affine-invariant means, log-Euclidean means, weighted coordinate medians on ordered quantile grids, and smoothed geometric probability centers for reverse KL/Aitchison. These summarize the delivered reference bank, not pooled raw examples. Covariance centers preserve separately pooled means and reconstruct raw second moments.

Unsupported neural measurements are now excluded from the discrepancy, not assigned one. Disjoint support gives an unavailable distance; admission policy handles that explicitly. Only A06's exact source/replay population counts retain the structural absence penalty. This deliberately separates availability from divergence and changes prior neural-selector semantics; historic results remain source-bound.

Additional information/transport views: smoothed Chernoff optimization, Jensen–Rényi entropy gap at order 1/2, Bhattacharyya (nonlinear bounded aggregation, not independent evidence from Hellinger), Gaussian KL/Jeffreys on typed Gaussian summaries, exact finite-support ball discrepancy, SLQ-weighted Hessian quantile transport, hurdle zero-rate plus positive quantile transport, frequency-weighted characteristic functions and persistence image grid L1/RMS. These are explicit estimators, not universally calibrated hypothesis tests.
