# Prospective communication budgets

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 16 verified training trajectories. **Stage:** `budget`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Compare random/local/server/peer selectors at 40% and 60% of the reference exchange-byte ceiling. The ceiling is prospective; actual total bytes include initialization and charged controls and need not equal the cap.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-local-b40__policy-own__utility-local__variant-local-b40` | S04 | 42 | 37.28% | 37.60% | 34.35% | 0.00% | 5.93% | 8.04071 | 34.80% | 1.74000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-local-b60__policy-own__utility-local__variant-local-b60` | S04 | 42 | 33.60% | 34.10% | 30.50% | 0.00% | 9.28% | 7.95087 | 34.40% | 1.72000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-peer-b40__policy-peer__utility-peer__variant-peer-b40` | S04 | 42 | 27.15% | 26.06% | 26.05% | 0.00% | 14.20% | 6.97618 | 30.00% | 1.50000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-peer-b60__policy-peer__utility-peer__variant-peer-b60` | S04 | 42 | 27.72% | 28.08% | 25.85% | 0.00% | 11.62% | 6.97618 | 30.00% | 1.50000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-random-b40__policy-random__utility-random__variant-random-b40` | S04 | 42 | 41.98% | 42.30% | 38.95% | 4.00% | 4.18% | 9.02890 | 39.20% | 1.96000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-random-b60__policy-random__utility-random__variant-random-b60` | S04 | 42 | 42.57% | 43.50% | 40.10% | 9.00% | 4.15% | 13.52084 | 59.20% | 2.96000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-server-b40__policy-server__utility-server__variant-server-b40` | S04 | 42 | 27.06% | 27.28% | 25.80% | 0.00% | 12.30% | 6.78630 | 29.20% | 1.46000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-server-b60__policy-server__utility-server__variant-server-b60` | S04 | 42 | 27.15% | 26.06% | 26.05% | 0.00% | 14.20% | 6.96597 | 30.00% | 1.50000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-local-b40__policy-own__utility-local__variant-local-b40` | S14 | 42 | 33.49% | 34.28% | 31.40% | 1.00% | 9.62% | 8.13055 | 35.20% | 1.76000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-local-b60__policy-own__utility-local__variant-local-b60` | S14 | 42 | 36.39% | 36.26% | 34.35% | 3.00% | 8.65% | 7.41184 | 32.00% | 1.60000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-peer-b40__policy-peer__utility-peer__variant-peer-b40` | S14 | 42 | 30.39% | 31.56% | 17.35% | 0.00% | 5.77% | 6.97617 | 30.00% | 1.50000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-peer-b60__policy-peer__utility-peer__variant-peer-b60` | S14 | 42 | 31.37% | 30.72% | 18.20% | 0.00% | 6.78% | 6.88633 | 29.60% | 1.48000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-random-b40__policy-random__utility-random__variant-random-b40` | S14 | 42 | 41.46% | 41.42% | 39.75% | 3.00% | 4.10% | 9.02890 | 39.20% | 1.96000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-random-b60__policy-random__utility-random__variant-random-b60` | S14 | 42 | 40.30% | 41.22% | 37.45% | 2.00% | 4.78% | 13.52084 | 59.20% | 2.96000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-40pct__selection-server-b40__policy-server__utility-server__variant-server-b40` | S14 | 42 | 30.39% | 31.56% | 17.35% | 0.00% | 5.77% | 6.96597 | 30.00% | 1.50000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__communication-budget-60pct__selection-server-b60__policy-server__utility-server__variant-server-b60` | S14 | 42 | 31.37% | 30.72% | 18.20% | 0.00% | 6.78% | 6.87613 | 29.60% | 1.48000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S04 | `local-b40` | 1 | 37.280 ± — | 37.600 ± — | 5.925 ± — | 8.041 ± — |
| S04 | `local-b60` | 1 | 33.600 ± — | 34.100 ± — | 9.275 ± — | 7.951 ± — |
| S04 | `peer-b40` | 1 | 27.150 ± — | 26.060 ± — | 14.200 ± — | 6.976 ± — |
| S04 | `peer-b60` | 1 | 27.720 ± — | 28.080 ± — | 11.625 ± — | 6.976 ± — |
| S04 | `random-b40` | 1 | 41.980 ± — | 42.300 ± — | 4.175 ± — | 9.029 ± — |
| S04 | `random-b60` | 1 | 42.570 ± — | 43.500 ± — | 4.150 ± — | 13.521 ± — |
| S04 | `server-b40` | 1 | 27.060 ± — | 27.280 ± — | 12.300 ± — | 6.786 ± — |
| S04 | `server-b60` | 1 | 27.150 ± — | 26.060 ± — | 14.200 ± — | 6.966 ± — |
| S14 | `local-b40` | 1 | 33.490 ± — | 34.280 ± — | 9.625 ± — | 8.131 ± — |
| S14 | `local-b60` | 1 | 36.390 ± — | 36.260 ± — | 8.650 ± — | 7.412 ± — |
| S14 | `peer-b40` | 1 | 30.390 ± — | 31.560 ± — | 5.775 ± — | 6.976 ± — |
| S14 | `peer-b60` | 1 | 31.370 ± — | 30.720 ± — | 6.775 ± — | 6.886 ± — |
| S14 | `random-b40` | 1 | 41.460 ± — | 41.420 ± — | 4.100 ± — | 9.029 ± — |
| S14 | `random-b60` | 1 | 40.300 ± — | 41.220 ± — | 4.775 ± — | 13.521 ± — |
| S14 | `server-b40` | 1 | 30.390 ± — | 31.560 ± — | 5.775 ± — | 6.966 ± — |
| S14 | `server-b60` | 1 | 31.370 ± — | 30.720 ± — | 6.775 ± — | 6.876 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S04 | `local-b40` | 1 | 37.28 ± — [37.28, 37.28] | 37.60 ± — [37.60, 37.60] | 34.35 ± — [34.35, 34.35] | 0.00 ± — [0.00, 0.00] | 5.93 ± — [5.93, 5.93] | 8.04 ± — [8.04, 8.04] | 34.80 ± — [34.80, 34.80] |
| S04 | `local-b60` | 1 | 33.60 ± — [33.60, 33.60] | 34.10 ± — [34.10, 34.10] | 30.50 ± — [30.50, 30.50] | 0.00 ± — [0.00, 0.00] | 9.28 ± — [9.28, 9.28] | 7.95 ± — [7.95, 7.95] | 34.40 ± — [34.40, 34.40] |
| S04 | `peer-b40` | 1 | 27.15 ± — [27.15, 27.15] | 26.06 ± — [26.06, 26.06] | 26.05 ± — [26.05, 26.05] | 0.00 ± — [0.00, 0.00] | 14.20 ± — [14.20, 14.20] | 6.98 ± — [6.98, 6.98] | 30.00 ± — [30.00, 30.00] |
| S04 | `peer-b60` | 1 | 27.72 ± — [27.72, 27.72] | 28.08 ± — [28.08, 28.08] | 25.85 ± — [25.85, 25.85] | 0.00 ± — [0.00, 0.00] | 11.62 ± — [11.62, 11.62] | 6.98 ± — [6.98, 6.98] | 30.00 ± — [30.00, 30.00] |
| S04 | `random-b40` | 1 | 41.98 ± — [41.98, 41.98] | 42.30 ± — [42.30, 42.30] | 38.95 ± — [38.95, 38.95] | 4.00 ± — [4.00, 4.00] | 4.18 ± — [4.18, 4.18] | 9.03 ± — [9.03, 9.03] | 39.20 ± — [39.20, 39.20] |
| S04 | `random-b60` | 1 | 42.57 ± — [42.57, 42.57] | 43.50 ± — [43.50, 43.50] | 40.10 ± — [40.10, 40.10] | 9.00 ± — [9.00, 9.00] | 4.15 ± — [4.15, 4.15] | 13.52 ± — [13.52, 13.52] | 59.20 ± — [59.20, 59.20] |
| S04 | `server-b40` | 1 | 27.06 ± — [27.06, 27.06] | 27.28 ± — [27.28, 27.28] | 25.80 ± — [25.80, 25.80] | 0.00 ± — [0.00, 0.00] | 12.30 ± — [12.30, 12.30] | 6.79 ± — [6.79, 6.79] | 29.20 ± — [29.20, 29.20] |
| S04 | `server-b60` | 1 | 27.15 ± — [27.15, 27.15] | 26.06 ± — [26.06, 26.06] | 26.05 ± — [26.05, 26.05] | 0.00 ± — [0.00, 0.00] | 14.20 ± — [14.20, 14.20] | 6.97 ± — [6.97, 6.97] | 30.00 ± — [30.00, 30.00] |
| S14 | `local-b40` | 1 | 33.49 ± — [33.49, 33.49] | 34.28 ± — [34.28, 34.28] | 31.40 ± — [31.40, 31.40] | 1.00 ± — [1.00, 1.00] | 9.62 ± — [9.62, 9.62] | 8.13 ± — [8.13, 8.13] | 35.20 ± — [35.20, 35.20] |
| S14 | `local-b60` | 1 | 36.39 ± — [36.39, 36.39] | 36.26 ± — [36.26, 36.26] | 34.35 ± — [34.35, 34.35] | 3.00 ± — [3.00, 3.00] | 8.65 ± — [8.65, 8.65] | 7.41 ± — [7.41, 7.41] | 32.00 ± — [32.00, 32.00] |
| S14 | `peer-b40` | 1 | 30.39 ± — [30.39, 30.39] | 31.56 ± — [31.56, 31.56] | 17.35 ± — [17.35, 17.35] | 0.00 ± — [0.00, 0.00] | 5.77 ± — [5.77, 5.77] | 6.98 ± — [6.98, 6.98] | 30.00 ± — [30.00, 30.00] |
| S14 | `peer-b60` | 1 | 31.37 ± — [31.37, 31.37] | 30.72 ± — [30.72, 30.72] | 18.20 ± — [18.20, 18.20] | 0.00 ± — [0.00, 0.00] | 6.78 ± — [6.78, 6.78] | 6.89 ± — [6.89, 6.89] | 29.60 ± — [29.60, 29.60] |
| S14 | `random-b40` | 1 | 41.46 ± — [41.46, 41.46] | 41.42 ± — [41.42, 41.42] | 39.75 ± — [39.75, 39.75] | 3.00 ± — [3.00, 3.00] | 4.10 ± — [4.10, 4.10] | 9.03 ± — [9.03, 9.03] | 39.20 ± — [39.20, 39.20] |
| S14 | `random-b60` | 1 | 40.30 ± — [40.30, 40.30] | 41.22 ± — [41.22, 41.22] | 37.45 ± — [37.45, 37.45] | 2.00 ± — [2.00, 2.00] | 4.78 ± — [4.78, 4.78] | 13.52 ± — [13.52, 13.52] | 59.20 ± — [59.20, 59.20] |
| S14 | `server-b40` | 1 | 30.39 ± — [30.39, 30.39] | 31.56 ± — [31.56, 31.56] | 17.35 ± — [17.35, 17.35] | 0.00 ± — [0.00, 0.00] | 5.77 ± — [5.77, 5.77] | 6.97 ± — [6.97, 6.97] | 30.00 ± — [30.00, 30.00] |
| S14 | `server-b60` | 1 | 31.37 ± — [31.37, 31.37] | 30.72 ± — [30.72, 30.72] | 18.20 ± — [18.20, 18.20] | 0.00 ± — [0.00, 0.00] | 6.78 ± — [6.78, 6.78] | 6.88 ± — [6.88, 6.88] | 29.60 ± — [29.60, 29.60] |

