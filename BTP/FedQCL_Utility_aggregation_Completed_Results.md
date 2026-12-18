# Client initialization and aggregation variants

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 13 verified training trajectories. **Stage:** `aggregation`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Compare selected fresh-start cases with stale/continued client state and delta aggregation where specified. Fresh initialization changes the client/server starting state and communication cost; delta aggregation is an explicit update rule variant.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__retained-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base__aggregation-delta` | S04 | 42 | 36.75% | 37.76% | 33.75% | 0.00% | 6.80% | 13.88044 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__retained-start__selection-delta-random__policy-random__aggregation-delta` | S04 | 42 | 42.01% | 42.40% | 38.15% | 1.00% | 3.97% | 13.88020 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 43.00% | 42.40% | 38.25% | 5.00% | 4.35% | 13.88044 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 43.14% | 43.24% | 39.55% | 3.00% | 3.05% | 13.90810 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__retained-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 39.43% | 38.20% | 36.20% | 3.00% | 4.30% | 13.88044 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__retained-start__selection-stale-random__policy-random` | S04 | 42 | 39.46% | 39.62% | 37.25% | 7.00% | 2.52% | 13.88020 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__retained-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base__aggregation-delta` | S14 | 42 | 41.93% | 41.16% | 38.05% | 2.00% | 5.60% | 13.88044 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__retained-start__selection-delta-random__policy-random__aggregation-delta` | S14 | 42 | 40.92% | 41.10% | 36.95% | 6.00% | 5.10% | 13.88020 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 42.66% | 43.16% | 38.70% | 2.00% | 4.40% | 13.88025 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 42.95% | 43.36% | 38.00% | 2.00% | 4.52% | 13.88044 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 42.68% | 42.90% | 40.35% | 9.00% | 2.50% | 13.90810 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__retained-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 39.34% | 38.70% | 38.65% | 6.00% | 3.75% | 13.88044 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__retained-start__selection-stale-random__policy-random` | S14 | 42 | 38.69% | 38.54% | 36.30% | 0.00% | 3.38% | 13.88020 | 60.80% | 3.04000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S04 | `delta-A03-M2` | 1 | 36.750 ± — | 37.760 ± — | 6.800 ± — | 13.880 ± — |
| S04 | `delta-random` | 1 | 42.010 ± — | 42.400 ± — | 3.975 ± — | 13.880 ± — |
| S04 | `fresh-A03-M2` | 1 | 43.000 ± — | 42.400 ± — | 4.350 ± — | 13.880 ± — |
| S04 | `fresh-A05-M3` | 1 | 43.140 ± — | 43.240 ± — | 3.050 ± — | 13.908 ± — |
| S04 | `stale-A03-M2` | 1 | 39.430 ± — | 38.200 ± — | 4.300 ± — | 13.880 ± — |
| S04 | `stale-random` | 1 | 39.460 ± — | 39.620 ± — | 2.525 ± — | 13.880 ± — |
| S14 | `delta-A03-M2` | 1 | 41.930 ± — | 41.160 ± — | 5.600 ± — | 13.880 ± — |
| S14 | `delta-random` | 1 | 40.920 ± — | 41.100 ± — | 5.100 ± — | 13.880 ± — |
| S14 | `fresh-A03-M1` | 1 | 42.660 ± — | 43.160 ± — | 4.400 ± — | 13.880 ± — |
| S14 | `fresh-A03-M2` | 1 | 42.950 ± — | 43.360 ± — | 4.525 ± — | 13.880 ± — |
| S14 | `fresh-A05-M3` | 1 | 42.680 ± — | 42.900 ± — | 2.500 ± — | 13.908 ± — |
| S14 | `stale-A03-M2` | 1 | 39.340 ± — | 38.700 ± — | 3.750 ± — | 13.880 ± — |
| S14 | `stale-random` | 1 | 38.690 ± — | 38.540 ± — | 3.375 ± — | 13.880 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S04 | `delta-A03-M2` | 1 | 36.75 ± — [36.75, 36.75] | 37.76 ± — [37.76, 37.76] | 33.75 ± — [33.75, 33.75] | 0.00 ± — [0.00, 0.00] | 6.80 ± — [6.80, 6.80] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `delta-random` | 1 | 42.01 ± — [42.01, 42.01] | 42.40 ± — [42.40, 42.40] | 38.15 ± — [38.15, 38.15] | 1.00 ± — [1.00, 1.00] | 3.97 ± — [3.97, 3.97] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fresh-A03-M2` | 1 | 43.00 ± — [43.00, 43.00] | 42.40 ± — [42.40, 42.40] | 38.25 ± — [38.25, 38.25] | 5.00 ± — [5.00, 5.00] | 4.35 ± — [4.35, 4.35] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fresh-A05-M3` | 1 | 43.14 ± — [43.14, 43.14] | 43.24 ± — [43.24, 43.24] | 39.55 ± — [39.55, 39.55] | 3.00 ± — [3.00, 3.00] | 3.05 ± — [3.05, 3.05] | 13.91 ± — [13.91, 13.91] | 60.80 ± — [60.80, 60.80] |
| S04 | `stale-A03-M2` | 1 | 39.43 ± — [39.43, 39.43] | 38.20 ± — [38.20, 38.20] | 36.20 ± — [36.20, 36.20] | 3.00 ± — [3.00, 3.00] | 4.30 ± — [4.30, 4.30] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `stale-random` | 1 | 39.46 ± — [39.46, 39.46] | 39.62 ± — [39.62, 39.62] | 37.25 ± — [37.25, 37.25] | 7.00 ± — [7.00, 7.00] | 2.52 ± — [2.52, 2.52] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `delta-A03-M2` | 1 | 41.93 ± — [41.93, 41.93] | 41.16 ± — [41.16, 41.16] | 38.05 ± — [38.05, 38.05] | 2.00 ± — [2.00, 2.00] | 5.60 ± — [5.60, 5.60] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `delta-random` | 1 | 40.92 ± — [40.92, 40.92] | 41.10 ± — [41.10, 41.10] | 36.95 ± — [36.95, 36.95] | 6.00 ± — [6.00, 6.00] | 5.10 ± — [5.10, 5.10] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fresh-A03-M1` | 1 | 42.66 ± — [42.66, 42.66] | 43.16 ± — [43.16, 43.16] | 38.70 ± — [38.70, 38.70] | 2.00 ± — [2.00, 2.00] | 4.40 ± — [4.40, 4.40] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fresh-A03-M2` | 1 | 42.95 ± — [42.95, 42.95] | 43.36 ± — [43.36, 43.36] | 38.00 ± — [38.00, 38.00] | 2.00 ± — [2.00, 2.00] | 4.52 ± — [4.52, 4.52] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fresh-A05-M3` | 1 | 42.68 ± — [42.68, 42.68] | 42.90 ± — [42.90, 42.90] | 40.35 ± — [40.35, 40.35] | 9.00 ± — [9.00, 9.00] | 2.50 ± — [2.50, 2.50] | 13.91 ± — [13.91, 13.91] | 60.80 ± — [60.80, 60.80] |
| S14 | `stale-A03-M2` | 1 | 39.34 ± — [39.34, 39.34] | 38.70 ± — [38.70, 38.70] | 38.65 ± — [38.65, 38.65] | 6.00 ± — [6.00, 6.00] | 3.75 ± — [3.75, 3.75] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `stale-random` | 1 | 38.69 ± — [38.69, 38.69] | 38.54 ± — [38.54, 38.54] | 36.30 ± — [36.30, 36.30] | 0.00 ± — [0.00, 0.00] | 3.38 ± — [3.38, 3.38] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |

