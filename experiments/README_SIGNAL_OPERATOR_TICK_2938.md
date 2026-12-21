# Signal/operator tick campaign (2,938 × M1/M2/M3 × three k values)

## Scope fixed in this ledger

The campaign expands every in-scope row marked `TICK` in
`output/audit/independent_valid_pair_ledger.csv` across three mechanisms: M1 (client
history), M2 (server aggregate history), and M3 (central peer reports). This is
2,360 × 3 × 3 = 21,240 candidate jobs with k=3, k=5, and k=7. All share the
[`TASK_ONLY` stream](../configs/sync/settings/TASK_ONLY.json) at seed 42.
The training setup uses ten clients, a fixed k per run after the all-client bootstrap,
CIFAR-100, ResNet-18, 50 rounds, five local epochs, uniform local replay, and
sample-weighted FedAvg.

## Data distribution

Five tasks each introduce 20 disjoint classes over ten rounds. For each class,
reserve 45 validation images and five public probe images. Shuffle the 450
remaining private images and split them across ten clients using independent
Dirichlet draws with α = 0.1. Accept a task partition only when each client can
supply at least 32 images per round and every pair of task-level client label
distributions is at least 0.35 apart in total variation.

Keep the assignment fixed within the task and spread each client's class
counts across its ten disjoint windows. Integer rounding can change individual
window proportions slightly. Client dataset sizes can differ, so FedAvg
weights can differ. There is no client-specific image transformation.
The validator reconstructs the class counts from the shards and checks them
against the seeded partition.

The campaign also has one shared stream-generation job and one validation job.
The ledger summary records the data and results directories, which include the
stream specification hash.

## Run order

| Order | Stage | Jobs | Execution |
|---:|---|---:|---|
| 1 | Data | 2 | Generate the stream and validate its source, allocation, and shards |
| 2 | Controls | 7 | Random and oldest-first at k=3, 5, and 7, plus full participation k=10 |
| 3 | Pilot | 90 | Ten prespecified pairs crossed with M1, M2 and M3 at each k |
| 4 | Diagnostic | 36 | Run after pilots to check false alarms, replay composition, age and report uncertainty |
| 5 | Operator follow-up | 90 | Revisit after the relevant pilot shows a useful signal |
| 6 | Offline only | 72 | Replay selector decisions on reports recorded by the matching random control |
| 7 | Deferred operator | 1,170 | Hold until a distinct operator hypothesis is justified |
| 8 | Deferred signal | 19,782 | Hold until the signal shows added predictive value |

The ledger has 21,249 rows, including 21,240 candidates and nine support
jobs. Every pilot depends on the matching random and oldest-first runs and the
shared full control. The
launcher uses one worker by default. Additional workers can overlap jobs
within a stage. Each diagnostic depends on all 90 pilots in its suite, and
offline report replay follows diagnostics. Follow-up and deferred jobs launch
only when their required pilot or diagnostic evidence meets the
[validation rule](../docs/INCREMENTAL_FCL_PROTOCOLS.md#release-after-pilots)
and their own runtime dispatch is available. See the
[full scientific audit](../output/audit/TASK_ONLY_RESEARCH_AUDIT.md).

## Use on a checkout

```bash
python3 scripts/run_signal_operator_tick_campaign.py
python3 scripts/run_signal_operator_tick_campaign.py --execute --device cuda --gpu-ids 0
```

The first command materializes and checks a machine-local ledger under
`research_results/tick-campaign-ledgers/` for the checked-out commit and stream
hash. The second uses the same ledger and resumes through the standard runner.
Logs and per-job status are stored beside that machine-local ledger. Results
go to the folder identified by its summary. Launch on one coordinator unless
work ownership has been explicitly split. Each checkout has its own local lock.

The checked-in `signal_operator_tick_2938_m123.jsonl.gz` is a lossless,
compressed ordered reference snapshot from Kakarot. Gzip keeps this ledger
under GitHub's regular-file size limit; readers accept either `.jsonl` or
`.jsonl.gz`. Its absolute paths and source revision describe that snapshot.
The checkout launcher generates current paths and source identity on each
machine.
Suites should be compared by their semantic experiment IDs across checkouts.

All 21,240 candidates pass the registry preflight. Four Model Fisher
pairings (36 jobs) are out of scope because their mean-displacement
operators always return zero on the expected model score. Registry preflight
and completed training are tracked separately.
