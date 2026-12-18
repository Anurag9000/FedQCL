# Independent seed confirmation of all profiles

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 48 verified training trajectories. **Stage:** `tuning-confirmation`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Run the same profile set at seeds 43 and 44, together with random/server controls for seed 44, across S04/S14. These jobs evaluate transfer of seed-42 profile behavior; they do not redefine the chosen profile using held-out test.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-acquisition__policy-server__utility-server__variant-tune-acquisition` | S04 | 43 | 43.96% | 44.94% | 40.25% | 4.00% | 1.78% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-fair__policy-server__utility-server__variant-tune-fair` | S04 | 43 | 43.96% | 44.94% | 40.25% | 4.00% | 1.78% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-geometry__policy-server__utility-server__variant-tune-geometry` | S04 | 43 | 43.47% | 43.90% | 39.90% | 5.00% | 3.30% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-joint-tuned__policy-server__utility-server__variant-tune-joint-tuned` | S04 | 43 | 42.58% | 43.88% | 39.40% | 7.00% | 2.78% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-retention__policy-server__utility-server__variant-tune-retention` | S04 | 43 | 43.47% | 43.90% | 39.90% | 5.00% | 3.30% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-full__policy-server__utility-server__variant-tune-rmp-full` | S04 | 43 | 43.96% | 44.94% | 40.25% | 4.00% | 1.78% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-half__policy-server__utility-server__variant-tune-rmp-half` | S04 | 43 | 43.96% | 44.94% | 40.25% | 4.00% | 1.78% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy__policy-server__utility-server__variant-tune-rmp-proxy` | S04 | 43 | 43.81% | 44.02% | 38.50% | 6.00% | 3.72% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-broad__policy-server__utility-server__variant-tune-rmp-proxy-broad` | S04 | 43 | 42.99% | 42.86% | 39.15% | 7.00% | 3.88% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-strict__policy-server__utility-server__variant-tune-rmp-proxy-strict` | S04 | 43 | 42.67% | 43.42% | 39.85% | 4.00% | 3.58% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-retention__policy-server__utility-server__variant-tune-rmp-retention` | S04 | 43 | 43.47% | 43.90% | 39.90% | 5.00% | 3.30% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S04 | 44 | 43.16% | 43.04% | 39.60% | 3.00% | 4.03% | 13.88020 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S04 | 44 | 42.39% | 43.58% | 38.70% | 5.00% | 3.07% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-acquisition__policy-server__utility-server__variant-tune-acquisition` | S04 | 44 | 43.53% | 43.42% | 40.75% | 5.00% | 3.92% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-fair__policy-server__utility-server__variant-tune-fair` | S04 | 44 | 43.53% | 43.42% | 40.75% | 5.00% | 3.92% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-geometry__policy-server__utility-server__variant-tune-geometry` | S04 | 44 | 43.68% | 44.14% | 41.00% | 3.00% | 3.52% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-joint-tuned__policy-server__utility-server__variant-tune-joint-tuned` | S04 | 44 | 43.68% | 44.14% | 41.00% | 3.00% | 3.52% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-retention__policy-server__utility-server__variant-tune-retention` | S04 | 44 | 43.53% | 43.42% | 40.75% | 5.00% | 3.92% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-full__policy-server__utility-server__variant-tune-rmp-full` | S04 | 44 | 43.53% | 43.42% | 40.75% | 5.00% | 3.92% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-half__policy-server__utility-server__variant-tune-rmp-half` | S04 | 44 | 42.39% | 43.58% | 38.70% | 5.00% | 3.07% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy__policy-server__utility-server__variant-tune-rmp-proxy` | S04 | 44 | 39.40% | 39.86% | 37.80% | 0.00% | 6.73% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-broad__policy-server__utility-server__variant-tune-rmp-proxy-broad` | S04 | 44 | 39.73% | 40.50% | 37.70% | 1.00% | 6.65% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-strict__policy-server__utility-server__variant-tune-rmp-proxy-strict` | S04 | 44 | 39.86% | 39.28% | 38.65% | 2.00% | 7.40% | 13.88357 | 60.80% | 3.04000 |
| `setting-s04__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-retention__policy-server__utility-server__variant-tune-rmp-retention` | S04 | 44 | 42.39% | 43.58% | 38.70% | 5.00% | 3.07% | 13.88357 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-acquisition__policy-server__utility-server__variant-tune-acquisition` | S14 | 43 | 44.00% | 43.98% | 41.95% | 7.00% | 2.75% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-fair__policy-server__utility-server__variant-tune-fair` | S14 | 43 | 44.00% | 43.98% | 41.95% | 7.00% | 2.75% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-geometry__policy-server__utility-server__variant-tune-geometry` | S14 | 43 | 44.00% | 43.98% | 41.95% | 7.00% | 2.75% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-joint-tuned__policy-server__utility-server__variant-tune-joint-tuned` | S14 | 43 | 44.00% | 43.98% | 41.95% | 7.00% | 2.75% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-retention__policy-server__utility-server__variant-tune-retention` | S14 | 43 | 44.00% | 43.98% | 41.95% | 7.00% | 2.75% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-full__policy-server__utility-server__variant-tune-rmp-full` | S14 | 43 | 44.00% | 43.98% | 41.95% | 7.00% | 2.75% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-half__policy-server__utility-server__variant-tune-rmp-half` | S14 | 43 | 44.47% | 43.72% | 41.05% | 7.00% | 4.12% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy__policy-server__utility-server__variant-tune-rmp-proxy` | S14 | 43 | 43.66% | 43.14% | 39.60% | 8.00% | 4.22% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-broad__policy-server__utility-server__variant-tune-rmp-proxy-broad` | S14 | 43 | 43.31% | 42.52% | 39.25% | 11.00% | 4.78% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-strict__policy-server__utility-server__variant-tune-rmp-proxy-strict` | S14 | 43 | 44.55% | 44.00% | 38.75% | 7.00% | 3.23% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-43__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-retention__policy-server__utility-server__variant-tune-rmp-retention` | S14 | 43 | 44.00% | 43.98% | 41.95% | 7.00% | 2.75% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S14 | 44 | 44.53% | 44.64% | 41.75% | 8.00% | 3.75% | 13.88020 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S14 | 44 | 44.12% | 44.44% | 41.35% | 8.00% | 4.12% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-acquisition__policy-server__utility-server__variant-tune-acquisition` | S14 | 44 | 44.14% | 44.52% | 41.40% | 3.00% | 2.77% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-fair__policy-server__utility-server__variant-tune-fair` | S14 | 44 | 44.14% | 44.52% | 41.40% | 3.00% | 2.77% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-geometry__policy-server__utility-server__variant-tune-geometry` | S14 | 44 | 44.12% | 44.44% | 41.35% | 8.00% | 4.12% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-joint-tuned__policy-server__utility-server__variant-tune-joint-tuned` | S14 | 44 | 44.14% | 44.52% | 41.40% | 3.00% | 2.77% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-retention__policy-server__utility-server__variant-tune-retention` | S14 | 44 | 44.14% | 44.52% | 41.40% | 3.00% | 2.77% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-full__policy-server__utility-server__variant-tune-rmp-full` | S14 | 44 | 44.12% | 44.44% | 41.35% | 8.00% | 4.12% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-half__policy-server__utility-server__variant-tune-rmp-half` | S14 | 44 | 44.10% | 44.72% | 40.75% | 7.00% | 3.43% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy__policy-server__utility-server__variant-tune-rmp-proxy` | S14 | 44 | 42.80% | 43.54% | 39.50% | 7.00% | 3.77% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-broad__policy-server__utility-server__variant-tune-rmp-proxy-broad` | S14 | 44 | 43.27% | 43.46% | 39.20% | 6.00% | 4.30% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-proxy-strict__policy-server__utility-server__variant-tune-rmp-proxy-strict` | S14 | 44 | 42.77% | 43.48% | 40.20% | 8.00% | 4.27% | 13.88356 | 60.80% | 3.04000 |
| `setting-s14__seed-44__clients-5__mode-fixed__k-3__fresh-start__selection-tune-rmp-retention__policy-server__utility-server__variant-tune-rmp-retention` | S14 | 44 | 44.10% | 44.72% | 40.75% | 7.00% | 3.43% | 13.88356 | 60.80% | 3.04000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S04 | `random` | 1 | 43.160 ± — | 43.040 ± — | 4.025 ± — | 13.880 ± — |
| S04 | `server` | 1 | 42.390 ± — | 43.580 ± — | 3.075 ± — | 13.884 ± — |
| S04 | `tune-acquisition` | 2 | 43.745 ± 0.304 | 44.180 ± 1.075 | 2.850 ± 1.520 | 13.884 ± 0.000 |
| S04 | `tune-fair` | 2 | 43.745 ± 0.304 | 44.180 ± 1.075 | 2.850 ± 1.520 | 13.884 ± 0.000 |
| S04 | `tune-geometry` | 2 | 43.575 ± 0.148 | 44.020 ± 0.170 | 3.412 ± 0.159 | 13.884 ± 0.000 |
| S04 | `tune-joint-tuned` | 2 | 43.130 ± 0.778 | 44.010 ± 0.184 | 3.150 ± 0.530 | 13.884 ± 0.000 |
| S04 | `tune-retention` | 2 | 43.500 ± 0.042 | 43.660 ± 0.339 | 3.612 ± 0.442 | 13.884 ± 0.000 |
| S04 | `tune-rmp-full` | 2 | 43.745 ± 0.304 | 44.180 ± 1.075 | 2.850 ± 1.520 | 13.884 ± 0.000 |
| S04 | `tune-rmp-half` | 2 | 43.175 ± 1.110 | 44.260 ± 0.962 | 2.425 ± 0.919 | 13.884 ± 0.000 |
| S04 | `tune-rmp-proxy` | 2 | 41.605 ± 3.118 | 41.940 ± 2.942 | 5.225 ± 2.121 | 13.884 ± 0.000 |
| S04 | `tune-rmp-proxy-broad` | 2 | 41.360 ± 2.305 | 41.680 ± 1.669 | 5.263 ± 1.962 | 13.884 ± 0.000 |
| S04 | `tune-rmp-proxy-strict` | 2 | 41.265 ± 1.987 | 41.350 ± 2.927 | 5.488 ± 2.705 | 13.884 ± 0.000 |
| S04 | `tune-rmp-retention` | 2 | 42.930 ± 0.764 | 43.740 ± 0.226 | 3.187 ± 0.159 | 13.884 ± 0.000 |
| S14 | `random` | 1 | 44.530 ± — | 44.640 ± — | 3.750 ± — | 13.880 ± — |
| S14 | `server` | 1 | 44.120 ± — | 44.440 ± — | 4.125 ± — | 13.884 ± — |
| S14 | `tune-acquisition` | 2 | 44.070 ± 0.099 | 44.250 ± 0.382 | 2.762 ± 0.018 | 13.884 ± 0.000 |
| S14 | `tune-fair` | 2 | 44.070 ± 0.099 | 44.250 ± 0.382 | 2.762 ± 0.018 | 13.884 ± 0.000 |
| S14 | `tune-geometry` | 2 | 44.060 ± 0.085 | 44.210 ± 0.325 | 3.437 ± 0.972 | 13.884 ± 0.000 |
| S14 | `tune-joint-tuned` | 2 | 44.070 ± 0.099 | 44.250 ± 0.382 | 2.762 ± 0.018 | 13.884 ± 0.000 |
| S14 | `tune-retention` | 2 | 44.070 ± 0.099 | 44.250 ± 0.382 | 2.762 ± 0.018 | 13.884 ± 0.000 |
| S14 | `tune-rmp-full` | 2 | 44.060 ± 0.085 | 44.210 ± 0.325 | 3.437 ± 0.972 | 13.884 ± 0.000 |
| S14 | `tune-rmp-half` | 2 | 44.285 ± 0.262 | 44.220 ± 0.707 | 3.775 ± 0.495 | 13.884 ± 0.000 |
| S14 | `tune-rmp-proxy` | 2 | 43.230 ± 0.608 | 43.340 ± 0.283 | 4.000 ± 0.318 | 13.884 ± 0.000 |
| S14 | `tune-rmp-proxy-broad` | 2 | 43.290 ± 0.028 | 42.990 ± 0.665 | 4.537 ± 0.336 | 13.884 ± 0.000 |
| S14 | `tune-rmp-proxy-strict` | 2 | 43.660 ± 1.259 | 43.740 ± 0.368 | 3.750 ± 0.742 | 13.884 ± 0.000 |
| S14 | `tune-rmp-retention` | 2 | 44.050 ± 0.071 | 44.350 ± 0.523 | 3.087 ± 0.477 | 13.884 ± 0.000 |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S04 | `random` | 1 | 43.16 ± — [43.16, 43.16] | 43.04 ± — [43.04, 43.04] | 39.60 ± — [39.60, 39.60] | 3.00 ± — [3.00, 3.00] | 4.03 ± — [4.03, 4.03] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `server` | 1 | 42.39 ± — [42.39, 42.39] | 43.58 ± — [43.58, 43.58] | 38.70 ± — [38.70, 38.70] | 5.00 ± — [5.00, 5.00] | 3.07 ± — [3.07, 3.07] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `tune-acquisition` | 2 | 43.74 ± 0.30 [43.53, 43.96] | 44.18 ± 1.07 [43.42, 44.94] | 40.50 ± 0.35 [40.25, 40.75] | 4.50 ± 0.71 [4.00, 5.00] | 2.85 ± 1.52 [1.78, 3.92] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-fair` | 2 | 43.74 ± 0.30 [43.53, 43.96] | 44.18 ± 1.07 [43.42, 44.94] | 40.50 ± 0.35 [40.25, 40.75] | 4.50 ± 0.71 [4.00, 5.00] | 2.85 ± 1.52 [1.78, 3.92] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-geometry` | 2 | 43.57 ± 0.15 [43.47, 43.68] | 44.02 ± 0.17 [43.90, 44.14] | 40.45 ± 0.78 [39.90, 41.00] | 4.00 ± 1.41 [3.00, 5.00] | 3.41 ± 0.16 [3.30, 3.52] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-joint-tuned` | 2 | 43.13 ± 0.78 [42.58, 43.68] | 44.01 ± 0.18 [43.88, 44.14] | 40.20 ± 1.13 [39.40, 41.00] | 5.00 ± 2.83 [3.00, 7.00] | 3.15 ± 0.53 [2.78, 3.52] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-retention` | 2 | 43.50 ± 0.04 [43.47, 43.53] | 43.66 ± 0.34 [43.42, 43.90] | 40.33 ± 0.60 [39.90, 40.75] | 5.00 ± 0.00 [5.00, 5.00] | 3.61 ± 0.44 [3.30, 3.92] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-rmp-full` | 2 | 43.74 ± 0.30 [43.53, 43.96] | 44.18 ± 1.07 [43.42, 44.94] | 40.50 ± 0.35 [40.25, 40.75] | 4.50 ± 0.71 [4.00, 5.00] | 2.85 ± 1.52 [1.78, 3.92] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-rmp-half` | 2 | 43.17 ± 1.11 [42.39, 43.96] | 44.26 ± 0.96 [43.58, 44.94] | 39.48 ± 1.10 [38.70, 40.25] | 4.50 ± 0.71 [4.00, 5.00] | 2.42 ± 0.92 [1.78, 3.07] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-rmp-proxy` | 2 | 41.61 ± 3.12 [39.40, 43.81] | 41.94 ± 2.94 [39.86, 44.02] | 38.15 ± 0.49 [37.80, 38.50] | 3.00 ± 4.24 [0.00, 6.00] | 5.22 ± 2.12 [3.72, 6.73] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-rmp-proxy-broad` | 2 | 41.36 ± 2.31 [39.73, 42.99] | 41.68 ± 1.67 [40.50, 42.86] | 38.42 ± 1.03 [37.70, 39.15] | 4.00 ± 4.24 [1.00, 7.00] | 5.26 ± 1.96 [3.88, 6.65] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-rmp-proxy-strict` | 2 | 41.27 ± 1.99 [39.86, 42.67] | 41.35 ± 2.93 [39.28, 43.42] | 39.25 ± 0.85 [38.65, 39.85] | 3.00 ± 1.41 [2.00, 4.00] | 5.49 ± 2.70 [3.58, 7.40] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S04 | `tune-rmp-retention` | 2 | 42.93 ± 0.76 [42.39, 43.47] | 43.74 ± 0.23 [43.58, 43.90] | 39.30 ± 0.85 [38.70, 39.90] | 5.00 ± 0.00 [5.00, 5.00] | 3.19 ± 0.16 [3.07, 3.30] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `random` | 1 | 44.53 ± — [44.53, 44.53] | 44.64 ± — [44.64, 44.64] | 41.75 ± — [41.75, 41.75] | 8.00 ± — [8.00, 8.00] | 3.75 ± — [3.75, 3.75] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server` | 1 | 44.12 ± — [44.12, 44.12] | 44.44 ± — [44.44, 44.44] | 41.35 ± — [41.35, 41.35] | 8.00 ± — [8.00, 8.00] | 4.12 ± — [4.12, 4.12] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `tune-acquisition` | 2 | 44.07 ± 0.10 [44.00, 44.14] | 44.25 ± 0.38 [43.98, 44.52] | 41.67 ± 0.39 [41.40, 41.95] | 5.00 ± 2.83 [3.00, 7.00] | 2.76 ± 0.02 [2.75, 2.77] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-fair` | 2 | 44.07 ± 0.10 [44.00, 44.14] | 44.25 ± 0.38 [43.98, 44.52] | 41.67 ± 0.39 [41.40, 41.95] | 5.00 ± 2.83 [3.00, 7.00] | 2.76 ± 0.02 [2.75, 2.77] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-geometry` | 2 | 44.06 ± 0.08 [44.00, 44.12] | 44.21 ± 0.33 [43.98, 44.44] | 41.65 ± 0.42 [41.35, 41.95] | 7.50 ± 0.71 [7.00, 8.00] | 3.44 ± 0.97 [2.75, 4.12] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-joint-tuned` | 2 | 44.07 ± 0.10 [44.00, 44.14] | 44.25 ± 0.38 [43.98, 44.52] | 41.67 ± 0.39 [41.40, 41.95] | 5.00 ± 2.83 [3.00, 7.00] | 2.76 ± 0.02 [2.75, 2.77] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-retention` | 2 | 44.07 ± 0.10 [44.00, 44.14] | 44.25 ± 0.38 [43.98, 44.52] | 41.67 ± 0.39 [41.40, 41.95] | 5.00 ± 2.83 [3.00, 7.00] | 2.76 ± 0.02 [2.75, 2.77] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-rmp-full` | 2 | 44.06 ± 0.08 [44.00, 44.12] | 44.21 ± 0.33 [43.98, 44.44] | 41.65 ± 0.42 [41.35, 41.95] | 7.50 ± 0.71 [7.00, 8.00] | 3.44 ± 0.97 [2.75, 4.12] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-rmp-half` | 2 | 44.28 ± 0.26 [44.10, 44.47] | 44.22 ± 0.71 [43.72, 44.72] | 40.90 ± 0.21 [40.75, 41.05] | 7.00 ± 0.00 [7.00, 7.00] | 3.77 ± 0.49 [3.43, 4.12] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-rmp-proxy` | 2 | 43.23 ± 0.61 [42.80, 43.66] | 43.34 ± 0.28 [43.14, 43.54] | 39.55 ± 0.07 [39.50, 39.60] | 7.50 ± 0.71 [7.00, 8.00] | 4.00 ± 0.32 [3.77, 4.22] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-rmp-proxy-broad` | 2 | 43.29 ± 0.03 [43.27, 43.31] | 42.99 ± 0.66 [42.52, 43.46] | 39.23 ± 0.04 [39.20, 39.25] | 8.50 ± 3.54 [6.00, 11.00] | 4.54 ± 0.34 [4.30, 4.78] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-rmp-proxy-strict` | 2 | 43.66 ± 1.26 [42.77, 44.55] | 43.74 ± 0.37 [43.48, 44.00] | 39.48 ± 1.03 [38.75, 40.20] | 7.50 ± 0.71 [7.00, 8.00] | 3.75 ± 0.74 [3.23, 4.27] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |
| S14 | `tune-rmp-retention` | 2 | 44.05 ± 0.07 [44.00, 44.10] | 44.35 ± 0.52 [43.98, 44.72] | 41.35 ± 0.85 [40.75, 41.95] | 7.00 ± 0.00 [7.00, 7.00] | 3.09 ± 0.48 [2.75, 3.43] | 13.88 ± 0.00 [13.88, 13.88] | 60.80 ± 0.00 [60.80, 60.80] |

