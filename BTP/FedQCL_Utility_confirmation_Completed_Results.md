# Transfer across controlled stream regimes

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 12 verified training trajectories. **Stage:** `confirmation`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Compare random/server selectors at seed 43 on S01, S04, S08, S13, S14, and S18 to probe setting transfer.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s01__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S01 | 43 | 45.33% | 45.08% | 41.50% | 3.00% | 4.98% | 13.88020 | 60.80% | 3.04000 |
| `setting-s01__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S01 | 43 | 44.89% | 45.26% | 41.75% | 10.00% | 4.02% | 13.88356 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S04 | 43 | 43.57% | 43.14% | 39.15% | 6.00% | 4.02% | 13.88020 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S04 | 43 | 43.96% | 44.94% | 40.25% | 4.00% | 1.78% | 13.88357 | 60.80% | 3.04000 |
| `setting-s08__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S08 | 43 | 41.20% | 41.86% | 38.45% | 0.00% | 2.95% | 13.88020 | 60.80% | 3.04000 |
| `setting-s08__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S08 | 43 | 43.62% | 42.80% | 39.75% | 7.00% | 4.85% | 13.88356 | 60.80% | 3.04000 |
| `setting-s13__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S13 | 43 | 41.82% | 40.64% | 36.75% | 0.00% | 3.15% | 13.88020 | 60.80% | 3.04000 |
| `setting-s13__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S13 | 43 | 40.87% | 41.92% | 35.85% | 1.00% | 2.03% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S14 | 43 | 43.22% | 42.48% | 38.95% | 5.00% | 3.80% | 13.88020 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S14 | 43 | 44.47% | 43.72% | 41.05% | 7.00% | 4.12% | 13.88356 | 60.80% | 3.04000 |
| `setting-s18__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S18 | 43 | 42.42% | 42.38% | 38.45% | 1.00% | 5.10% | 13.88020 | 60.80% | 3.04000 |
| `setting-s18__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S18 | 43 | 42.96% | 42.40% | 39.80% | 5.00% | 4.57% | 13.88356 | 60.80% | 3.04000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S01 | `random` | 1 | 45.330 ± — | 45.080 ± — | 4.975 ± — | 13.880 ± — |
| S01 | `server` | 1 | 44.890 ± — | 45.260 ± — | 4.025 ± — | 13.884 ± — |
| S04 | `random` | 1 | 43.570 ± — | 43.140 ± — | 4.025 ± — | 13.880 ± — |
| S04 | `server` | 1 | 43.960 ± — | 44.940 ± — | 1.775 ± — | 13.884 ± — |
| S08 | `random` | 1 | 41.200 ± — | 41.860 ± — | 2.950 ± — | 13.880 ± — |
| S08 | `server` | 1 | 43.620 ± — | 42.800 ± — | 4.850 ± — | 13.884 ± — |
| S13 | `random` | 1 | 41.820 ± — | 40.640 ± — | 3.150 ± — | 13.880 ± — |
| S13 | `server` | 1 | 40.870 ± — | 41.920 ± — | 2.025 ± — | 13.884 ± — |
| S14 | `random` | 1 | 43.220 ± — | 42.480 ± — | 3.800 ± — | 13.880 ± — |
| S14 | `server` | 1 | 44.470 ± — | 43.720 ± — | 4.125 ± — | 13.884 ± — |
| S18 | `random` | 1 | 42.420 ± — | 42.380 ± — | 5.100 ± — | 13.880 ± — |
| S18 | `server` | 1 | 42.960 ± — | 42.400 ± — | 4.575 ± — | 13.884 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S01 | `random` | 1 | 45.33 ± — [45.33, 45.33] | 45.08 ± — [45.08, 45.08] | 41.50 ± — [41.50, 41.50] | 3.00 ± — [3.00, 3.00] | 4.98 ± — [4.98, 4.98] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S01 | `server` | 1 | 44.89 ± — [44.89, 44.89] | 45.26 ± — [45.26, 45.26] | 41.75 ± — [41.75, 41.75] | 10.00 ± — [10.00, 10.00] | 4.02 ± — [4.02, 4.02] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `random` | 1 | 43.57 ± — [43.57, 43.57] | 43.14 ± — [43.14, 43.14] | 39.15 ± — [39.15, 39.15] | 6.00 ± — [6.00, 6.00] | 4.02 ± — [4.02, 4.02] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `server` | 1 | 43.96 ± — [43.96, 43.96] | 44.94 ± — [44.94, 44.94] | 40.25 ± — [40.25, 40.25] | 4.00 ± — [4.00, 4.00] | 1.78 ± — [1.78, 1.78] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S08 | `random` | 1 | 41.20 ± — [41.20, 41.20] | 41.86 ± — [41.86, 41.86] | 38.45 ± — [38.45, 38.45] | 0.00 ± — [0.00, 0.00] | 2.95 ± — [2.95, 2.95] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S08 | `server` | 1 | 43.62 ± — [43.62, 43.62] | 42.80 ± — [42.80, 42.80] | 39.75 ± — [39.75, 39.75] | 7.00 ± — [7.00, 7.00] | 4.85 ± — [4.85, 4.85] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S13 | `random` | 1 | 41.82 ± — [41.82, 41.82] | 40.64 ± — [40.64, 40.64] | 36.75 ± — [36.75, 36.75] | 0.00 ± — [0.00, 0.00] | 3.15 ± — [3.15, 3.15] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S13 | `server` | 1 | 40.87 ± — [40.87, 40.87] | 41.92 ± — [41.92, 41.92] | 35.85 ± — [35.85, 35.85] | 1.00 ± — [1.00, 1.00] | 2.03 ± — [2.03, 2.03] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `random` | 1 | 43.22 ± — [43.22, 43.22] | 42.48 ± — [42.48, 42.48] | 38.95 ± — [38.95, 38.95] | 5.00 ± — [5.00, 5.00] | 3.80 ± — [3.80, 3.80] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server` | 1 | 44.47 ± — [44.47, 44.47] | 43.72 ± — [43.72, 43.72] | 41.05 ± — [41.05, 41.05] | 7.00 ± — [7.00, 7.00] | 4.12 ± — [4.12, 4.12] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S18 | `random` | 1 | 42.42 ± — [42.42, 42.42] | 42.38 ± — [42.38, 42.38] | 38.45 ± — [38.45, 38.45] | 1.00 ± — [1.00, 1.00] | 5.10 ± — [5.10, 5.10] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S18 | `server` | 1 | 42.96 ± — [42.96, 42.96] | 42.40 ± — [42.40, 42.40] | 39.80 ± — [39.80, 39.80] | 5.00 ± — [5.00, 5.00] | 4.57 ± — [4.57, 4.57] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |

