# Ten-client selector scale check

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 3 verified training trajectories. **Stage:** `scale`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Compare random/server/peer at S14N10, seed 42, k=6. This checks selector behavior under the specified ten-client design and is not production-scale proof.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-6__fresh-start__selection-peer__policy-peer__utility-peer__variant-peer` | S14N10 | 42 | 40.85% | 40.86% | 39.55% | 6.00% | 2.92% | 27.82097 | 60.80% | 6.08000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-6__fresh-start__selection-random__policy-random__utility-random` | S14N10 | 42 | 40.85% | 40.46% | 38.25% | 8.00% | 4.15% | 27.76040 | 60.80% | 6.08000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-6__fresh-start__selection-server__policy-server__utility-server__variant-server` | S14N10 | 42 | 40.20% | 40.36% | 38.65% | 5.00% | 3.20% | 27.76710 | 60.80% | 6.08000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S14N10 | `peer` | 1 | 40.850 ± — | 40.860 ± — | 2.925 ± — | 27.821 ± — |
| S14N10 | `random` | 1 | 40.850 ± — | 40.460 ± — | 4.150 ± — | 27.760 ± — |
| S14N10 | `server` | 1 | 40.200 ± — | 40.360 ± — | 3.200 ± — | 27.767 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S14N10 | `peer` | 1 | 40.85 ± — [40.85, 40.85] | 40.86 ± — [40.86, 40.86] | 39.55 ± — [39.55, 39.55] | 6.00 ± — [6.00, 6.00] | 2.92 ± — [2.92, 2.92] | 27.82 ± — [27.82, 27.82] | 60.80 ± — [60.80, 60.80] |
| S14N10 | `random` | 1 | 40.85 ± — [40.85, 40.85] | 40.46 ± — [40.46, 40.46] | 38.25 ± — [38.25, 38.25] | 8.00 ± — [8.00, 8.00] | 4.15 ± — [4.15, 4.15] | 27.76 ± — [27.76, 27.76] | 60.80 ± — [60.80, 60.80] |
| S14N10 | `server` | 1 | 40.20 ± — [40.20, 40.20] | 40.36 ± — [40.36, 40.36] | 38.65 ± — [38.65, 38.65] | 5.00 ± — [5.00, 5.00] | 3.20 ± — [3.20, 3.20] | 27.77 ± — [27.77, 27.77] | 60.80 ± — [60.80, 60.80] |

