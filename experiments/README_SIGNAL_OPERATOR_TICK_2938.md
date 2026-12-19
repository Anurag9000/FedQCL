# Signal/operator tick campaign (2,938 × M1/M2/M3)

## Scope fixed in this ledger

The campaign expands every row marked `TICK` in
`output/audit/independent_valid_pair_ledger.csv` into three jobs: M1 (client
history), M2 (server aggregate history), and M3 (central peer reports). This is
2,938 × 3 = 8,814 training jobs. All jobs share the
[`TASK_ONLY` stream](../configs/sync/settings/TASK_ONLY.json) at seed 42.
The training setup uses five clients, fixed k=3 after the all-client bootstrap,
CIFAR-100, ResNet-18, 50 rounds, five local epochs, uniform local replay, and
sample-weighted FedAvg.

## Data distribution

Five sequential tasks each introduce 20 disjoint classes and run for ten
rounds. For each class, a seeded permutation reserves 45 validation images
and five public probes. The 450 remaining images are randomly divided
without replacement across the 50 client-window slots. Every client receives
exactly nine fresh images per class per round, for 180 images and the same
uniform class proportions in every slot. The split yields 45,000 private
training images, 4,500 validation images, 500 public probes, and the original
10,000 test images.

Class support changes at task boundaries. Within a task, image identities
vary through random sampling from the same class pools. Allocation uses no
pixel statistics, domain bins, client specialization, workload skew, or
drift schedule. Validation reconstructs the shards and requires identical
class counts across clients and rounds of each task.

The campaign also has one shared stream-generation job and one validation job.
The ledger summary records the data and results directories, which include the
stream specification hash.

## Run order

| Order | Stage | Jobs | Execution |
|---:|---|---:|---|
| 1 | Data | 2 | Generate the stream and validate its source, allocation, and shards |
| 2 | Controls | 3 | Random k=3, oldest-first k=3, then full participation k=5 |
| 3 | Pilot | 30 | Ten prespecified pairs crossed with M1, M2 and M3 |
| 4 | Diagnostic | 12 | Review false alarms, replay composition, age and report uncertainty |
| 5 | Operator follow-up | 30 | Revisit after the relevant pilot shows a useful signal |
| 6 | Offline only | 24 | Analyze existing evidence |
| 7 | Deferred operator | 390 | Hold until a distinct operator hypothesis is justified |
| 8 | Deferred signal | 6,606 | Hold until the signal shows added predictive value |
| 9 | Outside scope | 1,722 | Retain for provenance |

The ledger has 8,819 rows, including 8,814 audited candidates and five support
jobs. Every pilot depends on verified output from all three controls. The
launcher uses one worker by default. Additional workers can overlap jobs
within a stage. The executable stage ends after the pilot. Later stages
require a new experiment decision based on the evidence. See the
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

The checked-in JSONL is the ordered reference snapshot from Kakarot. Its
absolute paths and source revision describe that snapshot. The checkout
launcher generates current paths and source identity on each machine.
Suites should be compared by their semantic experiment IDs across checkouts.

Of the 8,814 audited candidates, 2,433 lack a current native comparison
dispatch. All 30 pilot jobs pass the registry preflight. A registered path
does not establish empirical utility or completion.
