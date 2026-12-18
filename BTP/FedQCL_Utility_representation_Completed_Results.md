# Represented-mass aggregation

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 38 verified training trajectories. **Stage:** `representation`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Test whether a selected client can represent part of omitted clients’ current sample mass when delivered class and gradient evidence passes a discrepancy rule. Server and peer variants vary k across settings.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-rmp-peer-k1__policy-peer__utility-peer__variant-rmp-peer-k1` | S04 | 42 | 31.93% | 31.92% | 29.75% | 0.00% | 6.72% | 5.08958 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-rmp-peer-k2__policy-peer__utility-peer__variant-rmp-peer-k2` | S04 | 42 | 38.98% | 39.14% | 36.25% | 2.00% | 6.80% | 9.49169 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-rmp-peer-k3__policy-peer__utility-peer__variant-rmp-peer-k3` | S04 | 42 | 42.72% | 43.82% | 38.60% | 7.00% | 3.35% | 13.89379 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-rmp-peer-k4__policy-peer__utility-peer__variant-rmp-peer-k4` | S04 | 42 | 42.64% | 43.38% | 39.60% | 6.00% | 4.70% | 18.29590 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-rmp-peer-k5__policy-peer__utility-peer__variant-rmp-peer-k5` | S04 | 42 | 44.64% | 44.48% | 41.30% | 3.00% | 4.40% | 22.69800 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-rmp-server-k1__policy-server__utility-server__variant-rmp-server-k1` | S04 | 42 | 31.93% | 31.92% | 29.75% | 0.00% | 6.72% | 5.07936 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-rmp-server-k2__policy-server__utility-server__variant-rmp-server-k2` | S04 | 42 | 38.83% | 38.28% | 37.60% | 0.00% | 6.47% | 9.48146 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-rmp-server-k3__policy-server__utility-server__variant-rmp-server-k3` | S04 | 42 | 42.72% | 43.82% | 38.60% | 7.00% | 3.35% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-rmp-server-k4__policy-server__utility-server__variant-rmp-server-k4` | S04 | 42 | 42.64% | 43.38% | 39.60% | 6.00% | 4.70% | 18.28567 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-rmp-server-k5__policy-server__utility-server__variant-rmp-server-k5` | S04 | 42 | 44.75% | 44.30% | 41.90% | 7.00% | 5.03% | 22.68778 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-rmp-peer-k1__policy-peer__utility-peer__variant-rmp-peer-k1` | S14 | 42 | 35.67% | 35.92% | 31.05% | 0.00% | 3.95% | 5.08956 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-rmp-peer-k2__policy-peer__utility-peer__variant-rmp-peer-k2` | S14 | 42 | 42.25% | 42.08% | 38.20% | 4.00% | 3.35% | 9.49167 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-rmp-peer-k3__policy-peer__utility-peer__variant-rmp-peer-k3` | S14 | 42 | 43.02% | 43.26% | 39.60% | 6.00% | 4.13% | 13.89378 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-rmp-peer-k4__policy-peer__utility-peer__variant-rmp-peer-k4` | S14 | 42 | 43.72% | 44.64% | 40.05% | 6.00% | 3.82% | 18.29589 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-rmp-peer-k5__policy-peer__utility-peer__variant-rmp-peer-k5` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.69799 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-rmp-server-k1__policy-server__utility-server__variant-rmp-server-k1` | S14 | 42 | 35.67% | 35.92% | 31.05% | 0.00% | 3.95% | 5.07935 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-rmp-server-k2__policy-server__utility-server__variant-rmp-server-k2` | S14 | 42 | 42.25% | 42.08% | 38.20% | 4.00% | 3.35% | 9.48146 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-rmp-server-k3__policy-server__utility-server__variant-rmp-server-k3` | S14 | 42 | 43.31% | 43.02% | 38.80% | 4.00% | 4.90% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-rmp-server-k4__policy-server__utility-server__variant-rmp-server-k4` | S14 | 42 | 43.72% | 44.64% | 40.05% | 6.00% | 3.82% | 18.28567 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-rmp-server-k5__policy-server__utility-server__variant-rmp-server-k5` | S14 | 42 | 45.01% | 44.54% | 41.15% | 5.00% | 3.75% | 22.68777 | 100.00% | 5.00000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__selection-rmp-peer-k1__policy-peer__utility-peer__variant-rmp-peer-k1` | S14N10 | 42 | 30.44% | 30.46% | 26.70% | 0.00% | 3.42% | 5.81041 | 11.80% | 1.18000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-2__fresh-start__selection-rmp-peer-k2__policy-peer__utility-peer__variant-rmp-peer-k2` | S14N10 | 42 | 38.45% | 38.66% | 36.60% | 5.00% | 2.50% | 10.21256 | 21.60% | 2.16000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-3__fresh-start__selection-rmp-peer-k3__policy-peer__utility-peer__variant-rmp-peer-k3` | S14N10 | 42 | 38.77% | 39.54% | 37.65% | 4.00% | 4.38% | 14.61467 | 31.40% | 3.14000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-4__fresh-start__selection-rmp-peer-k4__policy-peer__utility-peer__variant-rmp-peer-k4` | S14N10 | 42 | 38.64% | 38.36% | 37.60% | 2.00% | 4.12% | 19.01679 | 41.20% | 4.12000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-5__fresh-start__selection-rmp-peer-k5__policy-peer__utility-peer__variant-rmp-peer-k5` | S14N10 | 42 | 40.54% | 40.46% | 38.35% | 3.00% | 3.05% | 23.41889 | 51.00% | 5.10000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-6__fresh-start__selection-rmp-peer-k6__policy-peer__utility-peer__variant-rmp-peer-k6` | S14N10 | 42 | 40.58% | 39.94% | 39.50% | 6.00% | 4.42% | 27.82100 | 60.80% | 6.08000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-7__fresh-start__selection-rmp-peer-k7__policy-peer__utility-peer__variant-rmp-peer-k7` | S14N10 | 42 | 41.34% | 40.82% | 39.70% | 1.00% | 3.75% | 32.22311 | 70.60% | 7.06000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-8__fresh-start__selection-rmp-peer-k8__policy-peer__utility-peer__variant-rmp-peer-k8` | S14N10 | 42 | 41.06% | 40.54% | 39.55% | 7.00% | 4.98% | 36.62522 | 80.40% | 8.04000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__selection-rmp-server-k1__policy-server__utility-server__variant-rmp-server-k1` | S14N10 | 42 | 30.91% | 31.40% | 26.20% | 0.00% | 2.55% | 5.75658 | 11.80% | 1.18000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-10__fresh-start__selection-rmp-server-k10__policy-server__utility-server__variant-rmp-server-k10` | S14N10 | 42 | 41.29% | 40.96% | 39.40% | 6.00% | 3.70% | 45.37552 | 100.00% | 10.00000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-2__fresh-start__selection-rmp-server-k2__policy-server__utility-server__variant-rmp-server-k2` | S14N10 | 42 | 38.51% | 37.12% | 37.30% | 5.00% | 3.60% | 10.15869 | 21.60% | 2.16000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-3__fresh-start__selection-rmp-server-k3__policy-server__utility-server__variant-rmp-server-k3` | S14N10 | 42 | 38.76% | 39.26% | 38.00% | 2.00% | 3.07% | 14.56079 | 31.40% | 3.14000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-4__fresh-start__selection-rmp-server-k4__policy-server__utility-server__variant-rmp-server-k4` | S14N10 | 42 | 39.91% | 37.88% | 37.65% | 4.00% | 3.50% | 18.96290 | 41.20% | 4.12000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-5__fresh-start__selection-rmp-server-k5__policy-server__utility-server__variant-rmp-server-k5` | S14N10 | 42 | 40.20% | 40.42% | 39.20% | 5.00% | 3.33% | 23.36500 | 51.00% | 5.10000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-6__fresh-start__selection-rmp-server-k6__policy-server__utility-server__variant-rmp-server-k6` | S14N10 | 42 | 40.85% | 40.86% | 39.55% | 6.00% | 2.92% | 27.76710 | 60.80% | 6.08000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-7__fresh-start__selection-rmp-server-k7__policy-server__utility-server__variant-rmp-server-k7` | S14N10 | 42 | 41.34% | 40.82% | 39.70% | 1.00% | 3.75% | 32.16921 | 70.60% | 7.06000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-8__fresh-start__selection-rmp-server-k8__policy-server__utility-server__variant-rmp-server-k8` | S14N10 | 42 | 41.12% | 41.16% | 39.55% | 5.00% | 3.55% | 36.57131 | 80.40% | 8.04000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-9__fresh-start__selection-rmp-server-k9__policy-server__utility-server__variant-rmp-server-k9` | S14N10 | 42 | 40.91% | 40.46% | 39.70% | 1.00% | 3.82% | 40.97342 | 90.20% | 9.02000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S04 | `rmp-peer-k1` | 1 | 31.930 ± — | 31.920 ± — | 6.725 ± — | 5.090 ± — |
| S04 | `rmp-peer-k2` | 1 | 38.980 ± — | 39.140 ± — | 6.800 ± — | 9.492 ± — |
| S04 | `rmp-peer-k3` | 1 | 42.720 ± — | 43.820 ± — | 3.350 ± — | 13.894 ± — |
| S04 | `rmp-peer-k4` | 1 | 42.640 ± — | 43.380 ± — | 4.700 ± — | 18.296 ± — |
| S04 | `rmp-peer-k5` | 1 | 44.640 ± — | 44.480 ± — | 4.400 ± — | 22.698 ± — |
| S04 | `rmp-server-k1` | 1 | 31.930 ± — | 31.920 ± — | 6.725 ± — | 5.079 ± — |
| S04 | `rmp-server-k2` | 1 | 38.830 ± — | 38.280 ± — | 6.475 ± — | 9.481 ± — |
| S04 | `rmp-server-k3` | 1 | 42.720 ± — | 43.820 ± — | 3.350 ± — | 13.884 ± — |
| S04 | `rmp-server-k4` | 1 | 42.640 ± — | 43.380 ± — | 4.700 ± — | 18.286 ± — |
| S04 | `rmp-server-k5` | 1 | 44.750 ± — | 44.300 ± — | 5.025 ± — | 22.688 ± — |
| S14 | `rmp-peer-k1` | 1 | 35.670 ± — | 35.920 ± — | 3.950 ± — | 5.090 ± — |
| S14 | `rmp-peer-k2` | 1 | 42.250 ± — | 42.080 ± — | 3.350 ± — | 9.492 ± — |
| S14 | `rmp-peer-k3` | 1 | 43.020 ± — | 43.260 ± — | 4.125 ± — | 13.894 ± — |
| S14 | `rmp-peer-k4` | 1 | 43.720 ± — | 44.640 ± — | 3.825 ± — | 18.296 ± — |
| S14 | `rmp-peer-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.698 ± — |
| S14 | `rmp-server-k1` | 1 | 35.670 ± — | 35.920 ± — | 3.950 ± — | 5.079 ± — |
| S14 | `rmp-server-k2` | 1 | 42.250 ± — | 42.080 ± — | 3.350 ± — | 9.481 ± — |
| S14 | `rmp-server-k3` | 1 | 43.310 ± — | 43.020 ± — | 4.900 ± — | 13.884 ± — |
| S14 | `rmp-server-k4` | 1 | 43.720 ± — | 44.640 ± — | 3.825 ± — | 18.286 ± — |
| S14 | `rmp-server-k5` | 1 | 45.010 ± — | 44.540 ± — | 3.750 ± — | 22.688 ± — |
| S14N10 | `rmp-peer-k1` | 1 | 30.440 ± — | 30.460 ± — | 3.425 ± — | 5.810 ± — |
| S14N10 | `rmp-peer-k2` | 1 | 38.450 ± — | 38.660 ± — | 2.500 ± — | 10.213 ± — |
| S14N10 | `rmp-peer-k3` | 1 | 38.770 ± — | 39.540 ± — | 4.375 ± — | 14.615 ± — |
| S14N10 | `rmp-peer-k4` | 1 | 38.640 ± — | 38.360 ± — | 4.125 ± — | 19.017 ± — |
| S14N10 | `rmp-peer-k5` | 1 | 40.540 ± — | 40.460 ± — | 3.050 ± — | 23.419 ± — |
| S14N10 | `rmp-peer-k6` | 1 | 40.580 ± — | 39.940 ± — | 4.425 ± — | 27.821 ± — |
| S14N10 | `rmp-peer-k7` | 1 | 41.340 ± — | 40.820 ± — | 3.750 ± — | 32.223 ± — |
| S14N10 | `rmp-peer-k8` | 1 | 41.060 ± — | 40.540 ± — | 4.975 ± — | 36.625 ± — |
| S14N10 | `rmp-server-k1` | 1 | 30.910 ± — | 31.400 ± — | 2.550 ± — | 5.757 ± — |
| S14N10 | `rmp-server-k10` | 1 | 41.290 ± — | 40.960 ± — | 3.700 ± — | 45.376 ± — |
| S14N10 | `rmp-server-k2` | 1 | 38.510 ± — | 37.120 ± — | 3.600 ± — | 10.159 ± — |
| S14N10 | `rmp-server-k3` | 1 | 38.760 ± — | 39.260 ± — | 3.075 ± — | 14.561 ± — |
| S14N10 | `rmp-server-k4` | 1 | 39.910 ± — | 37.880 ± — | 3.500 ± — | 18.963 ± — |
| S14N10 | `rmp-server-k5` | 1 | 40.200 ± — | 40.420 ± — | 3.325 ± — | 23.365 ± — |
| S14N10 | `rmp-server-k6` | 1 | 40.850 ± — | 40.860 ± — | 2.925 ± — | 27.767 ± — |
| S14N10 | `rmp-server-k7` | 1 | 41.340 ± — | 40.820 ± — | 3.750 ± — | 32.169 ± — |
| S14N10 | `rmp-server-k8` | 1 | 41.120 ± — | 41.160 ± — | 3.550 ± — | 36.571 ± — |
| S14N10 | `rmp-server-k9` | 1 | 40.910 ± — | 40.460 ± — | 3.825 ± — | 40.973 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S04 | `rmp-peer-k1` | 1 | 31.93 ± — [31.93, 31.93] | 31.92 ± — [31.92, 31.92] | 29.75 ± — [29.75, 29.75] | 0.00 ± — [0.00, 0.00] | 6.72 ± — [6.72, 6.72] | 5.09 ± — [5.09, 5.09] | 21.60 ± — [21.60, 21.60] |
| S04 | `rmp-peer-k2` | 1 | 38.98 ± — [38.98, 38.98] | 39.14 ± — [39.14, 39.14] | 36.25 ± — [36.25, 36.25] | 2.00 ± — [2.00, 2.00] | 6.80 ± — [6.80, 6.80] | 9.49 ± — [9.49, 9.49] | 41.20 ± — [41.20, 41.20] |
| S04 | `rmp-peer-k3` | 1 | 42.72 ± — [42.72, 42.72] | 43.82 ± — [43.82, 43.82] | 38.60 ± — [38.60, 38.60] | 7.00 ± — [7.00, 7.00] | 3.35 ± — [3.35, 3.35] | 13.89 ± — [13.89, 13.89] | 60.80 ± — [60.80, 60.80] |
| S04 | `rmp-peer-k4` | 1 | 42.64 ± — [42.64, 42.64] | 43.38 ± — [43.38, 43.38] | 39.60 ± — [39.60, 39.60] | 6.00 ± — [6.00, 6.00] | 4.70 ± — [4.70, 4.70] | 18.30 ± — [18.30, 18.30] | 80.40 ± — [80.40, 80.40] |
| S04 | `rmp-peer-k5` | 1 | 44.64 ± — [44.64, 44.64] | 44.48 ± — [44.48, 44.48] | 41.30 ± — [41.30, 41.30] | 3.00 ± — [3.00, 3.00] | 4.40 ± — [4.40, 4.40] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S04 | `rmp-server-k1` | 1 | 31.93 ± — [31.93, 31.93] | 31.92 ± — [31.92, 31.92] | 29.75 ± — [29.75, 29.75] | 0.00 ± — [0.00, 0.00] | 6.72 ± — [6.72, 6.72] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `rmp-server-k2` | 1 | 38.83 ± — [38.83, 38.83] | 38.28 ± — [38.28, 38.28] | 37.60 ± — [37.60, 37.60] | 0.00 ± — [0.00, 0.00] | 6.47 ± — [6.47, 6.47] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `rmp-server-k3` | 1 | 42.72 ± — [42.72, 42.72] | 43.82 ± — [43.82, 43.82] | 38.60 ± — [38.60, 38.60] | 7.00 ± — [7.00, 7.00] | 3.35 ± — [3.35, 3.35] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `rmp-server-k4` | 1 | 42.64 ± — [42.64, 42.64] | 43.38 ± — [43.38, 43.38] | 39.60 ± — [39.60, 39.60] | 6.00 ± — [6.00, 6.00] | 4.70 ± — [4.70, 4.70] | 18.29 ± — [18.29, 18.29] | 80.40 ± — [80.40, 80.40] |
| S04 | `rmp-server-k5` | 1 | 44.75 ± — [44.75, 44.75] | 44.30 ± — [44.30, 44.30] | 41.90 ± — [41.90, 41.90] | 7.00 ± — [7.00, 7.00] | 5.03 ± — [5.03, 5.03] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S14 | `rmp-peer-k1` | 1 | 35.67 ± — [35.67, 35.67] | 35.92 ± — [35.92, 35.92] | 31.05 ± — [31.05, 31.05] | 0.00 ± — [0.00, 0.00] | 3.95 ± — [3.95, 3.95] | 5.09 ± — [5.09, 5.09] | 21.60 ± — [21.60, 21.60] |
| S14 | `rmp-peer-k2` | 1 | 42.25 ± — [42.25, 42.25] | 42.08 ± — [42.08, 42.08] | 38.20 ± — [38.20, 38.20] | 4.00 ± — [4.00, 4.00] | 3.35 ± — [3.35, 3.35] | 9.49 ± — [9.49, 9.49] | 41.20 ± — [41.20, 41.20] |
| S14 | `rmp-peer-k3` | 1 | 43.02 ± — [43.02, 43.02] | 43.26 ± — [43.26, 43.26] | 39.60 ± — [39.60, 39.60] | 6.00 ± — [6.00, 6.00] | 4.13 ± — [4.13, 4.13] | 13.89 ± — [13.89, 13.89] | 60.80 ± — [60.80, 60.80] |
| S14 | `rmp-peer-k4` | 1 | 43.72 ± — [43.72, 43.72] | 44.64 ± — [44.64, 44.64] | 40.05 ± — [40.05, 40.05] | 6.00 ± — [6.00, 6.00] | 3.82 ± — [3.82, 3.82] | 18.30 ± — [18.30, 18.30] | 80.40 ± — [80.40, 80.40] |
| S14 | `rmp-peer-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S14 | `rmp-server-k1` | 1 | 35.67 ± — [35.67, 35.67] | 35.92 ± — [35.92, 35.92] | 31.05 ± — [31.05, 31.05] | 0.00 ± — [0.00, 0.00] | 3.95 ± — [3.95, 3.95] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `rmp-server-k2` | 1 | 42.25 ± — [42.25, 42.25] | 42.08 ± — [42.08, 42.08] | 38.20 ± — [38.20, 38.20] | 4.00 ± — [4.00, 4.00] | 3.35 ± — [3.35, 3.35] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `rmp-server-k3` | 1 | 43.31 ± — [43.31, 43.31] | 43.02 ± — [43.02, 43.02] | 38.80 ± — [38.80, 38.80] | 4.00 ± — [4.00, 4.00] | 4.90 ± — [4.90, 4.90] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `rmp-server-k4` | 1 | 43.72 ± — [43.72, 43.72] | 44.64 ± — [44.64, 44.64] | 40.05 ± — [40.05, 40.05] | 6.00 ± — [6.00, 6.00] | 3.82 ± — [3.82, 3.82] | 18.29 ± — [18.29, 18.29] | 80.40 ± — [80.40, 80.40] |
| S14 | `rmp-server-k5` | 1 | 45.01 ± — [45.01, 45.01] | 44.54 ± — [44.54, 44.54] | 41.15 ± — [41.15, 41.15] | 5.00 ± — [5.00, 5.00] | 3.75 ± — [3.75, 3.75] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S14N10 | `rmp-peer-k1` | 1 | 30.44 ± — [30.44, 30.44] | 30.46 ± — [30.46, 30.46] | 26.70 ± — [26.70, 26.70] | 0.00 ± — [0.00, 0.00] | 3.42 ± — [3.42, 3.42] | 5.81 ± — [5.81, 5.81] | 11.80 ± — [11.80, 11.80] |
| S14N10 | `rmp-peer-k2` | 1 | 38.45 ± — [38.45, 38.45] | 38.66 ± — [38.66, 38.66] | 36.60 ± — [36.60, 36.60] | 5.00 ± — [5.00, 5.00] | 2.50 ± — [2.50, 2.50] | 10.21 ± — [10.21, 10.21] | 21.60 ± — [21.60, 21.60] |
| S14N10 | `rmp-peer-k3` | 1 | 38.77 ± — [38.77, 38.77] | 39.54 ± — [39.54, 39.54] | 37.65 ± — [37.65, 37.65] | 4.00 ± — [4.00, 4.00] | 4.38 ± — [4.38, 4.38] | 14.61 ± — [14.61, 14.61] | 31.40 ± — [31.40, 31.40] |
| S14N10 | `rmp-peer-k4` | 1 | 38.64 ± — [38.64, 38.64] | 38.36 ± — [38.36, 38.36] | 37.60 ± — [37.60, 37.60] | 2.00 ± — [2.00, 2.00] | 4.12 ± — [4.12, 4.12] | 19.02 ± — [19.02, 19.02] | 41.20 ± — [41.20, 41.20] |
| S14N10 | `rmp-peer-k5` | 1 | 40.54 ± — [40.54, 40.54] | 40.46 ± — [40.46, 40.46] | 38.35 ± — [38.35, 38.35] | 3.00 ± — [3.00, 3.00] | 3.05 ± — [3.05, 3.05] | 23.42 ± — [23.42, 23.42] | 51.00 ± — [51.00, 51.00] |
| S14N10 | `rmp-peer-k6` | 1 | 40.58 ± — [40.58, 40.58] | 39.94 ± — [39.94, 39.94] | 39.50 ± — [39.50, 39.50] | 6.00 ± — [6.00, 6.00] | 4.42 ± — [4.42, 4.42] | 27.82 ± — [27.82, 27.82] | 60.80 ± — [60.80, 60.80] |
| S14N10 | `rmp-peer-k7` | 1 | 41.34 ± — [41.34, 41.34] | 40.82 ± — [40.82, 40.82] | 39.70 ± — [39.70, 39.70] | 1.00 ± — [1.00, 1.00] | 3.75 ± — [3.75, 3.75] | 32.22 ± — [32.22, 32.22] | 70.60 ± — [70.60, 70.60] |
| S14N10 | `rmp-peer-k8` | 1 | 41.06 ± — [41.06, 41.06] | 40.54 ± — [40.54, 40.54] | 39.55 ± — [39.55, 39.55] | 7.00 ± — [7.00, 7.00] | 4.98 ± — [4.98, 4.98] | 36.63 ± — [36.63, 36.63] | 80.40 ± — [80.40, 80.40] |
| S14N10 | `rmp-server-k1` | 1 | 30.91 ± — [30.91, 30.91] | 31.40 ± — [31.40, 31.40] | 26.20 ± — [26.20, 26.20] | 0.00 ± — [0.00, 0.00] | 2.55 ± — [2.55, 2.55] | 5.76 ± — [5.76, 5.76] | 11.80 ± — [11.80, 11.80] |
| S14N10 | `rmp-server-k10` | 1 | 41.29 ± — [41.29, 41.29] | 40.96 ± — [40.96, 40.96] | 39.40 ± — [39.40, 39.40] | 6.00 ± — [6.00, 6.00] | 3.70 ± — [3.70, 3.70] | 45.38 ± — [45.38, 45.38] | 100.00 ± — [100.00, 100.00] |
| S14N10 | `rmp-server-k2` | 1 | 38.51 ± — [38.51, 38.51] | 37.12 ± — [37.12, 37.12] | 37.30 ± — [37.30, 37.30] | 5.00 ± — [5.00, 5.00] | 3.60 ± — [3.60, 3.60] | 10.16 ± — [10.16, 10.16] | 21.60 ± — [21.60, 21.60] |
| S14N10 | `rmp-server-k3` | 1 | 38.76 ± — [38.76, 38.76] | 39.26 ± — [39.26, 39.26] | 38.00 ± — [38.00, 38.00] | 2.00 ± — [2.00, 2.00] | 3.07 ± — [3.07, 3.07] | 14.56 ± — [14.56, 14.56] | 31.40 ± — [31.40, 31.40] |
| S14N10 | `rmp-server-k4` | 1 | 39.91 ± — [39.91, 39.91] | 37.88 ± — [37.88, 37.88] | 37.65 ± — [37.65, 37.65] | 4.00 ± — [4.00, 4.00] | 3.50 ± — [3.50, 3.50] | 18.96 ± — [18.96, 18.96] | 41.20 ± — [41.20, 41.20] |
| S14N10 | `rmp-server-k5` | 1 | 40.20 ± — [40.20, 40.20] | 40.42 ± — [40.42, 40.42] | 39.20 ± — [39.20, 39.20] | 5.00 ± — [5.00, 5.00] | 3.33 ± — [3.33, 3.33] | 23.36 ± — [23.36, 23.36] | 51.00 ± — [51.00, 51.00] |
| S14N10 | `rmp-server-k6` | 1 | 40.85 ± — [40.85, 40.85] | 40.86 ± — [40.86, 40.86] | 39.55 ± — [39.55, 39.55] | 6.00 ± — [6.00, 6.00] | 2.92 ± — [2.92, 2.92] | 27.77 ± — [27.77, 27.77] | 60.80 ± — [60.80, 60.80] |
| S14N10 | `rmp-server-k7` | 1 | 41.34 ± — [41.34, 41.34] | 40.82 ± — [40.82, 40.82] | 39.70 ± — [39.70, 39.70] | 1.00 ± — [1.00, 1.00] | 3.75 ± — [3.75, 3.75] | 32.17 ± — [32.17, 32.17] | 70.60 ± — [70.60, 70.60] |
| S14N10 | `rmp-server-k8` | 1 | 41.12 ± — [41.12, 41.12] | 41.16 ± — [41.16, 41.16] | 39.55 ± — [39.55, 39.55] | 5.00 ± — [5.00, 5.00] | 3.55 ± — [3.55, 3.55] | 36.57 ± — [36.57, 36.57] | 80.40 ± — [80.40, 80.40] |
| S14N10 | `rmp-server-k9` | 1 | 40.91 ± — [40.91, 40.91] | 40.46 ± — [40.46, 40.46] | 39.70 ± — [39.70, 39.70] | 1.00 ± — [1.00, 1.00] | 3.82 ± — [3.82, 3.82] | 40.97 ± — [40.97, 40.97] | 90.20 ± — [90.20, 90.20] |

