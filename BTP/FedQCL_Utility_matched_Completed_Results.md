# Matched participant-count controls

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 12 verified training trajectories. **Stage:** `matched`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Replay the selected-count schedule from selected budget runs using random client identities, isolating the count schedule from selector identity as far as possible; it does not force identities, sample sizes, or bytes to match.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-local-b40-count__policy-random__variant-local-b40-count` | S04 | 42 | 36.01% | 35.24% | 34.70% | 0.00% | 8.83% | 8.04067 | 34.80% | 1.74000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-local-b60-count__policy-random__variant-local-b60-count` | S04 | 42 | 36.30% | 37.12% | 33.30% | 1.00% | 6.55% | 7.95083 | 34.40% | 1.72000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-peer-b40-count__policy-random__variant-peer-b40-count` | S04 | 42 | 30.34% | 30.22% | 28.60% | 0.00% | 10.32% | 6.96261 | 30.00% | 1.50000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-peer-b60-count__policy-random__variant-peer-b60-count` | S04 | 42 | 28.60% | 28.98% | 26.95% | 0.00% | 10.65% | 6.96261 | 30.00% | 1.50000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-server-b40-count__policy-random__variant-server-b40-count` | S04 | 42 | 29.96% | 31.24% | 27.95% | 0.00% | 8.88% | 6.78293 | 29.20% | 1.46000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-server-b60-count__policy-random__variant-server-b60-count` | S04 | 42 | 28.60% | 28.98% | 26.95% | 0.00% | 10.65% | 6.96261 | 30.00% | 1.50000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-local-b40-count__policy-random__variant-local-b40-count` | S14 | 42 | 36.87% | 37.22% | 36.20% | 1.00% | 7.38% | 7.86100 | 34.00% | 1.70000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-local-b60-count__policy-random__variant-local-b60-count` | S14 | 42 | 35.85% | 36.54% | 35.40% | 0.00% | 7.75% | 8.13051 | 35.20% | 1.76000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-peer-b40-count__policy-random__variant-peer-b40-count` | S14 | 42 | 29.52% | 29.42% | 18.10% | 0.00% | 7.90% | 6.69309 | 28.80% | 1.44000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-peer-b60-count__policy-random__variant-peer-b60-count` | S14 | 42 | 29.52% | 29.42% | 18.10% | 0.00% | 7.90% | 6.69309 | 28.80% | 1.44000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-server-b40-count__policy-random__variant-server-b40-count` | S14 | 42 | 29.52% | 29.42% | 18.10% | 0.00% | 7.90% | 6.69309 | 28.80% | 1.44000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-server-b60-count__policy-random__variant-server-b60-count` | S14 | 42 | 29.52% | 29.42% | 18.10% | 0.00% | 7.90% | 6.69309 | 28.80% | 1.44000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S04 | `local-b40-count` | 1 | 36.010 ± — | 35.240 ± — | 8.825 ± — | 8.041 ± — |
| S04 | `local-b60-count` | 1 | 36.300 ± — | 37.120 ± — | 6.550 ± — | 7.951 ± — |
| S04 | `peer-b40-count` | 1 | 30.340 ± — | 30.220 ± — | 10.325 ± — | 6.963 ± — |
| S04 | `peer-b60-count` | 1 | 28.600 ± — | 28.980 ± — | 10.650 ± — | 6.963 ± — |
| S04 | `server-b40-count` | 1 | 29.960 ± — | 31.240 ± — | 8.875 ± — | 6.783 ± — |
| S04 | `server-b60-count` | 1 | 28.600 ± — | 28.980 ± — | 10.650 ± — | 6.963 ± — |
| S14 | `local-b40-count` | 1 | 36.870 ± — | 37.220 ± — | 7.375 ± — | 7.861 ± — |
| S14 | `local-b60-count` | 1 | 35.850 ± — | 36.540 ± — | 7.750 ± — | 8.131 ± — |
| S14 | `peer-b40-count` | 1 | 29.520 ± — | 29.420 ± — | 7.900 ± — | 6.693 ± — |
| S14 | `peer-b60-count` | 1 | 29.520 ± — | 29.420 ± — | 7.900 ± — | 6.693 ± — |
| S14 | `server-b40-count` | 1 | 29.520 ± — | 29.420 ± — | 7.900 ± — | 6.693 ± — |
| S14 | `server-b60-count` | 1 | 29.520 ± — | 29.420 ± — | 7.900 ± — | 6.693 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S04 | `local-b40-count` | 1 | 36.01 ± — [36.01, 36.01] | 35.24 ± — [35.24, 35.24] | 34.70 ± — [34.70, 34.70] | 0.00 ± — [0.00, 0.00] | 8.83 ± — [8.83, 8.83] | 8.04 ± — [8.04, 8.04] | 34.80 ± — [34.80, 34.80] |
| S04 | `local-b60-count` | 1 | 36.30 ± — [36.30, 36.30] | 37.12 ± — [37.12, 37.12] | 33.30 ± — [33.30, 33.30] | 1.00 ± — [1.00, 1.00] | 6.55 ± — [6.55, 6.55] | 7.95 ± — [7.95, 7.95] | 34.40 ± — [34.40, 34.40] |
| S04 | `peer-b40-count` | 1 | 30.34 ± — [30.34, 30.34] | 30.22 ± — [30.22, 30.22] | 28.60 ± — [28.60, 28.60] | 0.00 ± — [0.00, 0.00] | 10.32 ± — [10.32, 10.32] | 6.96 ± — [6.96, 6.96] | 30.00 ± — [30.00, 30.00] |
| S04 | `peer-b60-count` | 1 | 28.60 ± — [28.60, 28.60] | 28.98 ± — [28.98, 28.98] | 26.95 ± — [26.95, 26.95] | 0.00 ± — [0.00, 0.00] | 10.65 ± — [10.65, 10.65] | 6.96 ± — [6.96, 6.96] | 30.00 ± — [30.00, 30.00] |
| S04 | `server-b40-count` | 1 | 29.96 ± — [29.96, 29.96] | 31.24 ± — [31.24, 31.24] | 27.95 ± — [27.95, 27.95] | 0.00 ± — [0.00, 0.00] | 8.88 ± — [8.88, 8.88] | 6.78 ± — [6.78, 6.78] | 29.20 ± — [29.20, 29.20] |
| S04 | `server-b60-count` | 1 | 28.60 ± — [28.60, 28.60] | 28.98 ± — [28.98, 28.98] | 26.95 ± — [26.95, 26.95] | 0.00 ± — [0.00, 0.00] | 10.65 ± — [10.65, 10.65] | 6.96 ± — [6.96, 6.96] | 30.00 ± — [30.00, 30.00] |
| S14 | `local-b40-count` | 1 | 36.87 ± — [36.87, 36.87] | 37.22 ± — [37.22, 37.22] | 36.20 ± — [36.20, 36.20] | 1.00 ± — [1.00, 1.00] | 7.38 ± — [7.38, 7.38] | 7.86 ± — [7.86, 7.86] | 34.00 ± — [34.00, 34.00] |
| S14 | `local-b60-count` | 1 | 35.85 ± — [35.85, 35.85] | 36.54 ± — [36.54, 36.54] | 35.40 ± — [35.40, 35.40] | 0.00 ± — [0.00, 0.00] | 7.75 ± — [7.75, 7.75] | 8.13 ± — [8.13, 8.13] | 35.20 ± — [35.20, 35.20] |
| S14 | `peer-b40-count` | 1 | 29.52 ± — [29.52, 29.52] | 29.42 ± — [29.42, 29.42] | 18.10 ± — [18.10, 18.10] | 0.00 ± — [0.00, 0.00] | 7.90 ± — [7.90, 7.90] | 6.69 ± — [6.69, 6.69] | 28.80 ± — [28.80, 28.80] |
| S14 | `peer-b60-count` | 1 | 29.52 ± — [29.52, 29.52] | 29.42 ± — [29.42, 29.42] | 18.10 ± — [18.10, 18.10] | 0.00 ± — [0.00, 0.00] | 7.90 ± — [7.90, 7.90] | 6.69 ± — [6.69, 6.69] | 28.80 ± — [28.80, 28.80] |
| S14 | `server-b40-count` | 1 | 29.52 ± — [29.52, 29.52] | 29.42 ± — [29.42, 29.42] | 18.10 ± — [18.10, 18.10] | 0.00 ± — [0.00, 0.00] | 7.90 ± — [7.90, 7.90] | 6.69 ± — [6.69, 6.69] | 28.80 ± — [28.80, 28.80] |
| S14 | `server-b60-count` | 1 | 29.52 ± — [29.52, 29.52] | 29.42 ± — [29.42, 29.42] | 18.10 ± — [18.10, 18.10] | 0.00 ± — [0.00, 0.00] | 7.90 ± — [7.90, 7.90] | 6.69 ± — [6.69, 6.69] | 28.80 ± — [28.80, 28.80] |

