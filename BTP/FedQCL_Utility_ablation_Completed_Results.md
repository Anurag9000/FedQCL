# Utility score and telemetry ablations

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 13 verified training trajectories. **Stage:** `ablation`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Remove score terms or alter telemetry precision/sketch size/proxy/adaptive precision and skip/horizon parameters. Random skip controls help distinguish skip cadence from score-based ranking.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-random-skip2__policy-random__utility-random__variant-random-skip2` | S14 | 42 | 41.69% | 42.92% | 40.60% | 3.00% | 3.72% | 13.88020 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-random-skip8__policy-random__utility-random__variant-random-skip8` | S14 | 42 | 41.19% | 42.12% | 38.30% | 1.00% | 4.50% | 13.88020 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-adaptive-precision__policy-server__utility-server__variant-server-adaptive-precision` | S14 | 42 | 43.41% | 43.68% | 39.70% | 4.00% | 4.25% | 13.88358 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-fp16__policy-server__utility-server__variant-server-fp16` | S14 | 42 | 43.02% | 43.26% | 39.60% | 6.00% | 4.13% | 13.88203 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-int8__policy-server__utility-server__variant-server-int8` | S14 | 42 | 43.41% | 43.68% | 39.70% | 4.00% | 4.25% | 13.88131 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-large-sketch__policy-server__utility-server__variant-server-large-sketch` | S14 | 42 | 43.02% | 43.26% | 39.60% | 6.00% | 4.13% | 13.88664 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-no-fair__policy-server__utility-server__variant-server-no-fair` | S14 | 42 | 43.41% | 43.68% | 39.70% | 4.00% | 4.25% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-no-mass__policy-server__utility-server__variant-server-no-mass` | S14 | 42 | 43.41% | 43.68% | 39.70% | 4.00% | 4.25% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-no-match__policy-server__utility-server__variant-server-no-match` | S14 | 42 | 43.41% | 43.68% | 39.70% | 4.00% | 4.25% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-no-retention__policy-server__utility-server__variant-server-no-retention` | S14 | 42 | 43.41% | 43.68% | 39.70% | 4.00% | 4.25% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-proxy__policy-server__utility-server__variant-server-proxy` | S14 | 42 | 42.49% | 44.34% | 37.85% | 4.00% | 3.60% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-skip2__policy-server__utility-server__variant-server-skip2` | S14 | 42 | 42.84% | 44.00% | 38.50% | 3.00% | 3.65% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-small-sketch__policy-server__utility-server__variant-server-small-sketch` | S14 | 42 | 43.41% | 43.68% | 39.70% | 4.00% | 4.25% | 13.88126 | 60.80% | 3.04000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S14 | `random-skip2` | 1 | 41.690 ± — | 42.920 ± — | 3.725 ± — | 13.880 ± — |
| S14 | `random-skip8` | 1 | 41.190 ± — | 42.120 ± — | 4.500 ± — | 13.880 ± — |
| S14 | `server-adaptive-precision` | 1 | 43.410 ± — | 43.680 ± — | 4.250 ± — | 13.884 ± — |
| S14 | `server-fp16` | 1 | 43.020 ± — | 43.260 ± — | 4.125 ± — | 13.882 ± — |
| S14 | `server-int8` | 1 | 43.410 ± — | 43.680 ± — | 4.250 ± — | 13.881 ± — |
| S14 | `server-large-sketch` | 1 | 43.020 ± — | 43.260 ± — | 4.125 ± — | 13.887 ± — |
| S14 | `server-no-fair` | 1 | 43.410 ± — | 43.680 ± — | 4.250 ± — | 13.884 ± — |
| S14 | `server-no-mass` | 1 | 43.410 ± — | 43.680 ± — | 4.250 ± — | 13.884 ± — |
| S14 | `server-no-match` | 1 | 43.410 ± — | 43.680 ± — | 4.250 ± — | 13.884 ± — |
| S14 | `server-no-retention` | 1 | 43.410 ± — | 43.680 ± — | 4.250 ± — | 13.884 ± — |
| S14 | `server-proxy` | 1 | 42.490 ± — | 44.340 ± — | 3.600 ± — | 13.884 ± — |
| S14 | `server-skip2` | 1 | 42.840 ± — | 44.000 ± — | 3.650 ± — | 13.884 ± — |
| S14 | `server-small-sketch` | 1 | 43.410 ± — | 43.680 ± — | 4.250 ± — | 13.881 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S14 | `random-skip2` | 1 | 41.69 ± — [41.69, 41.69] | 42.92 ± — [42.92, 42.92] | 40.60 ± — [40.60, 40.60] | 3.00 ± — [3.00, 3.00] | 3.72 ± — [3.72, 3.72] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `random-skip8` | 1 | 41.19 ± — [41.19, 41.19] | 42.12 ± — [42.12, 42.12] | 38.30 ± — [38.30, 38.30] | 1.00 ± — [1.00, 1.00] | 4.50 ± — [4.50, 4.50] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-adaptive-precision` | 1 | 43.41 ± — [43.41, 43.41] | 43.68 ± — [43.68, 43.68] | 39.70 ± — [39.70, 39.70] | 4.00 ± — [4.00, 4.00] | 4.25 ± — [4.25, 4.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-fp16` | 1 | 43.02 ± — [43.02, 43.02] | 43.26 ± — [43.26, 43.26] | 39.60 ± — [39.60, 39.60] | 6.00 ± — [6.00, 6.00] | 4.13 ± — [4.13, 4.13] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-int8` | 1 | 43.41 ± — [43.41, 43.41] | 43.68 ± — [43.68, 43.68] | 39.70 ± — [39.70, 39.70] | 4.00 ± — [4.00, 4.00] | 4.25 ± — [4.25, 4.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-large-sketch` | 1 | 43.02 ± — [43.02, 43.02] | 43.26 ± — [43.26, 43.26] | 39.60 ± — [39.60, 39.60] | 6.00 ± — [6.00, 6.00] | 4.13 ± — [4.13, 4.13] | 13.89 ± — [13.89, 13.89] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-no-fair` | 1 | 43.41 ± — [43.41, 43.41] | 43.68 ± — [43.68, 43.68] | 39.70 ± — [39.70, 39.70] | 4.00 ± — [4.00, 4.00] | 4.25 ± — [4.25, 4.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-no-mass` | 1 | 43.41 ± — [43.41, 43.41] | 43.68 ± — [43.68, 43.68] | 39.70 ± — [39.70, 39.70] | 4.00 ± — [4.00, 4.00] | 4.25 ± — [4.25, 4.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-no-match` | 1 | 43.41 ± — [43.41, 43.41] | 43.68 ± — [43.68, 43.68] | 39.70 ± — [39.70, 39.70] | 4.00 ± — [4.00, 4.00] | 4.25 ± — [4.25, 4.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-no-retention` | 1 | 43.41 ± — [43.41, 43.41] | 43.68 ± — [43.68, 43.68] | 39.70 ± — [39.70, 39.70] | 4.00 ± — [4.00, 4.00] | 4.25 ± — [4.25, 4.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-proxy` | 1 | 42.49 ± — [42.49, 42.49] | 44.34 ± — [44.34, 44.34] | 37.85 ± — [37.85, 37.85] | 4.00 ± — [4.00, 4.00] | 3.60 ± — [3.60, 3.60] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-skip2` | 1 | 42.84 ± — [42.84, 42.84] | 44.00 ± — [44.00, 44.00] | 38.50 ± — [38.50, 38.50] | 3.00 ± — [3.00, 3.00] | 3.65 ± — [3.65, 3.65] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server-small-sketch` | 1 | 43.41 ± — [43.41, 43.41] | 43.68 ± — [43.68, 43.68] | 39.70 ± — [39.70, 39.70] | 4.00 ± — [4.00, 4.00] | 4.25 ± — [4.25, 4.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |

