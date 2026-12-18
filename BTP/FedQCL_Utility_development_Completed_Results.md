# Selector and participation baseline development

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 14 verified training trajectories. **Stage:** `development`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

At five-client S04/S14, seed 42 and k=3, compare random, balanced, loss-only, local utility, server utility, peer utility, and full participation. This is the first validation development layer.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-balanced__policy-random__utility-balanced__variant-balanced` | S04 | 42 | 42.51% | 41.78% | 39.25% | 4.00% | 5.45% | 13.88020 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-full__policy-full` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.68441 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-local__policy-own__utility-local__variant-local` | S04 | 42 | 38.08% | 37.52% | 35.10% | 0.00% | 8.67% | 13.88024 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-loss__policy-own__utility-loss__variant-loss` | S04 | 42 | 40.52% | 41.80% | 36.10% | 0.00% | 4.30% | 13.88024 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-peer__policy-peer__utility-peer__variant-peer` | S04 | 42 | 42.72% | 43.82% | 38.60% | 7.00% | 3.35% | 13.89378 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S04 | 42 | 42.72% | 42.70% | 38.95% | 4.00% | 4.55% | 13.88020 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S04 | 42 | 42.72% | 43.82% | 38.60% | 7.00% | 3.35% | 13.88357 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-balanced__policy-random__utility-balanced__variant-balanced` | S14 | 42 | 44.46% | 44.06% | 41.55% | 9.00% | 2.78% | 13.88020 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-full__policy-full` | S14 | 42 | 45.01% | 44.54% | 41.15% | 5.00% | 3.75% | 22.68441 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-local__policy-own__utility-local__variant-local` | S14 | 42 | 42.69% | 42.10% | 37.50% | 7.00% | 5.10% | 13.88024 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-loss__policy-own__utility-loss__variant-loss` | S14 | 42 | 43.53% | 43.60% | 39.45% | 3.00% | 4.00% | 13.88024 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-peer__policy-peer__utility-peer__variant-peer` | S14 | 42 | 42.77% | 42.80% | 37.85% | 7.00% | 3.80% | 13.89377 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | S14 | 42 | 41.70% | 41.86% | 39.95% | 5.00% | 3.87% | 13.88020 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | S14 | 42 | 42.77% | 42.80% | 37.85% | 7.00% | 3.80% | 13.88356 | 60.80% | 3.04000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S04 | `balanced` | 1 | 42.510 ± — | 41.780 ± — | 5.450 ± — | 13.880 ± — |
| S04 | `full` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.684 ± — |
| S04 | `local` | 1 | 38.080 ± — | 37.520 ± — | 8.675 ± — | 13.880 ± — |
| S04 | `loss` | 1 | 40.520 ± — | 41.800 ± — | 4.300 ± — | 13.880 ± — |
| S04 | `peer` | 1 | 42.720 ± — | 43.820 ± — | 3.350 ± — | 13.894 ± — |
| S04 | `random` | 1 | 42.720 ± — | 42.700 ± — | 4.550 ± — | 13.880 ± — |
| S04 | `server` | 1 | 42.720 ± — | 43.820 ± — | 3.350 ± — | 13.884 ± — |
| S14 | `balanced` | 1 | 44.460 ± — | 44.060 ± — | 2.775 ± — | 13.880 ± — |
| S14 | `full` | 1 | 45.010 ± — | 44.540 ± — | 3.750 ± — | 22.684 ± — |
| S14 | `local` | 1 | 42.690 ± — | 42.100 ± — | 5.100 ± — | 13.880 ± — |
| S14 | `loss` | 1 | 43.530 ± — | 43.600 ± — | 4.000 ± — | 13.880 ± — |
| S14 | `peer` | 1 | 42.770 ± — | 42.800 ± — | 3.800 ± — | 13.894 ± — |
| S14 | `random` | 1 | 41.700 ± — | 41.860 ± — | 3.875 ± — | 13.880 ± — |
| S14 | `server` | 1 | 42.770 ± — | 42.800 ± — | 3.800 ± — | 13.884 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S04 | `balanced` | 1 | 42.51 ± — [42.51, 42.51] | 41.78 ± — [41.78, 41.78] | 39.25 ± — [39.25, 39.25] | 4.00 ± — [4.00, 4.00] | 5.45 ± — [5.45, 5.45] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `full` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `local` | 1 | 38.08 ± — [38.08, 38.08] | 37.52 ± — [37.52, 37.52] | 35.10 ± — [35.10, 35.10] | 0.00 ± — [0.00, 0.00] | 8.67 ± — [8.67, 8.67] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `loss` | 1 | 40.52 ± — [40.52, 40.52] | 41.80 ± — [41.80, 41.80] | 36.10 ± — [36.10, 36.10] | 0.00 ± — [0.00, 0.00] | 4.30 ± — [4.30, 4.30] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `peer` | 1 | 42.72 ± — [42.72, 42.72] | 43.82 ± — [43.82, 43.82] | 38.60 ± — [38.60, 38.60] | 7.00 ± — [7.00, 7.00] | 3.35 ± — [3.35, 3.35] | 13.89 ± — [13.89, 13.89] | 60.80 ± — [60.80, 60.80] |
| S04 | `random` | 1 | 42.72 ± — [42.72, 42.72] | 42.70 ± — [42.70, 42.70] | 38.95 ± — [38.95, 38.95] | 4.00 ± — [4.00, 4.00] | 4.55 ± — [4.55, 4.55] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `server` | 1 | 42.72 ± — [42.72, 42.72] | 43.82 ± — [43.82, 43.82] | 38.60 ± — [38.60, 38.60] | 7.00 ± — [7.00, 7.00] | 3.35 ± — [3.35, 3.35] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `balanced` | 1 | 44.46 ± — [44.46, 44.46] | 44.06 ± — [44.06, 44.06] | 41.55 ± — [41.55, 41.55] | 9.00 ± — [9.00, 9.00] | 2.78 ± — [2.78, 2.78] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `full` | 1 | 45.01 ± — [45.01, 45.01] | 44.54 ± — [44.54, 44.54] | 41.15 ± — [41.15, 41.15] | 5.00 ± — [5.00, 5.00] | 3.75 ± — [3.75, 3.75] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `local` | 1 | 42.69 ± — [42.69, 42.69] | 42.10 ± — [42.10, 42.10] | 37.50 ± — [37.50, 37.50] | 7.00 ± — [7.00, 7.00] | 5.10 ± — [5.10, 5.10] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `loss` | 1 | 43.53 ± — [43.53, 43.53] | 43.60 ± — [43.60, 43.60] | 39.45 ± — [39.45, 39.45] | 3.00 ± — [3.00, 3.00] | 4.00 ± — [4.00, 4.00] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `peer` | 1 | 42.77 ± — [42.77, 42.77] | 42.80 ± — [42.80, 42.80] | 37.85 ± — [37.85, 37.85] | 7.00 ± — [7.00, 7.00] | 3.80 ± — [3.80, 3.80] | 13.89 ± — [13.89, 13.89] | 60.80 ± — [60.80, 60.80] |
| S14 | `random` | 1 | 41.70 ± — [41.70, 41.70] | 41.86 ± — [41.86, 41.86] | 39.95 ± — [39.95, 39.95] | 5.00 ± — [5.00, 5.00] | 3.87 ± — [3.87, 3.87] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `server` | 1 | 42.77 ± — [42.77, 42.77] | 42.80 ± — [42.80, 42.80] | 37.85 ± — [37.85, 37.85] | 7.00 ± — [7.00, 7.00] | 3.80 ± — [3.80, 3.80] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |

