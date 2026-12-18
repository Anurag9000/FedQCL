# Bounded profile search on development seed

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 22 verified training trajectories. **Stage:** `tuning`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Compare 11 preregistered profiles on S04/S14 seed 42. This is a bounded validation-oriented profile search, not exhaustive hyperparameter optimization.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-acquisition__policy-server__utility-server__variant-tune-acquisition` | S04 | 42 | 43.93% | 43.58% | 40.20% | 5.00% | 3.57% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-fair__policy-server__utility-server__variant-tune-fair` | S04 | 42 | 43.93% | 43.58% | 40.20% | 5.00% | 3.57% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-geometry__policy-server__utility-server__variant-tune-geometry` | S04 | 42 | 42.81% | 42.58% | 39.85% | 4.00% | 5.07% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-joint-tuned__policy-server__utility-server__variant-tune-joint-tuned` | S04 | 42 | 42.81% | 42.58% | 39.85% | 4.00% | 5.07% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-retention__policy-server__utility-server__variant-tune-retention` | S04 | 42 | 43.93% | 43.58% | 40.20% | 5.00% | 3.57% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-full__policy-server__utility-server__variant-tune-rmp-full` | S04 | 42 | 43.93% | 43.58% | 40.20% | 5.00% | 3.57% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-half__policy-server__utility-server__variant-tune-rmp-half` | S04 | 42 | 43.09% | 42.94% | 38.75% | 6.00% | 4.80% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy__policy-server__utility-server__variant-tune-rmp-proxy` | S04 | 42 | 42.99% | 43.36% | 39.80% | 4.00% | 3.25% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-broad__policy-server__utility-server__variant-tune-rmp-proxy-broad` | S04 | 42 | 42.71% | 43.02% | 38.55% | 6.00% | 3.75% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-strict__policy-server__utility-server__variant-tune-rmp-proxy-strict` | S04 | 42 | 42.99% | 43.36% | 39.80% | 4.00% | 3.25% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-retention__policy-server__utility-server__variant-tune-rmp-retention` | S04 | 42 | 43.93% | 43.58% | 40.20% | 5.00% | 3.57% | 13.88357 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-acquisition__policy-server__utility-server__variant-tune-acquisition` | S14 | 42 | 43.31% | 43.02% | 38.80% | 4.00% | 4.90% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-fair__policy-server__utility-server__variant-tune-fair` | S14 | 42 | 43.31% | 43.02% | 38.80% | 4.00% | 4.90% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-geometry__policy-server__utility-server__variant-tune-geometry` | S14 | 42 | 44.07% | 43.72% | 40.90% | 5.00% | 4.38% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-joint-tuned__policy-server__utility-server__variant-tune-joint-tuned` | S14 | 42 | 43.34% | 43.98% | 38.45% | 7.00% | 3.75% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-retention__policy-server__utility-server__variant-tune-retention` | S14 | 42 | 43.41% | 43.68% | 39.70% | 4.00% | 4.25% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-full__policy-server__utility-server__variant-tune-rmp-full` | S14 | 42 | 43.41% | 43.68% | 39.70% | 4.00% | 4.25% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-half__policy-server__utility-server__variant-tune-rmp-half` | S14 | 42 | 43.02% | 43.26% | 39.60% | 6.00% | 4.13% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy__policy-server__utility-server__variant-tune-rmp-proxy` | S14 | 42 | 42.49% | 44.34% | 37.85% | 4.00% | 3.60% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-broad__policy-server__utility-server__variant-tune-rmp-proxy-broad` | S14 | 42 | 43.32% | 42.96% | 40.45% | 4.00% | 5.00% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-strict__policy-server__utility-server__variant-tune-rmp-proxy-strict` | S14 | 42 | 42.49% | 44.34% | 37.85% | 4.00% | 3.60% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-retention__policy-server__utility-server__variant-tune-rmp-retention` | S14 | 42 | 43.31% | 43.02% | 38.80% | 4.00% | 4.90% | 13.88356 | 60.80% | 3.04000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S04 | `tune-acquisition` | 1 | 43.930 ± — | 43.580 ± — | 3.575 ± — | 13.884 ± — |
| S04 | `tune-fair` | 1 | 43.930 ± — | 43.580 ± — | 3.575 ± — | 13.884 ± — |
| S04 | `tune-geometry` | 1 | 42.810 ± — | 42.580 ± — | 5.075 ± — | 13.884 ± — |
| S04 | `tune-joint-tuned` | 1 | 42.810 ± — | 42.580 ± — | 5.075 ± — | 13.884 ± — |
| S04 | `tune-retention` | 1 | 43.930 ± — | 43.580 ± — | 3.575 ± — | 13.884 ± — |
| S04 | `tune-rmp-full` | 1 | 43.930 ± — | 43.580 ± — | 3.575 ± — | 13.884 ± — |
| S04 | `tune-rmp-half` | 1 | 43.090 ± — | 42.940 ± — | 4.800 ± — | 13.884 ± — |
| S04 | `tune-rmp-proxy` | 1 | 42.990 ± — | 43.360 ± — | 3.250 ± — | 13.884 ± — |
| S04 | `tune-rmp-proxy-broad` | 1 | 42.710 ± — | 43.020 ± — | 3.750 ± — | 13.884 ± — |
| S04 | `tune-rmp-proxy-strict` | 1 | 42.990 ± — | 43.360 ± — | 3.250 ± — | 13.884 ± — |
| S04 | `tune-rmp-retention` | 1 | 43.930 ± — | 43.580 ± — | 3.575 ± — | 13.884 ± — |
| S14 | `tune-acquisition` | 1 | 43.310 ± — | 43.020 ± — | 4.900 ± — | 13.884 ± — |
| S14 | `tune-fair` | 1 | 43.310 ± — | 43.020 ± — | 4.900 ± — | 13.884 ± — |
| S14 | `tune-geometry` | 1 | 44.070 ± — | 43.720 ± — | 4.375 ± — | 13.884 ± — |
| S14 | `tune-joint-tuned` | 1 | 43.340 ± — | 43.980 ± — | 3.750 ± — | 13.884 ± — |
| S14 | `tune-retention` | 1 | 43.410 ± — | 43.680 ± — | 4.250 ± — | 13.884 ± — |
| S14 | `tune-rmp-full` | 1 | 43.410 ± — | 43.680 ± — | 4.250 ± — | 13.884 ± — |
| S14 | `tune-rmp-half` | 1 | 43.020 ± — | 43.260 ± — | 4.125 ± — | 13.884 ± — |
| S14 | `tune-rmp-proxy` | 1 | 42.490 ± — | 44.340 ± — | 3.600 ± — | 13.884 ± — |
| S14 | `tune-rmp-proxy-broad` | 1 | 43.320 ± — | 42.960 ± — | 5.000 ± — | 13.884 ± — |
| S14 | `tune-rmp-proxy-strict` | 1 | 42.490 ± — | 44.340 ± — | 3.600 ± — | 13.884 ± — |
| S14 | `tune-rmp-retention` | 1 | 43.310 ± — | 43.020 ± — | 4.900 ± — | 13.884 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S04 | `tune-acquisition` | 1 | 43.93 ± — [43.93, 43.93] | 43.58 ± — [43.58, 43.58] | 40.20 ± — [40.20, 40.20] | 5.00 ± — [5.00, 5.00] | 3.57 ± — [3.57, 3.57] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-fair` | 1 | 43.93 ± — [43.93, 43.93] | 43.58 ± — [43.58, 43.58] | 40.20 ± — [40.20, 40.20] | 5.00 ± — [5.00, 5.00] | 3.57 ± — [3.57, 3.57] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-geometry` | 1 | 42.81 ± — [42.81, 42.81] | 42.58 ± — [42.58, 42.58] | 39.85 ± — [39.85, 39.85] | 4.00 ± — [4.00, 4.00] | 5.07 ± — [5.07, 5.07] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-joint-tuned` | 1 | 42.81 ± — [42.81, 42.81] | 42.58 ± — [42.58, 42.58] | 39.85 ± — [39.85, 39.85] | 4.00 ± — [4.00, 4.00] | 5.07 ± — [5.07, 5.07] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-retention` | 1 | 43.93 ± — [43.93, 43.93] | 43.58 ± — [43.58, 43.58] | 40.20 ± — [40.20, 40.20] | 5.00 ± — [5.00, 5.00] | 3.57 ± — [3.57, 3.57] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-rmp-full` | 1 | 43.93 ± — [43.93, 43.93] | 43.58 ± — [43.58, 43.58] | 40.20 ± — [40.20, 40.20] | 5.00 ± — [5.00, 5.00] | 3.57 ± — [3.57, 3.57] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-rmp-half` | 1 | 43.09 ± — [43.09, 43.09] | 42.94 ± — [42.94, 42.94] | 38.75 ± — [38.75, 38.75] | 6.00 ± — [6.00, 6.00] | 4.80 ± — [4.80, 4.80] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-rmp-proxy` | 1 | 42.99 ± — [42.99, 42.99] | 43.36 ± — [43.36, 43.36] | 39.80 ± — [39.80, 39.80] | 4.00 ± — [4.00, 4.00] | 3.25 ± — [3.25, 3.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-rmp-proxy-broad` | 1 | 42.71 ± — [42.71, 42.71] | 43.02 ± — [43.02, 43.02] | 38.55 ± — [38.55, 38.55] | 6.00 ± — [6.00, 6.00] | 3.75 ± — [3.75, 3.75] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-rmp-proxy-strict` | 1 | 42.99 ± — [42.99, 42.99] | 43.36 ± — [43.36, 43.36] | 39.80 ± — [39.80, 39.80] | 4.00 ± — [4.00, 4.00] | 3.25 ± — [3.25, 3.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-rmp-retention` | 1 | 43.93 ± — [43.93, 43.93] | 43.58 ± — [43.58, 43.58] | 40.20 ± — [40.20, 40.20] | 5.00 ± — [5.00, 5.00] | 3.57 ± — [3.57, 3.57] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-acquisition` | 1 | 43.31 ± — [43.31, 43.31] | 43.02 ± — [43.02, 43.02] | 38.80 ± — [38.80, 38.80] | 4.00 ± — [4.00, 4.00] | 4.90 ± — [4.90, 4.90] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-fair` | 1 | 43.31 ± — [43.31, 43.31] | 43.02 ± — [43.02, 43.02] | 38.80 ± — [38.80, 38.80] | 4.00 ± — [4.00, 4.00] | 4.90 ± — [4.90, 4.90] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-geometry` | 1 | 44.07 ± — [44.07, 44.07] | 43.72 ± — [43.72, 43.72] | 40.90 ± — [40.90, 40.90] | 5.00 ± — [5.00, 5.00] | 4.38 ± — [4.38, 4.38] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-joint-tuned` | 1 | 43.34 ± — [43.34, 43.34] | 43.98 ± — [43.98, 43.98] | 38.45 ± — [38.45, 38.45] | 7.00 ± — [7.00, 7.00] | 3.75 ± — [3.75, 3.75] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-retention` | 1 | 43.41 ± — [43.41, 43.41] | 43.68 ± — [43.68, 43.68] | 39.70 ± — [39.70, 39.70] | 4.00 ± — [4.00, 4.00] | 4.25 ± — [4.25, 4.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-rmp-full` | 1 | 43.41 ± — [43.41, 43.41] | 43.68 ± — [43.68, 43.68] | 39.70 ± — [39.70, 39.70] | 4.00 ± — [4.00, 4.00] | 4.25 ± — [4.25, 4.25] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-rmp-half` | 1 | 43.02 ± — [43.02, 43.02] | 43.26 ± — [43.26, 43.26] | 39.60 ± — [39.60, 39.60] | 6.00 ± — [6.00, 6.00] | 4.13 ± — [4.13, 4.13] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-rmp-proxy` | 1 | 42.49 ± — [42.49, 42.49] | 44.34 ± — [44.34, 44.34] | 37.85 ± — [37.85, 37.85] | 4.00 ± — [4.00, 4.00] | 3.60 ± — [3.60, 3.60] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-rmp-proxy-broad` | 1 | 43.32 ± — [43.32, 43.32] | 42.96 ± — [42.96, 42.96] | 40.45 ± — [40.45, 40.45] | 4.00 ± — [4.00, 4.00] | 5.00 ± — [5.00, 5.00] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-rmp-proxy-strict` | 1 | 42.49 ± — [42.49, 42.49] | 44.34 ± — [44.34, 44.34] | 37.85 ± — [37.85, 37.85] | 4.00 ± — [4.00, 4.00] | 3.60 ± — [3.60, 3.60] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-rmp-retention` | 1 | 43.31 ± — [43.31, 43.31] | 43.02 ± — [43.02, 43.02] | 38.80 ± — [38.80, 38.80] | 4.00 ± — [4.00, 4.00] | 4.90 ± — [4.90, 4.90] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |

