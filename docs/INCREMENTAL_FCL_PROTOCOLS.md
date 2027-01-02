# Matched Class-IL and Domain-IL campaign plan

This campaign adds Class-Incremental Learning (Class-IL) and two
Domain-Incremental Learning (Domain-IL) settings beside the existing
Task-Incremental Learning (Task-IL) experiments. It does not rewrite or
relabel the Task-IL stream.

## Protocols

All three settings use CIFAR-100, ResNet-18, ten clients, five sequential
tasks, 50 communication rounds (10 windows per task), seed 42, SGD at 0.01,
five local epochs, batch size 13, uniform experience replay, a 500-example
memory per client (5,000 slots across ten clients), and sample-weighted complete-state FedAvg. Every selected
client downloads the current global model before training (fresh start). Signal
sketches have 2048 coordinates. Replay remains private
to each client. Validation and public probes are analysis inputs. Class-IL
reports validation metrics only: archived Class-IL test shards generated
before the source-alignment fix are invalid, so the trainer and result
validator do not write or accept their test metrics. New test shards must
select pixels and labels with the same source IDs. Run stream validation with
`--verify-source` to compare every stored test image and label against its
CIFAR-100 source ID after the configured transform. Generation refuses to
overwrite an existing manifest; regenerate corrected shards into a new dataset
root and update the corresponding data-ledger references before using them.
Domain-IL retains a separate terminal test report.

### Class-IL

The five tasks expose disjoint consecutive groups of 20 global CIFAR-100
classes. Each class is split across clients with an independent Dirichlet
draw at α = 10. A client may have zero examples of a task class. The shared
Task-IL and Class-IL allocation requires at least 32 images per client per
window. No minimum pairwise label distance is imposed.
Client quotas stay fixed within each task and client sample totals can differ. A single shared classifier grows from 20 to 40,
60, 80, and 100 outputs at task boundaries. Labels remain global CIFAR-100
labels, and inference does not receive a task ID. The model has no separate
per-task prediction heads in this mode.

### Permuted-CIFAR-100 Domain-IL

Every client sees all 100 classes over each domain. Task 1 is the identity domain;
tasks 2–5 each apply a deterministic, seed-42 permutation to the 1,024 spatial
positions. RGB channel triplets move together. The same domain transform is
applied to train, validation, probe, and test views for a task. A single
100-output classifier is used throughout and inference receives no domain ID.

### Rotated-CIFAR-100 Domain-IL

Every client sees all 100 classes over each domain. The fixed task rotations are
0, 15, 30, 45, and 60 degrees, using bilinear interpolation, no canvas
expansion, and CIFAR-100 channel-mean fill. One 100-output classifier is used
throughout; inference receives no domain ID.

## Data construction

Each source training image is assigned to exactly one of private training,
validation, or public-probe use. Per class, 45 images are reserved for
validation and five for public probes. For Class-IL, the remaining 450 images
of a class belong to its one task. For Domain-IL, those 450 images are divided
into five disjoint groups of 90, one per domain. In each domain, reserve one
private example per class for each client, then split the remaining 80 per class
with independent Dirichlet draws at α = 10. Both Domain-IL suites reuse the same
client and window quotas in all five domains. Each client sees all 100 labels
over the domain, and individual windows can omit labels. The allocator requires
at least 32 examples per client per window. No minimum pairwise label distance
is imposed. Client
workloads can differ, so FedAvg weights can differ. The held-out CIFAR-100 test
split has 10,000 examples separate from the training source identities.
Class-IL does not use its test shards for reported results; Domain-IL uses its
aligned transformed test views for terminal test reporting.

The generated manifest and every compressed shard carry SHA-256 fingerprints.
Validation checks the manifest, all shard hashes, per-client/task/window row
counts, and the configured seed and protocol. Generation refuses to overwrite
an existing manifest. Dataset generation requires the repository's training
environment with NumPy, Pillow, PyTorch, and torchvision available.

## Candidate ledgers and execution stages

The bootstrap uses all ten clients. Each statistical method is run in a
separate trajectory at k=3, k=5, and k=7.

Each protocol ledger contains 21,240 candidate rows, or 2,360 in-scope signal/operator
pairs × M1/M2/M3 × three participation counts. It also contains random and
oldest-first controls at each k, one shared full-participation control at k=10,
and two dataset jobs for 21,249 rows per suite. Each pilot depends on its
matching random and oldest-first controls and the shared full control.
Each diagnostic depends on all pilots in its suite. The combined launcher
finishes pilots across all four suites before it starts diagnostics.

The four checked-in suite ledgers are stored losslessly as gzip-compressed
JSONL (`*.jsonl.gz`) so no regular file exceeds GitHub's 100 MB limit and no
Git LFS object is needed. `scripts/jsonl_io.py` reads plain and compressed
JSONL. The global priority and released ledgers remain plain JSONL and retain
their 84,996-row and 828-row counts.

Each candidate retains the existing scientific disposition: pilot,
diagnostic, follow-up, offline-only, deferred operator, or deferred signal.
The active ledgers exclude 578 out-of-scope pairs per suite and have zero
runtime-blocked rows. The exclusions include Model Fisher (A67) with
`mahalanobis`, `shrinkage_mahalanobis`, `standardized_max`, and
`standardized_rms`. The expected model score is zero by construction, so
these four mean-displacement operators return zero even for different
Fisher covariances. The correction removes 36 jobs per suite (144 overall).
The original compatibility audit preserves the historical ticks. The
covariance-sensitive Model Fisher comparisons remain in the candidate ledger.

For the ordered histogram adapters, Gaussian and standardized comparisons
estimate means and variances from the fixed bin centers on the signed log
support. Projection occupancy uses four fixed representative coordinates per
projection. Probability integral transform reports use ten probability-bin
centers on the unit interval. The covariance is diagonal because the reports contain marginal
counts. Shrinkage operates on that diagonal estimate. These scores describe
the retained histogram resolution and do not use sample cross moments.

The marginal quantile adapters record 21 empirical quantiles per aligned
channel, including both endpoints. Each operator compares a channel with its
match and then averages the bounded distances. The tail operators weight
percentiles toward the selected tail using a normalized cubic weight.

Loss-conditioned gradient comparisons retain separate reports for the fixed
loss strata. The distribution operators compare the projected gradient
marginals within each stratum. Affine-invariant distance uses a full second
moment on those same gradient coordinates. Persistent difficulty compares
per-example running loss on fixed public probes. Its distribution view
preserves those running averages before binning.

Matrix comparisons use the retained gradient subspace matrices or the
variance derived from conditioned loss and margin moments. Model Fisher
reports contain a zero score mean by construction. Their Gaussian covariance
comparisons can distinguish different Fisher matrices. A distance that uses
only the difference in means would return zero for every pair of reports.

Vector distances compare aligned coordinates within each report block. Mixed
descriptors keep losses, rates, scales, and other unlike quantities in
separate comparison groups. Completed-update reports accumulate evidence
only from finished client updates. The Gaussian and Laplacian MMD adapters
use seeded Fourier features shared by all clients.

The supported default execution order is data generation and validation,
controls, pilots, diagnostics, then offline report replay. Other scientific stages remain explicit and require
their disposition and runtime gates to be cleared. No command in this document
starts a campaign unless `--execute` is supplied.

## Release after pilots

After the mandatory stages, the launcher reviews all 84,168 held jobs. Every
evidence run matches the candidate's protocol, stream, seed, client population,
mechanism and k. Random and oldest-first controls match k, and the full control
uses all ten clients. The [complete pairing table](../experiments/incremental_campaign_pilot_gate_pairings.csv)
records the exact job IDs, experiment names, endpoints and thresholds.
Regenerate and validate it with `python3 scripts/export_pilot_gate_pairings.py`.

| Held hypothesis | Required evidence | Endpoint for each pilot |
|---|---|---|
| Follow-up or deferred operator on a pilot signal | Same signal's primary pilot | Accuracy for learning, lower forgetting for retention, either for representativeness |
| Deferred operator on a diagnostic signal | Same signal's primary diagnostic and all three matched controls | Verified validation results and at least one recorded post-bootstrap comparison, including zero |
| New representation signal | A01 activation distributions and A05 class prototypes | Accuracy or lower forgetting |
| New learning signal based on prediction or difficulty | A02 public prediction disagreement and A14 loss tails | Accuracy |
| New learning signal based on updates, gradients or curvature | A08 replay-aware gradients and A14 loss tails | Accuracy |
| New retention signal based on gradient interference | A08 replay-aware gradients and A191 task gradient subspace interference | Lower forgetting |
| New retention signal based on transfer or intervention | A09 virtual SGD and A243 task interference | Lower forgetting |
| Other new retention signal | A112 held-out retention and A243 task interference | Lower forgetting |

Each required pilot must pass independently. Against **each** matched partial
control, the pilot must improve its endpoint by at least **0.50 percentage
points** while losing at most **0.25 percentage points** in the other metric.
When either endpoint is eligible, one common endpoint must clear the gain
threshold against both controls. Logical bytes must be strictly below full
participation. The pilot must record a positive comparison after bootstrap,
using decision scores for M1/M2 and omitted-client distances for M3.

The thresholds are prespecified screening margins for seed 42. A passed gate
authorizes an experiment. For a diagnostic alternative, completion with
observable evidence suffices because the diagnostic measures a nuisance or
measurement property.

Every required result must have a completed scheduler receipt, finite
validation metrics and positive measured bytes. The runner checks artifact
and dependency digests against files and receipts, including upstream
dependencies. Missing or failed evidence keeps a job on hold. The runner
writes each decision and its supporting evidence to `*.pilot-review.jsonl`
beside the execution ledger.

## Offline report replay

The random control at each k records shadow reports for A33, A93, and A144
before admission, using the same local models and observed data as its ordinary
decision round. The shadow reports stay outside the live selection and wire
accounting. The 72 offline jobs per suite depend on the suite's diagnostics
and their matching random control. They replay M1, M2, or M3 from those
reports, using the realized uploads and downloads to update reference state.
The output describes proposed selection on a fixed random trajectory. It
cannot estimate the training performance of that proposed trajectory.

## Build, preflight, and execution

Run `python3 scripts/run_all_incremental_campaigns.py` from the repository root
to build two global ledgers from the four suite ledgers:

- `experiments/incremental_campaign_global_priority.jsonl` indexes all 84,996
  jobs, with global order, priority tier, dependencies, release status, and
  the source ledger and line containing each command and its artifacts.
- `experiments/incremental_campaign_released.jsonl` contains the 828 full job
  specifications currently released for execution in that same global order.

The order is data generation and validation, controls, pilots, diagnostics,
offline report replay, operator follow-ups, deferred operators, and deferred signals. Within a candidate tier, the signal ID and comparison
operator determine the group. The mechanism and protocol break ties, with
k=3, k=5, and k=7 adjacent for each protocol and mechanism. Changing k
does not change the priority tier or the scientific group. Held-out results
play no role in this ordering.

Supply `--execute` to preflight the four source ledgers and run the global
data, controls, pilot, diagnostic, and offline replay phases through the shared scheduler. Each phase
finishes across the four protocols before the next can start. With more than
one worker, jobs within a phase launch in priority order among ready jobs;
their completion order can differ. The gated cohort follows those phases.
Missing dispatches remain visible in the global ledger. Execution rebuilds the four
source ledgers on that checkout first so their provenance and paths match the
local code and filesystem.

Build the three Class-IL and Domain-IL ledgers from the current repository state:

```bash
python3 scripts/build_incremental_campaign.py --protocol class_il
python3 scripts/build_incremental_campaign.py --protocol domain_permuted
python3 scripts/build_incremental_campaign.py --protocol domain_rotated
```

Preflight one protocol without launching jobs:

```bash
python3 scripts/run_incremental_campaign.py --protocol class_il
```

Without an explicit `--ledger`, the individual launcher builds a local ledger
under `research_results/incremental-campaign-ledgers/` for the current source,
implementation and settings. The checked-in ledger serves as a reference.

Generate and validate only the data first, without training:

```bash
python3 scripts/run_incremental_campaign.py --protocol class_il --stage data --execute
```

Then execute the controls and supported pilot stage. The pilot's dependency
closure also includes data validation and controls if those jobs are not
already complete. The explicit `--execute` flag is required to start anything:

```bash
python3 scripts/run_incremental_campaign.py --protocol class_il --stage pilot --execute
```

Replace `class_il` with either Domain-IL protocol as needed. Use a separate
ledger/data/result root per protocol; the generated run outputs live under the
protocol-specific `research_results` root named in its ledger.

## Reported metrics

Class-IL validation reports include Average Accuracy (AA), First-Task Average
Accuracy (AA1), Lowest Class Accuracy (LCA), signed Average Forgetting (AF),
and First-Task Forgetting. Domain-IL reports these validation metrics and its
separate aligned held-out test metrics. Forgetting is task-end accuracy
minus final accuracy for each class, averaged over previously encountered
classes; a negative value indicates backward transfer. Domain-IL additionally
reports the lowest class-by-domain accuracy. Communication records are
reported by the existing logical-byte audit, not measured physical network
traffic. Candidate selection methods are compared against the matched random
and full-participation controls within the same protocol and seed.

The three protocols are not yet empirically comparable until their data is
generated, runnable stages complete, and output validation succeeds. A ledger
row or a static code check is not an experimental result.
