# Signal/reference/selector matrix

> **Current data note (2026-12-08):** This stage report preserves the 2026-12-07 export. For canonical current values, including final-output corrections and later completions, use [the current results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [canonical register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz).


**Completed jobs documented:** 295 verified training trajectories. **Stage:** `fixed`. **Campaign source:** `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

## Research question and motivation

Which evidence family and reference/election arrangement changes partial participation outcomes at fixed k? The designed matrix uses A01–A08 signals with M1/M2/M3 where retained, alongside random/local/server/peer/full controls. The matrix was pruned using archived utility evidence; it is not a complete Cartesian design.

## Experimental controls and interpretation

Each row is an individual completed logical job, not an independent replicate unless its setting and seed make it one. The common model is ResNet-18/FedAvg with five sequential CIFAR-100 tasks, 20 classes per task, 50 global rounds, five local epochs per round, batch size 13, SGD learning rate 0.01, and uniform experience replay. Client count, replay memory per client, synchronization/selector details, utility parameters, schedule, and seed are recorded per job in the full register. These are historical executed configurations frozen at the run source commit.

The test metrics below are descriptive end-of-run outcomes. They were not used to tune or select profiles. For development and ranking, the experiment design specifies validation outcomes. Cross-setting means are shown only as summaries of the listed subset and are not causal effects.

## Exact result rows

| Semantic ID | Setting | Seed | Test final acc. | Validation final acc. | Test worst-task acc. | Test worst-class acc. | Forgetting | Total bytes (GB) | Participation | Mean participants |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 34.07% | 33.28% | 32.55% | 1.00% | 2.55% | 5.07604 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 36.23% | 35.38% | 32.55% | 0.00% | 7.50% | 9.47814 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 41.81% | 40.62% | 39.80% | 5.00% | 5.73% | 13.88025 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 43.70% | 43.64% | 40.25% | 7.00% | 4.70% | 18.28235 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.68445 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 32.98% | 31.82% | 30.65% | 1.00% | 5.50% | 5.08173 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 36.78% | 36.88% | 35.45% | 0.00% | 7.10% | 9.49040 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 41.68% | 41.38% | 39.30% | 4.00% | 2.62% | 13.89864 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 43.71% | 44.02% | 39.65% | 12.00% | 4.80% | 18.30688 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.34% | 45.32% | 40.25% | 7.00% | 3.57% | 22.71511 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 34.56% | 35.44% | 32.15% | 0.00% | 1.93% | 5.12856 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 41.94% | 41.60% | 38.15% | 7.00% | 5.07% | 9.53067 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 43.38% | 43.54% | 39.05% | 5.00% | 3.27% | 13.93277 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.56% | 44.02% | 41.35% | 7.00% | 5.15% | 18.33488 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.73698 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-functional-predictions__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 44.34% | 45.32% | 40.25% | 7.00% | 3.57% | 22.68445 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 31.63% | 31.86% | 29.05% | 0.00% | 5.38% | 5.08293 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 36.37% | 36.52% | 34.15% | 0.00% | 7.58% | 9.49272 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 41.89% | 41.98% | 38.50% | 3.00% | 3.25% | 13.90201 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 43.13% | 42.42% | 39.70% | 6.00% | 6.50% | 18.31130 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.34% | 45.32% | 40.25% | 7.00% | 3.57% | 22.72059 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 37.58% | 36.70% | 36.80% | 1.00% | 0.95% | 5.13801 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 42.07% | 42.70% | 38.05% | 4.00% | 3.45% | 9.54011 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 42.43% | 41.76% | 39.80% | 9.00% | 5.97% | 13.94222 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.40% | 44.68% | 40.50% | 9.00% | 4.35% | 18.34432 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.74643 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 44.34% | 45.32% | 40.25% | 7.00% | 3.57% | 22.68445 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 34.07% | 33.28% | 32.55% | 1.00% | 2.55% | 5.07610 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 41.83% | 42.56% | 39.10% | 3.00% | 4.25% | 9.47827 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 43.67% | 44.84% | 40.55% | 6.00% | 4.30% | 18.28261 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.75% | 44.30% | 41.90% | 7.00% | 5.03% | 22.68477 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 32.98% | 31.82% | 30.65% | 1.00% | 5.50% | 5.07659 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 36.30% | 35.24% | 33.95% | 1.00% | 8.80% | 9.47870 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 43.01% | 42.46% | 39.75% | 3.00% | 4.33% | 13.88080 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.68% | 45.26% | 39.90% | 10.00% | 3.15% | 18.28291 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.68501 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 34.07% | 33.28% | 32.55% | 1.00% | 2.55% | 5.07604 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 43.32% | 43.30% | 38.75% | 3.00% | 3.55% | 9.47814 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 42.36% | 42.60% | 39.00% | 4.00% | 3.98% | 13.88025 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 42.90% | 43.66% | 40.00% | 2.00% | 4.02% | 18.28235 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 44.75% | 44.30% | 41.90% | 7.00% | 5.03% | 22.68445 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-gradient-interference__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.75% | 44.30% | 41.90% | 7.00% | 5.03% | 22.68478 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 32.98% | 31.82% | 30.65% | 1.00% | 5.50% | 5.07661 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 37.03% | 37.20% | 34.30% | 0.00% | 8.42% | 9.47871 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 41.48% | 41.94% | 38.10% | 6.00% | 4.50% | 13.88082 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 43.12% | 44.12% | 38.95% | 7.00% | 3.98% | 18.28292 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.68503 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 34.07% | 33.28% | 32.55% | 1.00% | 2.55% | 5.07604 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 41.52% | 41.58% | 38.25% | 3.00% | 4.45% | 9.47814 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 41.31% | 42.20% | 38.80% | 4.00% | 3.75% | 13.88025 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 45.21% | 43.60% | 41.20% | 9.00% | 4.88% | 18.28235 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 44.34% | 45.32% | 40.25% | 7.00% | 3.57% | 22.68445 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 34.83% | 34.02% | 33.50% | 0.00% | 3.20% | 5.07905 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 35.27% | 35.78% | 33.25% | 0.00% | 8.08% | 9.48464 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 41.13% | 41.18% | 37.75% | 4.00% | 5.33% | 13.89000 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.13% | 44.74% | 41.40% | 9.00% | 4.30% | 18.29535 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.75% | 44.30% | 41.90% | 7.00% | 5.03% | 22.70071 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 33.66% | 33.64% | 30.00% | 0.00% | 4.55% | 5.10389 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 42.13% | 42.18% | 40.20% | 8.00% | 4.30% | 9.50600 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.83% | 43.36% | 41.70% | 6.00% | 6.00% | 18.31021 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.71231 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 34.27% | 33.90% | 30.90% | 0.00% | 4.35% | 5.07604 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 38.12% | 36.30% | 35.25% | 0.00% | 6.67% | 9.47814 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 36.91% | 36.66% | 33.00% | 0.00% | 9.00% | 13.88025 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 42.52% | 42.98% | 38.95% | 2.00% | 4.32% | 18.28235 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.68446 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 31.49% | 31.18% | 29.70% | 0.00% | 6.40% | 5.07627 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 37.08% | 36.90% | 34.25% | 0.00% | 7.05% | 9.47862 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 41.38% | 40.74% | 38.10% | 2.00% | 5.02% | 13.88096 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 43.65% | 44.36% | 40.35% | 8.00% | 3.58% | 18.28329 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.68562 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 33.84% | 33.46% | 31.15% | 0.00% | 3.58% | 5.07799 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 42.05% | 41.48% | 38.20% | 6.00% | 4.95% | 9.48009 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 43.18% | 43.78% | 41.40% | 7.00% | 3.52% | 13.88220 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 43.42% | 44.16% | 38.95% | 10.00% | 5.20% | 18.28430 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.68641 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 32.98% | 31.82% | 30.65% | 1.00% | 5.50% | 5.07604 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 37.37% | 36.96% | 35.55% | 1.00% | 7.97% | 9.47814 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 37.61% | 37.56% | 33.80% | 0.00% | 7.70% | 13.88025 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 42.22% | 42.58% | 38.40% | 1.00% | 4.40% | 18.28235 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 44.75% | 44.30% | 41.90% | 7.00% | 5.03% | 22.68445 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 34.07% | 33.28% | 32.55% | 1.00% | 2.55% | 5.07646 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 37.10% | 38.52% | 34.75% | 1.00% | 6.52% | 9.48043 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 42.93% | 43.28% | 39.50% | 2.00% | 2.95% | 13.88414 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.19% | 43.94% | 41.10% | 11.00% | 4.63% | 18.28771 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.69122 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 34.61% | 33.92% | 32.60% | 0.00% | 4.17% | 5.08546 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 41.78% | 41.38% | 39.55% | 3.00% | 5.00% | 9.48883 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 42.42% | 43.96% | 39.90% | 8.00% | 2.82% | 13.89134 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 43.01% | 42.68% | 40.35% | 6.00% | 5.77% | 18.29365 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.75% | 44.30% | 41.90% | 7.00% | 5.03% | 22.69595 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 31.24% | 30.50% | 28.85% | 0.00% | 7.67% | 5.07604 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 41.93% | 41.18% | 38.75% | 5.00% | 4.32% | 9.47814 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 43.19% | 42.56% | 40.65% | 5.00% | 4.40% | 13.88025 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.68445 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.70013 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 36.97% | 36.56% | 32.55% | 0.00% | 1.37% | 5.10217 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 41.93% | 41.62% | 39.35% | 4.00% | 6.12% | 9.50428 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 43.30% | 42.84% | 40.85% | 9.00% | 4.63% | 13.90638 | 60.80% | 3.04000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 43.53% | 42.36% | 39.45% | 6.00% | 6.52% | 18.30849 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.71059 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-local-k1__policy-own__utility-local__variant-local-k1` | S04 | 42 | 31.93% | 31.92% | 29.75% | 0.00% | 6.72% | 5.07603 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-local-k2__policy-own__utility-local__variant-local-k2` | S04 | 42 | 42.45% | 42.06% | 38.45% | 6.00% | 3.42% | 9.47813 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-local-k4__policy-own__utility-local__variant-local-k4` | S04 | 42 | 43.53% | 42.64% | 40.30% | 6.00% | 5.47% | 18.28234 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-local-k5__policy-own__utility-local__variant-local-k5` | S04 | 42 | 44.75% | 44.30% | 41.90% | 7.00% | 5.03% | 22.68444 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-peer-k1__policy-peer__utility-peer__variant-peer-k1` | S04 | 42 | 31.93% | 31.92% | 29.75% | 0.00% | 6.72% | 5.08956 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-peer-k2__policy-peer__utility-peer__variant-peer-k2` | S04 | 42 | 38.76% | 39.28% | 35.85% | 0.00% | 6.38% | 9.49167 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-peer-k4__policy-peer__utility-peer__variant-peer-k4` | S04 | 42 | 42.90% | 43.54% | 40.80% | 3.00% | 4.07% | 18.29589 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-peer-k5__policy-peer__utility-peer__variant-peer-k5` | S04 | 42 | 44.75% | 44.30% | 41.90% | 7.00% | 5.03% | 22.69799 | 100.00% | 5.00000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-random-k1__policy-random__utility-random__variant-random-k1` | S04 | 42 | 36.35% | 36.42% | 34.50% | 0.00% | 0.75% | 5.07599 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-random-k2__policy-random__utility-random__variant-random-k2` | S04 | 42 | 42.44% | 43.32% | 38.15% | 4.00% | 3.47% | 9.47810 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-random-k4__policy-random__utility-random__variant-random-k4` | S04 | 42 | 43.99% | 43.24% | 39.75% | 10.00% | 4.67% | 18.28230 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-server-k1__policy-server__utility-server__variant-server-k1` | S04 | 42 | 31.93% | 31.92% | 29.75% | 0.00% | 6.72% | 5.07936 | 21.60% | 1.08000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-server-k2__policy-server__utility-server__variant-server-k2` | S04 | 42 | 38.66% | 39.22% | 34.60% | 1.00% | 6.32% | 9.48146 | 41.20% | 2.06000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-server-k4__policy-server__utility-server__variant-server-k4` | S04 | 42 | 42.90% | 43.54% | 40.80% | 3.00% | 4.07% | 18.28567 | 80.40% | 4.02000 |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-server-k5__policy-server__utility-server__variant-server-k5` | S04 | 42 | 44.38% | 44.90% | 40.30% | 8.00% | 4.35% | 22.68778 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 37.77% | 37.78% | 33.95% | 1.00% | 2.32% | 5.07604 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 42.50% | 42.42% | 38.10% | 9.00% | 3.92% | 9.47814 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.09% | 44.74% | 40.55% | 7.00% | 2.50% | 13.88025 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 43.72% | 45.00% | 40.55% | 7.00% | 3.87% | 18.28235 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-activation-distribution__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.68445 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 36.96% | 36.84% | 33.05% | 1.00% | 3.40% | 5.08173 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 42.48% | 42.56% | 41.10% | 0.00% | 3.15% | 9.49040 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 42.65% | 43.56% | 38.95% | 7.00% | 2.52% | 13.89864 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 44.92% | 45.88% | 41.45% | 5.00% | 2.92% | 18.30688 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-activation-distribution__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.71511 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 36.28% | 35.58% | 33.85% | 0.00% | 4.47% | 5.12856 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 42.68% | 43.14% | 39.50% | 7.00% | 3.63% | 9.53067 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 43.04% | 43.46% | 40.65% | 6.00% | 3.32% | 13.93277 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 45.72% | 45.74% | 42.15% | 6.00% | 2.37% | 18.33488 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-activation-distribution__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.73698 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-functional-predictions__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.96% | 46.04% | 42.70% | 7.00% | 3.08% | 22.68445 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 38.10% | 37.78% | 35.65% | 1.00% | 2.72% | 5.08293 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 40.43% | 40.42% | 39.20% | 2.00% | 4.05% | 9.49272 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 44.33% | 44.16% | 40.30% | 7.00% | 3.05% | 13.90201 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 45.74% | 46.08% | 41.00% | 6.00% | 2.77% | 18.31130 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-functional-predictions__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 44.96% | 46.04% | 42.70% | 7.00% | 3.08% | 22.72059 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 36.84% | 36.80% | 32.55% | 0.00% | 4.45% | 5.13801 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 42.82% | 41.96% | 40.80% | 6.00% | 4.68% | 9.54011 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 43.28% | 42.98% | 38.25% | 7.00% | 4.80% | 13.94222 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.62% | 45.78% | 40.15% | 7.00% | 2.32% | 18.34432 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-functional-predictions__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 45.86% | 45.62% | 42.00% | 6.00% | 4.40% | 22.74643 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 36.91% | 37.56% | 33.60% | 0.00% | 2.60% | 5.07604 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 41.33% | 41.90% | 39.65% | 3.00% | 4.30% | 9.47814 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 43.96% | 43.92% | 40.30% | 3.00% | 4.60% | 18.28235 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.68445 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 36.91% | 37.56% | 33.60% | 0.00% | 2.60% | 5.07610 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 42.31% | 43.72% | 38.55% | 4.00% | 4.27% | 9.47827 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 45.05% | 45.52% | 41.05% | 4.00% | 2.82% | 18.28261 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.68477 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 36.96% | 36.84% | 33.05% | 1.00% | 3.40% | 5.07659 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 42.84% | 41.82% | 40.15% | 3.00% | 5.45% | 9.47870 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 42.35% | 42.40% | 39.50% | 7.00% | 4.78% | 13.88080 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.34% | 43.90% | 39.75% | 9.00% | 4.42% | 18.28291 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.99% | 44.66% | 40.10% | 8.00% | 4.45% | 22.68501 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 37.77% | 37.78% | 33.95% | 1.00% | 2.32% | 5.07604 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 40.72% | 40.50% | 38.95% | 2.00% | 5.32% | 9.47814 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 42.64% | 43.30% | 39.25% | 4.00% | 3.97% | 13.88025 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.29% | 44.80% | 40.90% | 4.00% | 3.75% | 18.28235 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-gradient-interference__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.96% | 46.04% | 42.70% | 7.00% | 3.08% | 22.68445 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-gradient-interference__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 44.99% | 44.66% | 40.10% | 8.00% | 4.45% | 22.68478 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 37.77% | 37.78% | 33.95% | 1.00% | 2.32% | 5.07661 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 41.86% | 43.48% | 38.75% | 3.00% | 4.00% | 9.47871 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 42.82% | 43.66% | 38.75% | 4.00% | 4.05% | 13.88082 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.62% | 45.20% | 40.75% | 9.00% | 2.80% | 18.28292 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-gradient-interference__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.96% | 46.04% | 42.70% | 7.00% | 3.08% | 22.68503 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 37.77% | 37.78% | 33.95% | 1.00% | 2.32% | 5.07604 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 41.36% | 42.64% | 38.70% | 3.00% | 3.80% | 9.47814 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 43.39% | 43.56% | 39.55% | 10.00% | 4.83% | 13.88025 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 43.86% | 44.86% | 41.20% | 3.00% | 3.55% | 18.28235 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.68445 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 37.77% | 37.78% | 33.95% | 1.00% | 2.32% | 5.07905 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 39.40% | 39.28% | 37.10% | 1.00% | 5.60% | 9.48464 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 43.57% | 43.50% | 41.60% | 4.00% | 3.17% | 13.89000 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 45.37% | 45.10% | 42.15% | 9.00% | 3.20% | 18.29535 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.70071 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 36.97% | 37.80% | 33.20% | 1.00% | 2.50% | 5.10389 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 42.08% | 42.52% | 39.30% | 6.00% | 3.25% | 9.50600 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.81% | 45.04% | 41.95% | 11.00% | 4.52% | 18.31021 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.99% | 44.66% | 40.10% | 8.00% | 4.45% | 22.71231 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 37.80% | 38.46% | 30.40% | 0.00% | 2.97% | 5.07604 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 43.05% | 42.28% | 38.90% | 2.00% | 4.17% | 9.47814 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.82% | 44.30% | 42.65% | 4.00% | 3.28% | 13.88025 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.52% | 44.92% | 40.10% | 3.00% | 3.67% | 18.28235 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-current-historical-js__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.96% | 46.04% | 42.70% | 7.00% | 3.08% | 22.68446 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 37.80% | 37.46% | 36.50% | 2.00% | 2.92% | 5.07627 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 42.16% | 42.56% | 39.70% | 6.00% | 3.70% | 9.47862 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 44.29% | 44.66% | 39.80% | 6.00% | 3.15% | 13.88096 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 45.04% | 44.94% | 42.05% | 8.00% | 3.55% | 18.28329 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-current-historical-js__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.68562 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 36.53% | 36.84% | 33.60% | 0.00% | 4.08% | 5.07799 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 42.41% | 42.98% | 38.95% | 2.00% | 4.20% | 9.48009 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.48% | 44.50% | 40.60% | 8.00% | 2.57% | 13.88220 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.45% | 43.86% | 40.95% | 6.00% | 4.22% | 18.28430 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-current-historical-js__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.68641 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 36.96% | 36.84% | 33.05% | 1.00% | 3.40% | 5.07604 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 42.74% | 43.44% | 39.80% | 4.00% | 2.95% | 9.47814 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 43.57% | 43.92% | 41.65% | 2.00% | 4.08% | 13.88025 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.54% | 45.30% | 41.90% | 6.00% | 3.57% | 18.28235 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-model-update-similarity__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.99% | 44.66% | 40.10% | 8.00% | 4.45% | 22.68445 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 37.77% | 37.78% | 33.95% | 1.00% | 2.32% | 5.07646 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 40.52% | 40.70% | 38.90% | 1.00% | 4.98% | 9.48043 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 42.20% | 42.28% | 38.80% | 6.00% | 3.70% | 13.88414 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 45.32% | 45.70% | 42.10% | 5.00% | 2.90% | 18.28771 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-model-update-similarity__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 44.99% | 44.66% | 40.10% | 8.00% | 4.45% | 22.69122 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 36.58% | 38.24% | 32.85% | 0.00% | 1.67% | 5.08546 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 41.50% | 39.90% | 38.55% | 2.00% | 5.42% | 9.48883 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 42.60% | 44.00% | 39.65% | 10.00% | 3.68% | 13.89134 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.04% | 43.44% | 41.65% | 4.00% | 4.52% | 18.29365 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-model-update-similarity__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.69595 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 37.77% | 36.76% | 33.05% | 1.00% | 3.48% | 5.07604 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 42.52% | 43.36% | 38.20% | 5.00% | 3.45% | 9.47814 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 43.75% | 43.20% | 41.75% | 6.00% | 3.67% | 13.88025 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 44.14% | 45.06% | 39.55% | 7.00% | 2.97% | 18.28235 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.68445 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14 | 42 | 44.99% | 44.66% | 40.10% | 8.00% | 4.45% | 22.70013 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 36.51% | 37.40% | 30.35% | 0.00% | 2.30% | 5.10217 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 43.30% | 44.24% | 39.65% | 7.00% | 2.60% | 9.50428 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.05% | 43.42% | 40.00% | 3.00% | 4.15% | 13.90638 | 60.80% | 3.04000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 44.57% | 45.52% | 40.65% | 3.00% | 4.02% | 18.30849 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__signal-replay-aware-gradients__descriptor-native__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.71059 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-local-k1__policy-own__utility-local__variant-local-k1` | S14 | 42 | 36.29% | 36.94% | 30.10% | 0.00% | 2.88% | 5.07603 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-local-k2__policy-own__utility-local__variant-local-k2` | S14 | 42 | 42.37% | 43.48% | 38.20% | 4.00% | 2.90% | 9.47813 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-local-k4__policy-own__utility-local__variant-local-k4` | S14 | 42 | 44.26% | 45.36% | 39.55% | 5.00% | 3.70% | 18.28234 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-local-k5__policy-own__utility-local__variant-local-k5` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.68444 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-peer-k1__policy-peer__utility-peer__variant-peer-k1` | S14 | 42 | 35.67% | 35.92% | 31.05% | 0.00% | 3.95% | 5.08955 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-peer-k5__policy-peer__utility-peer__variant-peer-k5` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.69798 | 100.00% | 5.00000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-random-k1__policy-random__utility-random__variant-random-k1` | S14 | 42 | 38.12% | 38.72% | 36.70% | 1.00% | 2.92% | 5.07599 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-random-k2__policy-random__utility-random__variant-random-k2` | S14 | 42 | 40.43% | 40.64% | 37.90% | 4.00% | 3.93% | 9.47810 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-random-k4__policy-random__utility-random__variant-random-k4` | S14 | 42 | 44.36% | 44.60% | 40.95% | 1.00% | 3.82% | 18.28230 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-1__fresh-start__selection-server-k1__policy-server__utility-server__variant-server-k1` | S14 | 42 | 35.67% | 35.92% | 31.05% | 0.00% | 3.95% | 5.07935 | 21.60% | 1.08000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-server-k2__policy-server__utility-server__variant-server-k2` | S14 | 42 | 42.66% | 42.90% | 40.40% | 3.00% | 3.23% | 9.48146 | 41.20% | 2.06000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-server-k4__policy-server__utility-server__variant-server-k4` | S14 | 42 | 43.72% | 44.64% | 40.05% | 6.00% | 3.82% | 18.28567 | 80.40% | 4.02000 |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-server-k5__policy-server__utility-server__variant-server-k5` | S14 | 42 | 45.09% | 45.38% | 42.35% | 6.00% | 3.72% | 22.68777 | 100.00% | 5.00000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14N10 | 42 | 30.37% | 29.58% | 24.90% | 0.00% | 4.85% | 5.74997 | 11.80% | 1.18000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-10__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14N10 | 42 | 41.83% | 41.82% | 40.00% | 7.00% | 2.92% | 45.36891 | 100.00% | 10.00000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-2__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14N10 | 42 | 37.13% | 37.46% | 34.00% | 0.00% | 1.67% | 10.15208 | 21.60% | 2.16000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-3__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14N10 | 42 | 38.79% | 39.10% | 36.75% | 4.00% | 4.00% | 14.55418 | 31.40% | 3.14000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-4__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14N10 | 42 | 39.27% | 38.28% | 38.15% | 4.00% | 4.45% | 18.95629 | 41.20% | 4.12000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-5__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14N10 | 42 | 40.22% | 40.50% | 39.10% | 4.00% | 3.20% | 23.35839 | 51.00% | 5.10000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-7__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14N10 | 42 | 40.54% | 40.16% | 38.55% | 4.00% | 4.20% | 32.16260 | 70.60% | 7.06000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-8__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14N10 | 42 | 41.08% | 40.72% | 40.15% | 4.00% | 4.02% | 36.56470 | 80.40% | 8.04000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-9__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | S14N10 | 42 | 40.81% | 40.80% | 38.85% | 3.00% | 3.85% | 40.96681 | 90.20% | 9.02000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14N10 | 42 | 30.37% | 29.58% | 24.90% | 0.00% | 4.85% | 5.75003 | 11.80% | 1.18000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-10__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14N10 | 42 | 41.83% | 41.82% | 40.00% | 7.00% | 2.92% | 45.36955 | 100.00% | 10.00000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-2__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14N10 | 42 | 35.31% | 34.70% | 29.65% | 2.00% | 4.00% | 10.15221 | 21.60% | 2.16000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-3__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14N10 | 42 | 38.60% | 37.72% | 36.95% | 3.00% | 4.65% | 14.55438 | 31.40% | 3.14000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-4__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14N10 | 42 | 40.12% | 40.04% | 38.10% | 4.00% | 3.15% | 18.95654 | 41.20% | 4.12000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-5__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14N10 | 42 | 39.48% | 40.16% | 38.20% | 4.00% | 3.95% | 23.35871 | 51.00% | 5.10000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-7__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14N10 | 42 | 40.34% | 39.94% | 38.90% | 5.00% | 4.22% | 32.16305 | 70.60% | 7.06000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-8__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14N10 | 42 | 41.21% | 40.98% | 39.90% | 6.00% | 3.50% | 36.56522 | 80.40% | 8.04000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-9__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | S14N10 | 42 | 41.31% | 40.40% | 40.15% | 5.00% | 4.20% | 40.96739 | 90.20% | 9.02000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14N10 | 42 | 33.01% | 32.14% | 29.50% | 0.00% | 3.27% | 5.87534 | 11.80% | 1.18000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-10__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14N10 | 42 | 41.83% | 41.82% | 40.00% | 7.00% | 2.92% | 45.49429 | 100.00% | 10.00000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-2__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14N10 | 42 | 36.97% | 36.14% | 32.35% | 0.00% | 3.70% | 10.27745 | 21.60% | 2.16000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-3__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14N10 | 42 | 39.35% | 38.96% | 38.85% | 1.00% | 3.45% | 14.67955 | 31.40% | 3.14000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-4__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14N10 | 42 | 40.51% | 39.86% | 38.90% | 3.00% | 3.15% | 19.08166 | 41.20% | 4.12000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-7__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14N10 | 42 | 41.59% | 40.48% | 40.20% | 6.00% | 3.60% | 32.28797 | 70.60% | 7.06000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-8__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14N10 | 42 | 41.34% | 39.84% | 40.10% | 5.00% | 4.88% | 36.69008 | 80.40% | 8.04000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-9__fresh-start__signal-class-conditional-prototypes__descriptor-defined__reference-peer-reports__operator-native-default__policy-peer__variant-base` | S14N10 | 42 | 41.32% | 41.02% | 38.75% | 5.00% | 4.10% | 41.09218 | 90.20% | 9.02000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-10__fresh-start__selection-full__policy-full` | S14N10 | 42 | 41.73% | 41.06% | 41.00% | 5.00% | 3.55% | 45.36882 | 100.00% | 10.00000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-10__fresh-start__selection-local-k10__policy-own__utility-local__variant-local-k10` | S14N10 | 42 | 41.29% | 40.96% | 39.40% | 6.00% | 3.70% | 45.36889 | 100.00% | 10.00000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-2__fresh-start__selection-local-k2__policy-own__utility-local__variant-local-k2` | S14N10 | 42 | 39.34% | 39.16% | 38.30% | 7.00% | 2.70% | 10.15206 | 21.60% | 2.16000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-3__fresh-start__selection-local-k3__policy-own__utility-local__variant-local-k3` | S14N10 | 42 | 36.86% | 35.74% | 35.25% | 0.00% | 5.57% | 14.55417 | 31.40% | 3.14000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-4__fresh-start__selection-local-k4__policy-own__utility-local__variant-local-k4` | S14N10 | 42 | 39.42% | 39.38% | 38.50% | 5.00% | 3.05% | 18.95627 | 41.20% | 4.12000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-5__fresh-start__selection-local-k5__policy-own__utility-local__variant-local-k5` | S14N10 | 42 | 40.68% | 40.14% | 39.90% | 6.00% | 3.55% | 23.35838 | 51.00% | 5.10000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-6__fresh-start__selection-local-k6__policy-own__utility-local__variant-local-k6` | S14N10 | 42 | 40.63% | 39.36% | 39.05% | 2.00% | 4.15% | 27.76048 | 60.80% | 6.08000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-7__fresh-start__selection-local-k7__policy-own__utility-local__variant-local-k7` | S14N10 | 42 | 39.95% | 39.52% | 38.15% | 1.00% | 3.82% | 32.16258 | 70.60% | 7.06000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-8__fresh-start__selection-local-k8__policy-own__utility-local__variant-local-k8` | S14N10 | 42 | 41.54% | 40.98% | 40.10% | 6.00% | 3.70% | 36.56469 | 80.40% | 8.04000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-9__fresh-start__selection-local-k9__policy-own__utility-local__variant-local-k9` | S14N10 | 42 | 40.91% | 40.46% | 39.70% | 1.00% | 3.82% | 40.96679 | 90.20% | 9.02000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__selection-peer-k1__policy-peer__utility-peer__variant-peer-k1` | S14N10 | 42 | 31.04% | 30.82% | 26.95% | 0.00% | 3.45% | 5.81038 | 11.80% | 1.18000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-2__fresh-start__selection-peer-k2__policy-peer__utility-peer__variant-peer-k2` | S14N10 | 42 | 38.51% | 37.12% | 37.30% | 5.00% | 3.60% | 10.21252 | 21.60% | 2.16000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-3__fresh-start__selection-peer-k3__policy-peer__utility-peer__variant-peer-k3` | S14N10 | 42 | 38.77% | 39.54% | 37.65% | 4.00% | 4.38% | 14.61464 | 31.40% | 3.14000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-4__fresh-start__selection-peer-k4__policy-peer__utility-peer__variant-peer-k4` | S14N10 | 42 | 37.38% | 37.42% | 35.40% | 2.00% | 4.82% | 19.01676 | 41.20% | 4.12000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-5__fresh-start__selection-peer-k5__policy-peer__utility-peer__variant-peer-k5` | S14N10 | 42 | 40.54% | 40.46% | 38.35% | 3.00% | 3.05% | 23.41886 | 51.00% | 5.10000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-7__fresh-start__selection-peer-k7__policy-peer__utility-peer__variant-peer-k7` | S14N10 | 42 | 41.34% | 40.82% | 39.70% | 1.00% | 3.75% | 32.22308 | 70.60% | 7.06000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-8__fresh-start__selection-peer-k8__policy-peer__utility-peer__variant-peer-k8` | S14N10 | 42 | 41.06% | 40.54% | 39.55% | 7.00% | 4.98% | 36.62519 | 80.40% | 8.04000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-9__fresh-start__selection-peer-k9__policy-peer__utility-peer__variant-peer-k9` | S14N10 | 42 | 40.55% | 40.42% | 39.95% | 4.00% | 4.12% | 41.02730 | 90.20% | 9.02000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__selection-random-k1__policy-random__utility-random__variant-random-k1` | S14N10 | 42 | 33.02% | 32.54% | 30.25% | 0.00% | 1.73% | 5.74988 | 11.80% | 1.18000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-2__fresh-start__selection-random-k2__policy-random__utility-random__variant-random-k2` | S14N10 | 42 | 37.68% | 37.60% | 34.05% | 0.00% | 2.67% | 10.15199 | 21.60% | 2.16000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-3__fresh-start__selection-random-k3__policy-random__utility-random__variant-random-k3` | S14N10 | 42 | 39.66% | 39.04% | 38.05% | 10.00% | 4.12% | 14.55409 | 31.40% | 3.14000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-4__fresh-start__selection-random-k4__policy-random__utility-random__variant-random-k4` | S14N10 | 42 | 40.27% | 39.88% | 39.45% | 6.00% | 4.23% | 18.95620 | 41.20% | 4.12000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-5__fresh-start__selection-random-k5__policy-random__utility-random__variant-random-k5` | S14N10 | 42 | 40.58% | 40.28% | 38.90% | 7.00% | 3.82% | 23.35830 | 51.00% | 5.10000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-7__fresh-start__selection-random-k7__policy-random__utility-random__variant-random-k7` | S14N10 | 42 | 40.45% | 40.46% | 38.15% | 3.00% | 3.58% | 32.16251 | 70.60% | 7.06000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-8__fresh-start__selection-random-k8__policy-random__utility-random__variant-random-k8` | S14N10 | 42 | 40.49% | 39.42% | 39.60% | 3.00% | 4.82% | 36.56461 | 80.40% | 8.04000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-9__fresh-start__selection-random-k9__policy-random__utility-random__variant-random-k9` | S14N10 | 42 | 41.13% | 40.70% | 39.15% | 4.00% | 3.92% | 40.96672 | 90.20% | 9.02000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__selection-server-k1__policy-server__utility-server__variant-server-k1` | S14N10 | 42 | 30.44% | 30.46% | 26.70% | 0.00% | 3.42% | 5.75658 | 11.80% | 1.18000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-10__fresh-start__selection-server-k10__policy-server__utility-server__variant-server-k10` | S14N10 | 42 | 41.83% | 41.82% | 40.00% | 7.00% | 2.92% | 45.37552 | 100.00% | 10.00000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-2__fresh-start__selection-server-k2__policy-server__utility-server__variant-server-k2` | S14N10 | 42 | 38.65% | 39.18% | 37.05% | 6.00% | 1.90% | 10.15869 | 21.60% | 2.16000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-3__fresh-start__selection-server-k3__policy-server__utility-server__variant-server-k3` | S14N10 | 42 | 38.99% | 39.90% | 37.65% | 1.00% | 2.95% | 14.56079 | 31.40% | 3.14000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-4__fresh-start__selection-server-k4__policy-server__utility-server__variant-server-k4` | S14N10 | 42 | 38.64% | 38.36% | 37.60% | 2.00% | 4.12% | 18.96290 | 41.20% | 4.12000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-5__fresh-start__selection-server-k5__policy-server__utility-server__variant-server-k5` | S14N10 | 42 | 40.54% | 40.46% | 38.35% | 3.00% | 3.05% | 23.36500 | 51.00% | 5.10000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-7__fresh-start__selection-server-k7__policy-server__utility-server__variant-server-k7` | S14N10 | 42 | 41.34% | 40.82% | 39.70% | 1.00% | 3.75% | 32.16921 | 70.60% | 7.06000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-8__fresh-start__selection-server-k8__policy-server__utility-server__variant-server-k8` | S14N10 | 42 | 41.06% | 40.54% | 39.55% | 7.00% | 4.98% | 36.57131 | 80.40% | 8.04000 |
| `setting-s14n10__seed-42__clients-10__mode-fixed__k-9__fresh-start__selection-server-k9__policy-server__utility-server__variant-server-k9` | S14N10 | 42 | 40.55% | 40.42% | 39.95% | 4.00% | 4.12% | 40.97342 | 90.20% | 9.02000 |

## Stratified summaries

Within each `(setting, exact semantic suffix)` group, these summarize listed completed records. For single-run cells, sample SD is undefined. Bytes are decimal GB. Accuracy/forgetting/participation are reported in percentage points in this table.

| Setting | Condition suffix | n | Test accuracy mean ± sample SD | Validation accuracy mean ± sample SD | Forgetting mean ± SD | Total bytes GB mean ± SD |
| S04 | `fixed-A01-M1-k1` | 1 | 34.070 ± — | 33.280 ± — | 2.550 ± — | 5.076 ± — |
| S04 | `fixed-A01-M1-k2` | 1 | 36.230 ± — | 35.380 ± — | 7.500 ± — | 9.478 ± — |
| S04 | `fixed-A01-M1-k3` | 1 | 41.810 ± — | 40.620 ± — | 5.725 ± — | 13.880 ± — |
| S04 | `fixed-A01-M1-k4` | 1 | 43.700 ± — | 43.640 ± — | 4.700 ± — | 18.282 ± — |
| S04 | `fixed-A01-M1-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.684 ± — |
| S04 | `fixed-A01-M2-k1` | 1 | 32.980 ± — | 31.820 ± — | 5.500 ± — | 5.082 ± — |
| S04 | `fixed-A01-M2-k2` | 1 | 36.780 ± — | 36.880 ± — | 7.100 ± — | 9.490 ± — |
| S04 | `fixed-A01-M2-k3` | 1 | 41.680 ± — | 41.380 ± — | 2.625 ± — | 13.899 ± — |
| S04 | `fixed-A01-M2-k4` | 1 | 43.710 ± — | 44.020 ± — | 4.800 ± — | 18.307 ± — |
| S04 | `fixed-A01-M2-k5` | 1 | 44.340 ± — | 45.320 ± — | 3.575 ± — | 22.715 ± — |
| S04 | `fixed-A01-M3-k1` | 1 | 34.560 ± — | 35.440 ± — | 1.925 ± — | 5.129 ± — |
| S04 | `fixed-A01-M3-k2` | 1 | 41.940 ± — | 41.600 ± — | 5.075 ± — | 9.531 ± — |
| S04 | `fixed-A01-M3-k3` | 1 | 43.380 ± — | 43.540 ± — | 3.275 ± — | 13.933 ± — |
| S04 | `fixed-A01-M3-k4` | 1 | 44.560 ± — | 44.020 ± — | 5.150 ± — | 18.335 ± — |
| S04 | `fixed-A01-M3-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.737 ± — |
| S04 | `fixed-A02-M1-k5` | 1 | 44.340 ± — | 45.320 ± — | 3.575 ± — | 22.684 ± — |
| S04 | `fixed-A02-M2-k1` | 1 | 31.630 ± — | 31.860 ± — | 5.375 ± — | 5.083 ± — |
| S04 | `fixed-A02-M2-k2` | 1 | 36.370 ± — | 36.520 ± — | 7.575 ± — | 9.493 ± — |
| S04 | `fixed-A02-M2-k3` | 1 | 41.890 ± — | 41.980 ± — | 3.250 ± — | 13.902 ± — |
| S04 | `fixed-A02-M2-k4` | 1 | 43.130 ± — | 42.420 ± — | 6.500 ± — | 18.311 ± — |
| S04 | `fixed-A02-M2-k5` | 1 | 44.340 ± — | 45.320 ± — | 3.575 ± — | 22.721 ± — |
| S04 | `fixed-A02-M3-k1` | 1 | 37.580 ± — | 36.700 ± — | 0.950 ± — | 5.138 ± — |
| S04 | `fixed-A02-M3-k2` | 1 | 42.070 ± — | 42.700 ± — | 3.450 ± — | 9.540 ± — |
| S04 | `fixed-A02-M3-k3` | 1 | 42.430 ± — | 41.760 ± — | 5.975 ± — | 13.942 ± — |
| S04 | `fixed-A02-M3-k4` | 1 | 44.400 ± — | 44.680 ± — | 4.350 ± — | 18.344 ± — |
| S04 | `fixed-A02-M3-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.746 ± — |
| S04 | `fixed-A03-M1-k5` | 1 | 44.340 ± — | 45.320 ± — | 3.575 ± — | 22.684 ± — |
| S04 | `fixed-A03-M2-k1` | 1 | 34.070 ± — | 33.280 ± — | 2.550 ± — | 5.076 ± — |
| S04 | `fixed-A03-M2-k2` | 1 | 41.830 ± — | 42.560 ± — | 4.250 ± — | 9.478 ± — |
| S04 | `fixed-A03-M2-k4` | 1 | 43.670 ± — | 44.840 ± — | 4.300 ± — | 18.283 ± — |
| S04 | `fixed-A03-M2-k5` | 1 | 44.750 ± — | 44.300 ± — | 5.025 ± — | 22.685 ± — |
| S04 | `fixed-A03-M3-k1` | 1 | 32.980 ± — | 31.820 ± — | 5.500 ± — | 5.077 ± — |
| S04 | `fixed-A03-M3-k2` | 1 | 36.300 ± — | 35.240 ± — | 8.800 ± — | 9.479 ± — |
| S04 | `fixed-A03-M3-k3` | 1 | 43.010 ± — | 42.460 ± — | 4.325 ± — | 13.881 ± — |
| S04 | `fixed-A03-M3-k4` | 1 | 44.680 ± — | 45.260 ± — | 3.150 ± — | 18.283 ± — |
| S04 | `fixed-A03-M3-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.685 ± — |
| S04 | `fixed-A04-M1-k1` | 1 | 34.070 ± — | 33.280 ± — | 2.550 ± — | 5.076 ± — |
| S04 | `fixed-A04-M1-k2` | 1 | 43.320 ± — | 43.300 ± — | 3.550 ± — | 9.478 ± — |
| S04 | `fixed-A04-M1-k3` | 1 | 42.360 ± — | 42.600 ± — | 3.975 ± — | 13.880 ± — |
| S04 | `fixed-A04-M1-k4` | 1 | 42.900 ± — | 43.660 ± — | 4.025 ± — | 18.282 ± — |
| S04 | `fixed-A04-M1-k5` | 1 | 44.750 ± — | 44.300 ± — | 5.025 ± — | 22.684 ± — |
| S04 | `fixed-A04-M2-k5` | 1 | 44.750 ± — | 44.300 ± — | 5.025 ± — | 22.685 ± — |
| S04 | `fixed-A04-M3-k1` | 1 | 32.980 ± — | 31.820 ± — | 5.500 ± — | 5.077 ± — |
| S04 | `fixed-A04-M3-k2` | 1 | 37.030 ± — | 37.200 ± — | 8.425 ± — | 9.479 ± — |
| S04 | `fixed-A04-M3-k3` | 1 | 41.480 ± — | 41.940 ± — | 4.500 ± — | 13.881 ± — |
| S04 | `fixed-A04-M3-k4` | 1 | 43.120 ± — | 44.120 ± — | 3.975 ± — | 18.283 ± — |
| S04 | `fixed-A04-M3-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.685 ± — |
| S04 | `fixed-A05-M1-k1` | 1 | 34.070 ± — | 33.280 ± — | 2.550 ± — | 5.076 ± — |
| S04 | `fixed-A05-M1-k2` | 1 | 41.520 ± — | 41.580 ± — | 4.450 ± — | 9.478 ± — |
| S04 | `fixed-A05-M1-k3` | 1 | 41.310 ± — | 42.200 ± — | 3.750 ± — | 13.880 ± — |
| S04 | `fixed-A05-M1-k4` | 1 | 45.210 ± — | 43.600 ± — | 4.875 ± — | 18.282 ± — |
| S04 | `fixed-A05-M1-k5` | 1 | 44.340 ± — | 45.320 ± — | 3.575 ± — | 22.684 ± — |
| S04 | `fixed-A05-M2-k1` | 1 | 34.830 ± — | 34.020 ± — | 3.200 ± — | 5.079 ± — |
| S04 | `fixed-A05-M2-k2` | 1 | 35.270 ± — | 35.780 ± — | 8.075 ± — | 9.485 ± — |
| S04 | `fixed-A05-M2-k3` | 1 | 41.130 ± — | 41.180 ± — | 5.325 ± — | 13.890 ± — |
| S04 | `fixed-A05-M2-k4` | 1 | 44.130 ± — | 44.740 ± — | 4.300 ± — | 18.295 ± — |
| S04 | `fixed-A05-M2-k5` | 1 | 44.750 ± — | 44.300 ± — | 5.025 ± — | 22.701 ± — |
| S04 | `fixed-A05-M3-k1` | 1 | 33.660 ± — | 33.640 ± — | 4.550 ± — | 5.104 ± — |
| S04 | `fixed-A05-M3-k2` | 1 | 42.130 ± — | 42.180 ± — | 4.300 ± — | 9.506 ± — |
| S04 | `fixed-A05-M3-k4` | 1 | 44.830 ± — | 43.360 ± — | 6.000 ± — | 18.310 ± — |
| S04 | `fixed-A05-M3-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.712 ± — |
| S04 | `fixed-A06-M1-k1` | 1 | 34.270 ± — | 33.900 ± — | 4.350 ± — | 5.076 ± — |
| S04 | `fixed-A06-M1-k2` | 1 | 38.120 ± — | 36.300 ± — | 6.675 ± — | 9.478 ± — |
| S04 | `fixed-A06-M1-k3` | 1 | 36.910 ± — | 36.660 ± — | 9.000 ± — | 13.880 ± — |
| S04 | `fixed-A06-M1-k4` | 1 | 42.520 ± — | 42.980 ± — | 4.325 ± — | 18.282 ± — |
| S04 | `fixed-A06-M1-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.684 ± — |
| S04 | `fixed-A06-M2-k1` | 1 | 31.490 ± — | 31.180 ± — | 6.400 ± — | 5.076 ± — |
| S04 | `fixed-A06-M2-k2` | 1 | 37.080 ± — | 36.900 ± — | 7.050 ± — | 9.479 ± — |
| S04 | `fixed-A06-M2-k3` | 1 | 41.380 ± — | 40.740 ± — | 5.025 ± — | 13.881 ± — |
| S04 | `fixed-A06-M2-k4` | 1 | 43.650 ± — | 44.360 ± — | 3.575 ± — | 18.283 ± — |
| S04 | `fixed-A06-M2-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.686 ± — |
| S04 | `fixed-A06-M3-k1` | 1 | 33.840 ± — | 33.460 ± — | 3.575 ± — | 5.078 ± — |
| S04 | `fixed-A06-M3-k2` | 1 | 42.050 ± — | 41.480 ± — | 4.950 ± — | 9.480 ± — |
| S04 | `fixed-A06-M3-k3` | 1 | 43.180 ± — | 43.780 ± — | 3.525 ± — | 13.882 ± — |
| S04 | `fixed-A06-M3-k4` | 1 | 43.420 ± — | 44.160 ± — | 5.200 ± — | 18.284 ± — |
| S04 | `fixed-A06-M3-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.686 ± — |
| S04 | `fixed-A07-M1-k1` | 1 | 32.980 ± — | 31.820 ± — | 5.500 ± — | 5.076 ± — |
| S04 | `fixed-A07-M1-k2` | 1 | 37.370 ± — | 36.960 ± — | 7.975 ± — | 9.478 ± — |
| S04 | `fixed-A07-M1-k3` | 1 | 37.610 ± — | 37.560 ± — | 7.700 ± — | 13.880 ± — |
| S04 | `fixed-A07-M1-k4` | 1 | 42.220 ± — | 42.580 ± — | 4.400 ± — | 18.282 ± — |
| S04 | `fixed-A07-M1-k5` | 1 | 44.750 ± — | 44.300 ± — | 5.025 ± — | 22.684 ± — |
| S04 | `fixed-A07-M2-k1` | 1 | 34.070 ± — | 33.280 ± — | 2.550 ± — | 5.076 ± — |
| S04 | `fixed-A07-M2-k2` | 1 | 37.100 ± — | 38.520 ± — | 6.525 ± — | 9.480 ± — |
| S04 | `fixed-A07-M2-k3` | 1 | 42.930 ± — | 43.280 ± — | 2.950 ± — | 13.884 ± — |
| S04 | `fixed-A07-M2-k4` | 1 | 44.190 ± — | 43.940 ± — | 4.625 ± — | 18.288 ± — |
| S04 | `fixed-A07-M2-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.691 ± — |
| S04 | `fixed-A07-M3-k1` | 1 | 34.610 ± — | 33.920 ± — | 4.175 ± — | 5.085 ± — |
| S04 | `fixed-A07-M3-k2` | 1 | 41.780 ± — | 41.380 ± — | 5.000 ± — | 9.489 ± — |
| S04 | `fixed-A07-M3-k3` | 1 | 42.420 ± — | 43.960 ± — | 2.825 ± — | 13.891 ± — |
| S04 | `fixed-A07-M3-k4` | 1 | 43.010 ± — | 42.680 ± — | 5.775 ± — | 18.294 ± — |
| S04 | `fixed-A07-M3-k5` | 1 | 44.750 ± — | 44.300 ± — | 5.025 ± — | 22.696 ± — |
| S04 | `fixed-A08-M1-k1` | 1 | 31.240 ± — | 30.500 ± — | 7.675 ± — | 5.076 ± — |
| S04 | `fixed-A08-M1-k2` | 1 | 41.930 ± — | 41.180 ± — | 4.325 ± — | 9.478 ± — |
| S04 | `fixed-A08-M1-k3` | 1 | 43.190 ± — | 42.560 ± — | 4.400 ± — | 13.880 ± — |
| S04 | `fixed-A08-M1-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.684 ± — |
| S04 | `fixed-A08-M2-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.700 ± — |
| S04 | `fixed-A08-M3-k1` | 1 | 36.970 ± — | 36.560 ± — | 1.375 ± — | 5.102 ± — |
| S04 | `fixed-A08-M3-k2` | 1 | 41.930 ± — | 41.620 ± — | 6.125 ± — | 9.504 ± — |
| S04 | `fixed-A08-M3-k3` | 1 | 43.300 ± — | 42.840 ± — | 4.625 ± — | 13.906 ± — |
| S04 | `fixed-A08-M3-k4` | 1 | 43.530 ± — | 42.360 ± — | 6.525 ± — | 18.308 ± — |
| S04 | `fixed-A08-M3-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.711 ± — |
| S04 | `local-k1` | 1 | 31.930 ± — | 31.920 ± — | 6.725 ± — | 5.076 ± — |
| S04 | `local-k2` | 1 | 42.450 ± — | 42.060 ± — | 3.425 ± — | 9.478 ± — |
| S04 | `local-k4` | 1 | 43.530 ± — | 42.640 ± — | 5.475 ± — | 18.282 ± — |
| S04 | `local-k5` | 1 | 44.750 ± — | 44.300 ± — | 5.025 ± — | 22.684 ± — |
| S04 | `peer-k1` | 1 | 31.930 ± — | 31.920 ± — | 6.725 ± — | 5.090 ± — |
| S04 | `peer-k2` | 1 | 38.760 ± — | 39.280 ± — | 6.375 ± — | 9.492 ± — |
| S04 | `peer-k4` | 1 | 42.900 ± — | 43.540 ± — | 4.075 ± — | 18.296 ± — |
| S04 | `peer-k5` | 1 | 44.750 ± — | 44.300 ± — | 5.025 ± — | 22.698 ± — |
| S04 | `random-k1` | 1 | 36.350 ± — | 36.420 ± — | 0.750 ± — | 5.076 ± — |
| S04 | `random-k2` | 1 | 42.440 ± — | 43.320 ± — | 3.475 ± — | 9.478 ± — |
| S04 | `random-k4` | 1 | 43.990 ± — | 43.240 ± — | 4.675 ± — | 18.282 ± — |
| S04 | `server-k1` | 1 | 31.930 ± — | 31.920 ± — | 6.725 ± — | 5.079 ± — |
| S04 | `server-k2` | 1 | 38.660 ± — | 39.220 ± — | 6.325 ± — | 9.481 ± — |
| S04 | `server-k4` | 1 | 42.900 ± — | 43.540 ± — | 4.075 ± — | 18.286 ± — |
| S04 | `server-k5` | 1 | 44.380 ± — | 44.900 ± — | 4.350 ± — | 22.688 ± — |
| S14 | `fixed-A01-M1-k1` | 1 | 37.770 ± — | 37.780 ± — | 2.325 ± — | 5.076 ± — |
| S14 | `fixed-A01-M1-k2` | 1 | 42.500 ± — | 42.420 ± — | 3.925 ± — | 9.478 ± — |
| S14 | `fixed-A01-M1-k3` | 1 | 44.090 ± — | 44.740 ± — | 2.500 ± — | 13.880 ± — |
| S14 | `fixed-A01-M1-k4` | 1 | 43.720 ± — | 45.000 ± — | 3.875 ± — | 18.282 ± — |
| S14 | `fixed-A01-M1-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.684 ± — |
| S14 | `fixed-A01-M2-k1` | 1 | 36.960 ± — | 36.840 ± — | 3.400 ± — | 5.082 ± — |
| S14 | `fixed-A01-M2-k2` | 1 | 42.480 ± — | 42.560 ± — | 3.150 ± — | 9.490 ± — |
| S14 | `fixed-A01-M2-k3` | 1 | 42.650 ± — | 43.560 ± — | 2.525 ± — | 13.899 ± — |
| S14 | `fixed-A01-M2-k4` | 1 | 44.920 ± — | 45.880 ± — | 2.925 ± — | 18.307 ± — |
| S14 | `fixed-A01-M2-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.715 ± — |
| S14 | `fixed-A01-M3-k1` | 1 | 36.280 ± — | 35.580 ± — | 4.475 ± — | 5.129 ± — |
| S14 | `fixed-A01-M3-k2` | 1 | 42.680 ± — | 43.140 ± — | 3.625 ± — | 9.531 ± — |
| S14 | `fixed-A01-M3-k3` | 1 | 43.040 ± — | 43.460 ± — | 3.325 ± — | 13.933 ± — |
| S14 | `fixed-A01-M3-k4` | 1 | 45.720 ± — | 45.740 ± — | 2.375 ± — | 18.335 ± — |
| S14 | `fixed-A01-M3-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.737 ± — |
| S14 | `fixed-A02-M1-k5` | 1 | 44.960 ± — | 46.040 ± — | 3.075 ± — | 22.684 ± — |
| S14 | `fixed-A02-M2-k1` | 1 | 38.100 ± — | 37.780 ± — | 2.725 ± — | 5.083 ± — |
| S14 | `fixed-A02-M2-k2` | 1 | 40.430 ± — | 40.420 ± — | 4.050 ± — | 9.493 ± — |
| S14 | `fixed-A02-M2-k3` | 1 | 44.330 ± — | 44.160 ± — | 3.050 ± — | 13.902 ± — |
| S14 | `fixed-A02-M2-k4` | 1 | 45.740 ± — | 46.080 ± — | 2.775 ± — | 18.311 ± — |
| S14 | `fixed-A02-M2-k5` | 1 | 44.960 ± — | 46.040 ± — | 3.075 ± — | 22.721 ± — |
| S14 | `fixed-A02-M3-k1` | 1 | 36.840 ± — | 36.800 ± — | 4.450 ± — | 5.138 ± — |
| S14 | `fixed-A02-M3-k2` | 1 | 42.820 ± — | 41.960 ± — | 4.675 ± — | 9.540 ± — |
| S14 | `fixed-A02-M3-k3` | 1 | 43.280 ± — | 42.980 ± — | 4.800 ± — | 13.942 ± — |
| S14 | `fixed-A02-M3-k4` | 1 | 44.620 ± — | 45.780 ± — | 2.325 ± — | 18.344 ± — |
| S14 | `fixed-A02-M3-k5` | 1 | 45.860 ± — | 45.620 ± — | 4.400 ± — | 22.746 ± — |
| S14 | `fixed-A03-M1-k1` | 1 | 36.910 ± — | 37.560 ± — | 2.600 ± — | 5.076 ± — |
| S14 | `fixed-A03-M1-k2` | 1 | 41.330 ± — | 41.900 ± — | 4.300 ± — | 9.478 ± — |
| S14 | `fixed-A03-M1-k4` | 1 | 43.960 ± — | 43.920 ± — | 4.600 ± — | 18.282 ± — |
| S14 | `fixed-A03-M1-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.684 ± — |
| S14 | `fixed-A03-M2-k1` | 1 | 36.910 ± — | 37.560 ± — | 2.600 ± — | 5.076 ± — |
| S14 | `fixed-A03-M2-k2` | 1 | 42.310 ± — | 43.720 ± — | 4.275 ± — | 9.478 ± — |
| S14 | `fixed-A03-M2-k4` | 1 | 45.050 ± — | 45.520 ± — | 2.825 ± — | 18.283 ± — |
| S14 | `fixed-A03-M2-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.685 ± — |
| S14 | `fixed-A03-M3-k1` | 1 | 36.960 ± — | 36.840 ± — | 3.400 ± — | 5.077 ± — |
| S14 | `fixed-A03-M3-k2` | 1 | 42.840 ± — | 41.820 ± — | 5.450 ± — | 9.479 ± — |
| S14 | `fixed-A03-M3-k3` | 1 | 42.350 ± — | 42.400 ± — | 4.775 ± — | 13.881 ± — |
| S14 | `fixed-A03-M3-k4` | 1 | 44.340 ± — | 43.900 ± — | 4.425 ± — | 18.283 ± — |
| S14 | `fixed-A03-M3-k5` | 1 | 44.990 ± — | 44.660 ± — | 4.450 ± — | 22.685 ± — |
| S14 | `fixed-A04-M1-k1` | 1 | 37.770 ± — | 37.780 ± — | 2.325 ± — | 5.076 ± — |
| S14 | `fixed-A04-M1-k2` | 1 | 40.720 ± — | 40.500 ± — | 5.325 ± — | 9.478 ± — |
| S14 | `fixed-A04-M1-k3` | 1 | 42.640 ± — | 43.300 ± — | 3.975 ± — | 13.880 ± — |
| S14 | `fixed-A04-M1-k4` | 1 | 44.290 ± — | 44.800 ± — | 3.750 ± — | 18.282 ± — |
| S14 | `fixed-A04-M1-k5` | 1 | 44.960 ± — | 46.040 ± — | 3.075 ± — | 22.684 ± — |
| S14 | `fixed-A04-M2-k5` | 1 | 44.990 ± — | 44.660 ± — | 4.450 ± — | 22.685 ± — |
| S14 | `fixed-A04-M3-k1` | 1 | 37.770 ± — | 37.780 ± — | 2.325 ± — | 5.077 ± — |
| S14 | `fixed-A04-M3-k2` | 1 | 41.860 ± — | 43.480 ± — | 4.000 ± — | 9.479 ± — |
| S14 | `fixed-A04-M3-k3` | 1 | 42.820 ± — | 43.660 ± — | 4.050 ± — | 13.881 ± — |
| S14 | `fixed-A04-M3-k4` | 1 | 44.620 ± — | 45.200 ± — | 2.800 ± — | 18.283 ± — |
| S14 | `fixed-A04-M3-k5` | 1 | 44.960 ± — | 46.040 ± — | 3.075 ± — | 22.685 ± — |
| S14 | `fixed-A05-M1-k1` | 1 | 37.770 ± — | 37.780 ± — | 2.325 ± — | 5.076 ± — |
| S14 | `fixed-A05-M1-k2` | 1 | 41.360 ± — | 42.640 ± — | 3.800 ± — | 9.478 ± — |
| S14 | `fixed-A05-M1-k3` | 1 | 43.390 ± — | 43.560 ± — | 4.825 ± — | 13.880 ± — |
| S14 | `fixed-A05-M1-k4` | 1 | 43.860 ± — | 44.860 ± — | 3.550 ± — | 18.282 ± — |
| S14 | `fixed-A05-M1-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.684 ± — |
| S14 | `fixed-A05-M2-k1` | 1 | 37.770 ± — | 37.780 ± — | 2.325 ± — | 5.079 ± — |
| S14 | `fixed-A05-M2-k2` | 1 | 39.400 ± — | 39.280 ± — | 5.600 ± — | 9.485 ± — |
| S14 | `fixed-A05-M2-k3` | 1 | 43.570 ± — | 43.500 ± — | 3.175 ± — | 13.890 ± — |
| S14 | `fixed-A05-M2-k4` | 1 | 45.370 ± — | 45.100 ± — | 3.200 ± — | 18.295 ± — |
| S14 | `fixed-A05-M2-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.701 ± — |
| S14 | `fixed-A05-M3-k1` | 1 | 36.970 ± — | 37.800 ± — | 2.500 ± — | 5.104 ± — |
| S14 | `fixed-A05-M3-k2` | 1 | 42.080 ± — | 42.520 ± — | 3.250 ± — | 9.506 ± — |
| S14 | `fixed-A05-M3-k4` | 1 | 44.810 ± — | 45.040 ± — | 4.525 ± — | 18.310 ± — |
| S14 | `fixed-A05-M3-k5` | 1 | 44.990 ± — | 44.660 ± — | 4.450 ± — | 22.712 ± — |
| S14 | `fixed-A06-M1-k1` | 1 | 37.800 ± — | 38.460 ± — | 2.975 ± — | 5.076 ± — |
| S14 | `fixed-A06-M1-k2` | 1 | 43.050 ± — | 42.280 ± — | 4.175 ± — | 9.478 ± — |
| S14 | `fixed-A06-M1-k3` | 1 | 44.820 ± — | 44.300 ± — | 3.275 ± — | 13.880 ± — |
| S14 | `fixed-A06-M1-k4` | 1 | 44.520 ± — | 44.920 ± — | 3.675 ± — | 18.282 ± — |
| S14 | `fixed-A06-M1-k5` | 1 | 44.960 ± — | 46.040 ± — | 3.075 ± — | 22.684 ± — |
| S14 | `fixed-A06-M2-k1` | 1 | 37.800 ± — | 37.460 ± — | 2.925 ± — | 5.076 ± — |
| S14 | `fixed-A06-M2-k2` | 1 | 42.160 ± — | 42.560 ± — | 3.700 ± — | 9.479 ± — |
| S14 | `fixed-A06-M2-k3` | 1 | 44.290 ± — | 44.660 ± — | 3.150 ± — | 13.881 ± — |
| S14 | `fixed-A06-M2-k4` | 1 | 45.040 ± — | 44.940 ± — | 3.550 ± — | 18.283 ± — |
| S14 | `fixed-A06-M2-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.686 ± — |
| S14 | `fixed-A06-M3-k1` | 1 | 36.530 ± — | 36.840 ± — | 4.075 ± — | 5.078 ± — |
| S14 | `fixed-A06-M3-k2` | 1 | 42.410 ± — | 42.980 ± — | 4.200 ± — | 9.480 ± — |
| S14 | `fixed-A06-M3-k3` | 1 | 44.480 ± — | 44.500 ± — | 2.575 ± — | 13.882 ± — |
| S14 | `fixed-A06-M3-k4` | 1 | 44.450 ± — | 43.860 ± — | 4.225 ± — | 18.284 ± — |
| S14 | `fixed-A06-M3-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.686 ± — |
| S14 | `fixed-A07-M1-k1` | 1 | 36.960 ± — | 36.840 ± — | 3.400 ± — | 5.076 ± — |
| S14 | `fixed-A07-M1-k2` | 1 | 42.740 ± — | 43.440 ± — | 2.950 ± — | 9.478 ± — |
| S14 | `fixed-A07-M1-k3` | 1 | 43.570 ± — | 43.920 ± — | 4.075 ± — | 13.880 ± — |
| S14 | `fixed-A07-M1-k4` | 1 | 44.540 ± — | 45.300 ± — | 3.575 ± — | 18.282 ± — |
| S14 | `fixed-A07-M1-k5` | 1 | 44.990 ± — | 44.660 ± — | 4.450 ± — | 22.684 ± — |
| S14 | `fixed-A07-M2-k1` | 1 | 37.770 ± — | 37.780 ± — | 2.325 ± — | 5.076 ± — |
| S14 | `fixed-A07-M2-k2` | 1 | 40.520 ± — | 40.700 ± — | 4.975 ± — | 9.480 ± — |
| S14 | `fixed-A07-M2-k3` | 1 | 42.200 ± — | 42.280 ± — | 3.700 ± — | 13.884 ± — |
| S14 | `fixed-A07-M2-k4` | 1 | 45.320 ± — | 45.700 ± — | 2.900 ± — | 18.288 ± — |
| S14 | `fixed-A07-M2-k5` | 1 | 44.990 ± — | 44.660 ± — | 4.450 ± — | 22.691 ± — |
| S14 | `fixed-A07-M3-k1` | 1 | 36.580 ± — | 38.240 ± — | 1.675 ± — | 5.085 ± — |
| S14 | `fixed-A07-M3-k2` | 1 | 41.500 ± — | 39.900 ± — | 5.425 ± — | 9.489 ± — |
| S14 | `fixed-A07-M3-k3` | 1 | 42.600 ± — | 44.000 ± — | 3.675 ± — | 13.891 ± — |
| S14 | `fixed-A07-M3-k4` | 1 | 44.040 ± — | 43.440 ± — | 4.525 ± — | 18.294 ± — |
| S14 | `fixed-A07-M3-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.696 ± — |
| S14 | `fixed-A08-M1-k1` | 1 | 37.770 ± — | 36.760 ± — | 3.475 ± — | 5.076 ± — |
| S14 | `fixed-A08-M1-k2` | 1 | 42.520 ± — | 43.360 ± — | 3.450 ± — | 9.478 ± — |
| S14 | `fixed-A08-M1-k3` | 1 | 43.750 ± — | 43.200 ± — | 3.675 ± — | 13.880 ± — |
| S14 | `fixed-A08-M1-k4` | 1 | 44.140 ± — | 45.060 ± — | 2.975 ± — | 18.282 ± — |
| S14 | `fixed-A08-M1-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.684 ± — |
| S14 | `fixed-A08-M2-k5` | 1 | 44.990 ± — | 44.660 ± — | 4.450 ± — | 22.700 ± — |
| S14 | `fixed-A08-M3-k1` | 1 | 36.510 ± — | 37.400 ± — | 2.300 ± — | 5.102 ± — |
| S14 | `fixed-A08-M3-k2` | 1 | 43.300 ± — | 44.240 ± — | 2.600 ± — | 9.504 ± — |
| S14 | `fixed-A08-M3-k3` | 1 | 44.050 ± — | 43.420 ± — | 4.150 ± — | 13.906 ± — |
| S14 | `fixed-A08-M3-k4` | 1 | 44.570 ± — | 45.520 ± — | 4.025 ± — | 18.308 ± — |
| S14 | `fixed-A08-M3-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.711 ± — |
| S14 | `local-k1` | 1 | 36.290 ± — | 36.940 ± — | 2.875 ± — | 5.076 ± — |
| S14 | `local-k2` | 1 | 42.370 ± — | 43.480 ± — | 2.900 ± — | 9.478 ± — |
| S14 | `local-k4` | 1 | 44.260 ± — | 45.360 ± — | 3.700 ± — | 18.282 ± — |
| S14 | `local-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.684 ± — |
| S14 | `peer-k1` | 1 | 35.670 ± — | 35.920 ± — | 3.950 ± — | 5.090 ± — |
| S14 | `peer-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.698 ± — |
| S14 | `random-k1` | 1 | 38.120 ± — | 38.720 ± — | 2.925 ± — | 5.076 ± — |
| S14 | `random-k2` | 1 | 40.430 ± — | 40.640 ± — | 3.925 ± — | 9.478 ± — |
| S14 | `random-k4` | 1 | 44.360 ± — | 44.600 ± — | 3.825 ± — | 18.282 ± — |
| S14 | `server-k1` | 1 | 35.670 ± — | 35.920 ± — | 3.950 ± — | 5.079 ± — |
| S14 | `server-k2` | 1 | 42.660 ± — | 42.900 ± — | 3.225 ± — | 9.481 ± — |
| S14 | `server-k4` | 1 | 43.720 ± — | 44.640 ± — | 3.825 ± — | 18.286 ± — |
| S14 | `server-k5` | 1 | 45.090 ± — | 45.380 ± — | 3.725 ± — | 22.688 ± — |
| S14N10 | `fixed-A03-M1-k1` | 1 | 30.370 ± — | 29.580 ± — | 4.850 ± — | 5.750 ± — |
| S14N10 | `fixed-A03-M1-k10` | 1 | 41.830 ± — | 41.820 ± — | 2.925 ± — | 45.369 ± — |
| S14N10 | `fixed-A03-M1-k2` | 1 | 37.130 ± — | 37.460 ± — | 1.675 ± — | 10.152 ± — |
| S14N10 | `fixed-A03-M1-k3` | 1 | 38.790 ± — | 39.100 ± — | 4.000 ± — | 14.554 ± — |
| S14N10 | `fixed-A03-M1-k4` | 1 | 39.270 ± — | 38.280 ± — | 4.450 ± — | 18.956 ± — |
| S14N10 | `fixed-A03-M1-k5` | 1 | 40.220 ± — | 40.500 ± — | 3.200 ± — | 23.358 ± — |
| S14N10 | `fixed-A03-M1-k7` | 1 | 40.540 ± — | 40.160 ± — | 4.200 ± — | 32.163 ± — |
| S14N10 | `fixed-A03-M1-k8` | 1 | 41.080 ± — | 40.720 ± — | 4.025 ± — | 36.565 ± — |
| S14N10 | `fixed-A03-M1-k9` | 1 | 40.810 ± — | 40.800 ± — | 3.850 ± — | 40.967 ± — |
| S14N10 | `fixed-A03-M2-k1` | 1 | 30.370 ± — | 29.580 ± — | 4.850 ± — | 5.750 ± — |
| S14N10 | `fixed-A03-M2-k10` | 1 | 41.830 ± — | 41.820 ± — | 2.925 ± — | 45.370 ± — |
| S14N10 | `fixed-A03-M2-k2` | 1 | 35.310 ± — | 34.700 ± — | 4.000 ± — | 10.152 ± — |
| S14N10 | `fixed-A03-M2-k3` | 1 | 38.600 ± — | 37.720 ± — | 4.650 ± — | 14.554 ± — |
| S14N10 | `fixed-A03-M2-k4` | 1 | 40.120 ± — | 40.040 ± — | 3.150 ± — | 18.957 ± — |
| S14N10 | `fixed-A03-M2-k5` | 1 | 39.480 ± — | 40.160 ± — | 3.950 ± — | 23.359 ± — |
| S14N10 | `fixed-A03-M2-k7` | 1 | 40.340 ± — | 39.940 ± — | 4.225 ± — | 32.163 ± — |
| S14N10 | `fixed-A03-M2-k8` | 1 | 41.210 ± — | 40.980 ± — | 3.500 ± — | 36.565 ± — |
| S14N10 | `fixed-A03-M2-k9` | 1 | 41.310 ± — | 40.400 ± — | 4.200 ± — | 40.967 ± — |
| S14N10 | `fixed-A05-M3-k1` | 1 | 33.010 ± — | 32.140 ± — | 3.275 ± — | 5.875 ± — |
| S14N10 | `fixed-A05-M3-k10` | 1 | 41.830 ± — | 41.820 ± — | 2.925 ± — | 45.494 ± — |
| S14N10 | `fixed-A05-M3-k2` | 1 | 36.970 ± — | 36.140 ± — | 3.700 ± — | 10.277 ± — |
| S14N10 | `fixed-A05-M3-k3` | 1 | 39.350 ± — | 38.960 ± — | 3.450 ± — | 14.680 ± — |
| S14N10 | `fixed-A05-M3-k4` | 1 | 40.510 ± — | 39.860 ± — | 3.150 ± — | 19.082 ± — |
| S14N10 | `fixed-A05-M3-k7` | 1 | 41.590 ± — | 40.480 ± — | 3.600 ± — | 32.288 ± — |
| S14N10 | `fixed-A05-M3-k8` | 1 | 41.340 ± — | 39.840 ± — | 4.875 ± — | 36.690 ± — |
| S14N10 | `fixed-A05-M3-k9` | 1 | 41.320 ± — | 41.020 ± — | 4.100 ± — | 41.092 ± — |
| S14N10 | `full` | 1 | 41.730 ± — | 41.060 ± — | 3.550 ± — | 45.369 ± — |
| S14N10 | `local-k10` | 1 | 41.290 ± — | 40.960 ± — | 3.700 ± — | 45.369 ± — |
| S14N10 | `local-k2` | 1 | 39.340 ± — | 39.160 ± — | 2.700 ± — | 10.152 ± — |
| S14N10 | `local-k3` | 1 | 36.860 ± — | 35.740 ± — | 5.575 ± — | 14.554 ± — |
| S14N10 | `local-k4` | 1 | 39.420 ± — | 39.380 ± — | 3.050 ± — | 18.956 ± — |
| S14N10 | `local-k5` | 1 | 40.680 ± — | 40.140 ± — | 3.550 ± — | 23.358 ± — |
| S14N10 | `local-k6` | 1 | 40.630 ± — | 39.360 ± — | 4.150 ± — | 27.760 ± — |
| S14N10 | `local-k7` | 1 | 39.950 ± — | 39.520 ± — | 3.825 ± — | 32.163 ± — |
| S14N10 | `local-k8` | 1 | 41.540 ± — | 40.980 ± — | 3.700 ± — | 36.565 ± — |
| S14N10 | `local-k9` | 1 | 40.910 ± — | 40.460 ± — | 3.825 ± — | 40.967 ± — |
| S14N10 | `peer-k1` | 1 | 31.040 ± — | 30.820 ± — | 3.450 ± — | 5.810 ± — |
| S14N10 | `peer-k2` | 1 | 38.510 ± — | 37.120 ± — | 3.600 ± — | 10.213 ± — |
| S14N10 | `peer-k3` | 1 | 38.770 ± — | 39.540 ± — | 4.375 ± — | 14.615 ± — |
| S14N10 | `peer-k4` | 1 | 37.380 ± — | 37.420 ± — | 4.825 ± — | 19.017 ± — |
| S14N10 | `peer-k5` | 1 | 40.540 ± — | 40.460 ± — | 3.050 ± — | 23.419 ± — |
| S14N10 | `peer-k7` | 1 | 41.340 ± — | 40.820 ± — | 3.750 ± — | 32.223 ± — |
| S14N10 | `peer-k8` | 1 | 41.060 ± — | 40.540 ± — | 4.975 ± — | 36.625 ± — |
| S14N10 | `peer-k9` | 1 | 40.550 ± — | 40.420 ± — | 4.125 ± — | 41.027 ± — |
| S14N10 | `random-k1` | 1 | 33.020 ± — | 32.540 ± — | 1.725 ± — | 5.750 ± — |
| S14N10 | `random-k2` | 1 | 37.680 ± — | 37.600 ± — | 2.675 ± — | 10.152 ± — |
| S14N10 | `random-k3` | 1 | 39.660 ± — | 39.040 ± — | 4.125 ± — | 14.554 ± — |
| S14N10 | `random-k4` | 1 | 40.270 ± — | 39.880 ± — | 4.225 ± — | 18.956 ± — |
| S14N10 | `random-k5` | 1 | 40.580 ± — | 40.280 ± — | 3.825 ± — | 23.358 ± — |
| S14N10 | `random-k7` | 1 | 40.450 ± — | 40.460 ± — | 3.575 ± — | 32.163 ± — |
| S14N10 | `random-k8` | 1 | 40.490 ± — | 39.420 ± — | 4.825 ± — | 36.565 ± — |
| S14N10 | `random-k9` | 1 | 41.130 ± — | 40.700 ± — | 3.925 ± — | 40.967 ± — |
| S14N10 | `server-k1` | 1 | 30.440 ± — | 30.460 ± — | 3.425 ± — | 5.757 ± — |
| S14N10 | `server-k10` | 1 | 41.830 ± — | 41.820 ± — | 2.925 ± — | 45.376 ± — |
| S14N10 | `server-k2` | 1 | 38.650 ± — | 39.180 ± — | 1.900 ± — | 10.159 ± — |
| S14N10 | `server-k3` | 1 | 38.990 ± — | 39.900 ± — | 2.950 ± — | 14.561 ± — |
| S14N10 | `server-k4` | 1 | 38.640 ± — | 38.360 ± — | 4.125 ± — | 18.963 ± — |
| S14N10 | `server-k5` | 1 | 40.540 ± — | 40.460 ± — | 3.050 ± — | 23.365 ± — |
| S14N10 | `server-k7` | 1 | 41.340 ± — | 40.820 ± — | 3.750 ± — | 32.169 ± — |
| S14N10 | `server-k8` | 1 | 41.060 ± — | 40.540 ± — | 4.975 ± — | 36.571 ± — |
| S14N10 | `server-k9` | 1 | 40.550 ± — | 40.420 ± — | 4.125 ± — | 40.973 ± — |

## Results by metric: sample mean, sample SD, minimum and maximum

The exact machine-readable table in [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) covers 19 numeric metrics for every `(setting, condition suffix)` group. The compact table below shows primary outcomes; `mean ± sample SD [min, max]`. Accuracy, forgetting and participation are percentages; bytes are decimal GB. A single-run cell has undefined sample SD.

| Setting | Condition | n | Test accuracy % | Validation accuracy % | Test worst-task % | Test worst-class % | Forgetting % | Total bytes GB | Participation % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S04 | `fixed-A01-M1-k1` | 1 | 34.07 ± — [34.07, 34.07] | 33.28 ± — [33.28, 33.28] | 32.55 ± — [32.55, 32.55] | 1.00 ± — [1.00, 1.00] | 2.55 ± — [2.55, 2.55] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A01-M1-k2` | 1 | 36.23 ± — [36.23, 36.23] | 35.38 ± — [35.38, 35.38] | 32.55 ± — [32.55, 32.55] | 0.00 ± — [0.00, 0.00] | 7.50 ± — [7.50, 7.50] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A01-M1-k3` | 1 | 41.81 ± — [41.81, 41.81] | 40.62 ± — [40.62, 40.62] | 39.80 ± — [39.80, 39.80] | 5.00 ± — [5.00, 5.00] | 5.73 ± — [5.73, 5.73] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A01-M1-k4` | 1 | 43.70 ± — [43.70, 43.70] | 43.64 ± — [43.64, 43.64] | 40.25 ± — [40.25, 40.25] | 7.00 ± — [7.00, 7.00] | 4.70 ± — [4.70, 4.70] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A01-M1-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A01-M2-k1` | 1 | 32.98 ± — [32.98, 32.98] | 31.82 ± — [31.82, 31.82] | 30.65 ± — [30.65, 30.65] | 1.00 ± — [1.00, 1.00] | 5.50 ± — [5.50, 5.50] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A01-M2-k2` | 1 | 36.78 ± — [36.78, 36.78] | 36.88 ± — [36.88, 36.88] | 35.45 ± — [35.45, 35.45] | 0.00 ± — [0.00, 0.00] | 7.10 ± — [7.10, 7.10] | 9.49 ± — [9.49, 9.49] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A01-M2-k3` | 1 | 41.68 ± — [41.68, 41.68] | 41.38 ± — [41.38, 41.38] | 39.30 ± — [39.30, 39.30] | 4.00 ± — [4.00, 4.00] | 2.62 ± — [2.62, 2.62] | 13.90 ± — [13.90, 13.90] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A01-M2-k4` | 1 | 43.71 ± — [43.71, 43.71] | 44.02 ± — [44.02, 44.02] | 39.65 ± — [39.65, 39.65] | 12.00 ± — [12.00, 12.00] | 4.80 ± — [4.80, 4.80] | 18.31 ± — [18.31, 18.31] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A01-M2-k5` | 1 | 44.34 ± — [44.34, 44.34] | 45.32 ± — [45.32, 45.32] | 40.25 ± — [40.25, 40.25] | 7.00 ± — [7.00, 7.00] | 3.57 ± — [3.57, 3.57] | 22.72 ± — [22.72, 22.72] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A01-M3-k1` | 1 | 34.56 ± — [34.56, 34.56] | 35.44 ± — [35.44, 35.44] | 32.15 ± — [32.15, 32.15] | 0.00 ± — [0.00, 0.00] | 1.93 ± — [1.93, 1.93] | 5.13 ± — [5.13, 5.13] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A01-M3-k2` | 1 | 41.94 ± — [41.94, 41.94] | 41.60 ± — [41.60, 41.60] | 38.15 ± — [38.15, 38.15] | 7.00 ± — [7.00, 7.00] | 5.07 ± — [5.07, 5.07] | 9.53 ± — [9.53, 9.53] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A01-M3-k3` | 1 | 43.38 ± — [43.38, 43.38] | 43.54 ± — [43.54, 43.54] | 39.05 ± — [39.05, 39.05] | 5.00 ± — [5.00, 5.00] | 3.27 ± — [3.27, 3.27] | 13.93 ± — [13.93, 13.93] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A01-M3-k4` | 1 | 44.56 ± — [44.56, 44.56] | 44.02 ± — [44.02, 44.02] | 41.35 ± — [41.35, 41.35] | 7.00 ± — [7.00, 7.00] | 5.15 ± — [5.15, 5.15] | 18.33 ± — [18.33, 18.33] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A01-M3-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.74 ± — [22.74, 22.74] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A02-M1-k5` | 1 | 44.34 ± — [44.34, 44.34] | 45.32 ± — [45.32, 45.32] | 40.25 ± — [40.25, 40.25] | 7.00 ± — [7.00, 7.00] | 3.57 ± — [3.57, 3.57] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A02-M2-k1` | 1 | 31.63 ± — [31.63, 31.63] | 31.86 ± — [31.86, 31.86] | 29.05 ± — [29.05, 29.05] | 0.00 ± — [0.00, 0.00] | 5.38 ± — [5.38, 5.38] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A02-M2-k2` | 1 | 36.37 ± — [36.37, 36.37] | 36.52 ± — [36.52, 36.52] | 34.15 ± — [34.15, 34.15] | 0.00 ± — [0.00, 0.00] | 7.58 ± — [7.58, 7.58] | 9.49 ± — [9.49, 9.49] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A02-M2-k3` | 1 | 41.89 ± — [41.89, 41.89] | 41.98 ± — [41.98, 41.98] | 38.50 ± — [38.50, 38.50] | 3.00 ± — [3.00, 3.00] | 3.25 ± — [3.25, 3.25] | 13.90 ± — [13.90, 13.90] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A02-M2-k4` | 1 | 43.13 ± — [43.13, 43.13] | 42.42 ± — [42.42, 42.42] | 39.70 ± — [39.70, 39.70] | 6.00 ± — [6.00, 6.00] | 6.50 ± — [6.50, 6.50] | 18.31 ± — [18.31, 18.31] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A02-M2-k5` | 1 | 44.34 ± — [44.34, 44.34] | 45.32 ± — [45.32, 45.32] | 40.25 ± — [40.25, 40.25] | 7.00 ± — [7.00, 7.00] | 3.57 ± — [3.57, 3.57] | 22.72 ± — [22.72, 22.72] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A02-M3-k1` | 1 | 37.58 ± — [37.58, 37.58] | 36.70 ± — [36.70, 36.70] | 36.80 ± — [36.80, 36.80] | 1.00 ± — [1.00, 1.00] | 0.95 ± — [0.95, 0.95] | 5.14 ± — [5.14, 5.14] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A02-M3-k2` | 1 | 42.07 ± — [42.07, 42.07] | 42.70 ± — [42.70, 42.70] | 38.05 ± — [38.05, 38.05] | 4.00 ± — [4.00, 4.00] | 3.45 ± — [3.45, 3.45] | 9.54 ± — [9.54, 9.54] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A02-M3-k3` | 1 | 42.43 ± — [42.43, 42.43] | 41.76 ± — [41.76, 41.76] | 39.80 ± — [39.80, 39.80] | 9.00 ± — [9.00, 9.00] | 5.97 ± — [5.97, 5.97] | 13.94 ± — [13.94, 13.94] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A02-M3-k4` | 1 | 44.40 ± — [44.40, 44.40] | 44.68 ± — [44.68, 44.68] | 40.50 ± — [40.50, 40.50] | 9.00 ± — [9.00, 9.00] | 4.35 ± — [4.35, 4.35] | 18.34 ± — [18.34, 18.34] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A02-M3-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.75 ± — [22.75, 22.75] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A03-M1-k5` | 1 | 44.34 ± — [44.34, 44.34] | 45.32 ± — [45.32, 45.32] | 40.25 ± — [40.25, 40.25] | 7.00 ± — [7.00, 7.00] | 3.57 ± — [3.57, 3.57] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A03-M2-k1` | 1 | 34.07 ± — [34.07, 34.07] | 33.28 ± — [33.28, 33.28] | 32.55 ± — [32.55, 32.55] | 1.00 ± — [1.00, 1.00] | 2.55 ± — [2.55, 2.55] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A03-M2-k2` | 1 | 41.83 ± — [41.83, 41.83] | 42.56 ± — [42.56, 42.56] | 39.10 ± — [39.10, 39.10] | 3.00 ± — [3.00, 3.00] | 4.25 ± — [4.25, 4.25] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A03-M2-k4` | 1 | 43.67 ± — [43.67, 43.67] | 44.84 ± — [44.84, 44.84] | 40.55 ± — [40.55, 40.55] | 6.00 ± — [6.00, 6.00] | 4.30 ± — [4.30, 4.30] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A03-M2-k5` | 1 | 44.75 ± — [44.75, 44.75] | 44.30 ± — [44.30, 44.30] | 41.90 ± — [41.90, 41.90] | 7.00 ± — [7.00, 7.00] | 5.03 ± — [5.03, 5.03] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A03-M3-k1` | 1 | 32.98 ± — [32.98, 32.98] | 31.82 ± — [31.82, 31.82] | 30.65 ± — [30.65, 30.65] | 1.00 ± — [1.00, 1.00] | 5.50 ± — [5.50, 5.50] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A03-M3-k2` | 1 | 36.30 ± — [36.30, 36.30] | 35.24 ± — [35.24, 35.24] | 33.95 ± — [33.95, 33.95] | 1.00 ± — [1.00, 1.00] | 8.80 ± — [8.80, 8.80] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A03-M3-k3` | 1 | 43.01 ± — [43.01, 43.01] | 42.46 ± — [42.46, 42.46] | 39.75 ± — [39.75, 39.75] | 3.00 ± — [3.00, 3.00] | 4.33 ± — [4.33, 4.33] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A03-M3-k4` | 1 | 44.68 ± — [44.68, 44.68] | 45.26 ± — [45.26, 45.26] | 39.90 ± — [39.90, 39.90] | 10.00 ± — [10.00, 10.00] | 3.15 ± — [3.15, 3.15] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A03-M3-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A04-M1-k1` | 1 | 34.07 ± — [34.07, 34.07] | 33.28 ± — [33.28, 33.28] | 32.55 ± — [32.55, 32.55] | 1.00 ± — [1.00, 1.00] | 2.55 ± — [2.55, 2.55] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A04-M1-k2` | 1 | 43.32 ± — [43.32, 43.32] | 43.30 ± — [43.30, 43.30] | 38.75 ± — [38.75, 38.75] | 3.00 ± — [3.00, 3.00] | 3.55 ± — [3.55, 3.55] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A04-M1-k3` | 1 | 42.36 ± — [42.36, 42.36] | 42.60 ± — [42.60, 42.60] | 39.00 ± — [39.00, 39.00] | 4.00 ± — [4.00, 4.00] | 3.98 ± — [3.98, 3.98] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A04-M1-k4` | 1 | 42.90 ± — [42.90, 42.90] | 43.66 ± — [43.66, 43.66] | 40.00 ± — [40.00, 40.00] | 2.00 ± — [2.00, 2.00] | 4.02 ± — [4.02, 4.02] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A04-M1-k5` | 1 | 44.75 ± — [44.75, 44.75] | 44.30 ± — [44.30, 44.30] | 41.90 ± — [41.90, 41.90] | 7.00 ± — [7.00, 7.00] | 5.03 ± — [5.03, 5.03] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A04-M2-k5` | 1 | 44.75 ± — [44.75, 44.75] | 44.30 ± — [44.30, 44.30] | 41.90 ± — [41.90, 41.90] | 7.00 ± — [7.00, 7.00] | 5.03 ± — [5.03, 5.03] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A04-M3-k1` | 1 | 32.98 ± — [32.98, 32.98] | 31.82 ± — [31.82, 31.82] | 30.65 ± — [30.65, 30.65] | 1.00 ± — [1.00, 1.00] | 5.50 ± — [5.50, 5.50] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A04-M3-k2` | 1 | 37.03 ± — [37.03, 37.03] | 37.20 ± — [37.20, 37.20] | 34.30 ± — [34.30, 34.30] | 0.00 ± — [0.00, 0.00] | 8.42 ± — [8.42, 8.42] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A04-M3-k3` | 1 | 41.48 ± — [41.48, 41.48] | 41.94 ± — [41.94, 41.94] | 38.10 ± — [38.10, 38.10] | 6.00 ± — [6.00, 6.00] | 4.50 ± — [4.50, 4.50] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A04-M3-k4` | 1 | 43.12 ± — [43.12, 43.12] | 44.12 ± — [44.12, 44.12] | 38.95 ± — [38.95, 38.95] | 7.00 ± — [7.00, 7.00] | 3.98 ± — [3.98, 3.98] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A04-M3-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A05-M1-k1` | 1 | 34.07 ± — [34.07, 34.07] | 33.28 ± — [33.28, 33.28] | 32.55 ± — [32.55, 32.55] | 1.00 ± — [1.00, 1.00] | 2.55 ± — [2.55, 2.55] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A05-M1-k2` | 1 | 41.52 ± — [41.52, 41.52] | 41.58 ± — [41.58, 41.58] | 38.25 ± — [38.25, 38.25] | 3.00 ± — [3.00, 3.00] | 4.45 ± — [4.45, 4.45] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A05-M1-k3` | 1 | 41.31 ± — [41.31, 41.31] | 42.20 ± — [42.20, 42.20] | 38.80 ± — [38.80, 38.80] | 4.00 ± — [4.00, 4.00] | 3.75 ± — [3.75, 3.75] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A05-M1-k4` | 1 | 45.21 ± — [45.21, 45.21] | 43.60 ± — [43.60, 43.60] | 41.20 ± — [41.20, 41.20] | 9.00 ± — [9.00, 9.00] | 4.88 ± — [4.88, 4.88] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A05-M1-k5` | 1 | 44.34 ± — [44.34, 44.34] | 45.32 ± — [45.32, 45.32] | 40.25 ± — [40.25, 40.25] | 7.00 ± — [7.00, 7.00] | 3.57 ± — [3.57, 3.57] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A05-M2-k1` | 1 | 34.83 ± — [34.83, 34.83] | 34.02 ± — [34.02, 34.02] | 33.50 ± — [33.50, 33.50] | 0.00 ± — [0.00, 0.00] | 3.20 ± — [3.20, 3.20] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A05-M2-k2` | 1 | 35.27 ± — [35.27, 35.27] | 35.78 ± — [35.78, 35.78] | 33.25 ± — [33.25, 33.25] | 0.00 ± — [0.00, 0.00] | 8.08 ± — [8.08, 8.08] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A05-M2-k3` | 1 | 41.13 ± — [41.13, 41.13] | 41.18 ± — [41.18, 41.18] | 37.75 ± — [37.75, 37.75] | 4.00 ± — [4.00, 4.00] | 5.33 ± — [5.33, 5.33] | 13.89 ± — [13.89, 13.89] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A05-M2-k4` | 1 | 44.13 ± — [44.13, 44.13] | 44.74 ± — [44.74, 44.74] | 41.40 ± — [41.40, 41.40] | 9.00 ± — [9.00, 9.00] | 4.30 ± — [4.30, 4.30] | 18.30 ± — [18.30, 18.30] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A05-M2-k5` | 1 | 44.75 ± — [44.75, 44.75] | 44.30 ± — [44.30, 44.30] | 41.90 ± — [41.90, 41.90] | 7.00 ± — [7.00, 7.00] | 5.03 ± — [5.03, 5.03] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A05-M3-k1` | 1 | 33.66 ± — [33.66, 33.66] | 33.64 ± — [33.64, 33.64] | 30.00 ± — [30.00, 30.00] | 0.00 ± — [0.00, 0.00] | 4.55 ± — [4.55, 4.55] | 5.10 ± — [5.10, 5.10] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A05-M3-k2` | 1 | 42.13 ± — [42.13, 42.13] | 42.18 ± — [42.18, 42.18] | 40.20 ± — [40.20, 40.20] | 8.00 ± — [8.00, 8.00] | 4.30 ± — [4.30, 4.30] | 9.51 ± — [9.51, 9.51] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A05-M3-k4` | 1 | 44.83 ± — [44.83, 44.83] | 43.36 ± — [43.36, 43.36] | 41.70 ± — [41.70, 41.70] | 6.00 ± — [6.00, 6.00] | 6.00 ± — [6.00, 6.00] | 18.31 ± — [18.31, 18.31] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A05-M3-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.71 ± — [22.71, 22.71] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A06-M1-k1` | 1 | 34.27 ± — [34.27, 34.27] | 33.90 ± — [33.90, 33.90] | 30.90 ± — [30.90, 30.90] | 0.00 ± — [0.00, 0.00] | 4.35 ± — [4.35, 4.35] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A06-M1-k2` | 1 | 38.12 ± — [38.12, 38.12] | 36.30 ± — [36.30, 36.30] | 35.25 ± — [35.25, 35.25] | 0.00 ± — [0.00, 0.00] | 6.67 ± — [6.67, 6.67] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A06-M1-k3` | 1 | 36.91 ± — [36.91, 36.91] | 36.66 ± — [36.66, 36.66] | 33.00 ± — [33.00, 33.00] | 0.00 ± — [0.00, 0.00] | 9.00 ± — [9.00, 9.00] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A06-M1-k4` | 1 | 42.52 ± — [42.52, 42.52] | 42.98 ± — [42.98, 42.98] | 38.95 ± — [38.95, 38.95] | 2.00 ± — [2.00, 2.00] | 4.32 ± — [4.32, 4.32] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A06-M1-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A06-M2-k1` | 1 | 31.49 ± — [31.49, 31.49] | 31.18 ± — [31.18, 31.18] | 29.70 ± — [29.70, 29.70] | 0.00 ± — [0.00, 0.00] | 6.40 ± — [6.40, 6.40] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A06-M2-k2` | 1 | 37.08 ± — [37.08, 37.08] | 36.90 ± — [36.90, 36.90] | 34.25 ± — [34.25, 34.25] | 0.00 ± — [0.00, 0.00] | 7.05 ± — [7.05, 7.05] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A06-M2-k3` | 1 | 41.38 ± — [41.38, 41.38] | 40.74 ± — [40.74, 40.74] | 38.10 ± — [38.10, 38.10] | 2.00 ± — [2.00, 2.00] | 5.02 ± — [5.02, 5.02] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A06-M2-k4` | 1 | 43.65 ± — [43.65, 43.65] | 44.36 ± — [44.36, 44.36] | 40.35 ± — [40.35, 40.35] | 8.00 ± — [8.00, 8.00] | 3.58 ± — [3.58, 3.58] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A06-M2-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A06-M3-k1` | 1 | 33.84 ± — [33.84, 33.84] | 33.46 ± — [33.46, 33.46] | 31.15 ± — [31.15, 31.15] | 0.00 ± — [0.00, 0.00] | 3.58 ± — [3.58, 3.58] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A06-M3-k2` | 1 | 42.05 ± — [42.05, 42.05] | 41.48 ± — [41.48, 41.48] | 38.20 ± — [38.20, 38.20] | 6.00 ± — [6.00, 6.00] | 4.95 ± — [4.95, 4.95] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A06-M3-k3` | 1 | 43.18 ± — [43.18, 43.18] | 43.78 ± — [43.78, 43.78] | 41.40 ± — [41.40, 41.40] | 7.00 ± — [7.00, 7.00] | 3.52 ± — [3.52, 3.52] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A06-M3-k4` | 1 | 43.42 ± — [43.42, 43.42] | 44.16 ± — [44.16, 44.16] | 38.95 ± — [38.95, 38.95] | 10.00 ± — [10.00, 10.00] | 5.20 ± — [5.20, 5.20] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A06-M3-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A07-M1-k1` | 1 | 32.98 ± — [32.98, 32.98] | 31.82 ± — [31.82, 31.82] | 30.65 ± — [30.65, 30.65] | 1.00 ± — [1.00, 1.00] | 5.50 ± — [5.50, 5.50] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A07-M1-k2` | 1 | 37.37 ± — [37.37, 37.37] | 36.96 ± — [36.96, 36.96] | 35.55 ± — [35.55, 35.55] | 1.00 ± — [1.00, 1.00] | 7.97 ± — [7.97, 7.97] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A07-M1-k3` | 1 | 37.61 ± — [37.61, 37.61] | 37.56 ± — [37.56, 37.56] | 33.80 ± — [33.80, 33.80] | 0.00 ± — [0.00, 0.00] | 7.70 ± — [7.70, 7.70] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A07-M1-k4` | 1 | 42.22 ± — [42.22, 42.22] | 42.58 ± — [42.58, 42.58] | 38.40 ± — [38.40, 38.40] | 1.00 ± — [1.00, 1.00] | 4.40 ± — [4.40, 4.40] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A07-M1-k5` | 1 | 44.75 ± — [44.75, 44.75] | 44.30 ± — [44.30, 44.30] | 41.90 ± — [41.90, 41.90] | 7.00 ± — [7.00, 7.00] | 5.03 ± — [5.03, 5.03] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A07-M2-k1` | 1 | 34.07 ± — [34.07, 34.07] | 33.28 ± — [33.28, 33.28] | 32.55 ± — [32.55, 32.55] | 1.00 ± — [1.00, 1.00] | 2.55 ± — [2.55, 2.55] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A07-M2-k2` | 1 | 37.10 ± — [37.10, 37.10] | 38.52 ± — [38.52, 38.52] | 34.75 ± — [34.75, 34.75] | 1.00 ± — [1.00, 1.00] | 6.52 ± — [6.52, 6.52] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A07-M2-k3` | 1 | 42.93 ± — [42.93, 42.93] | 43.28 ± — [43.28, 43.28] | 39.50 ± — [39.50, 39.50] | 2.00 ± — [2.00, 2.00] | 2.95 ± — [2.95, 2.95] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A07-M2-k4` | 1 | 44.19 ± — [44.19, 44.19] | 43.94 ± — [43.94, 43.94] | 41.10 ± — [41.10, 41.10] | 11.00 ± — [11.00, 11.00] | 4.63 ± — [4.63, 4.63] | 18.29 ± — [18.29, 18.29] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A07-M2-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A07-M3-k1` | 1 | 34.61 ± — [34.61, 34.61] | 33.92 ± — [33.92, 33.92] | 32.60 ± — [32.60, 32.60] | 0.00 ± — [0.00, 0.00] | 4.17 ± — [4.17, 4.17] | 5.09 ± — [5.09, 5.09] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A07-M3-k2` | 1 | 41.78 ± — [41.78, 41.78] | 41.38 ± — [41.38, 41.38] | 39.55 ± — [39.55, 39.55] | 3.00 ± — [3.00, 3.00] | 5.00 ± — [5.00, 5.00] | 9.49 ± — [9.49, 9.49] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A07-M3-k3` | 1 | 42.42 ± — [42.42, 42.42] | 43.96 ± — [43.96, 43.96] | 39.90 ± — [39.90, 39.90] | 8.00 ± — [8.00, 8.00] | 2.82 ± — [2.82, 2.82] | 13.89 ± — [13.89, 13.89] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A07-M3-k4` | 1 | 43.01 ± — [43.01, 43.01] | 42.68 ± — [42.68, 42.68] | 40.35 ± — [40.35, 40.35] | 6.00 ± — [6.00, 6.00] | 5.77 ± — [5.77, 5.77] | 18.29 ± — [18.29, 18.29] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A07-M3-k5` | 1 | 44.75 ± — [44.75, 44.75] | 44.30 ± — [44.30, 44.30] | 41.90 ± — [41.90, 41.90] | 7.00 ± — [7.00, 7.00] | 5.03 ± — [5.03, 5.03] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A08-M1-k1` | 1 | 31.24 ± — [31.24, 31.24] | 30.50 ± — [30.50, 30.50] | 28.85 ± — [28.85, 28.85] | 0.00 ± — [0.00, 0.00] | 7.67 ± — [7.67, 7.67] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A08-M1-k2` | 1 | 41.93 ± — [41.93, 41.93] | 41.18 ± — [41.18, 41.18] | 38.75 ± — [38.75, 38.75] | 5.00 ± — [5.00, 5.00] | 4.32 ± — [4.32, 4.32] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A08-M1-k3` | 1 | 43.19 ± — [43.19, 43.19] | 42.56 ± — [42.56, 42.56] | 40.65 ± — [40.65, 40.65] | 5.00 ± — [5.00, 5.00] | 4.40 ± — [4.40, 4.40] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A08-M1-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A08-M2-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S04 | `fixed-A08-M3-k1` | 1 | 36.97 ± — [36.97, 36.97] | 36.56 ± — [36.56, 36.56] | 32.55 ± — [32.55, 32.55] | 0.00 ± — [0.00, 0.00] | 1.37 ± — [1.37, 1.37] | 5.10 ± — [5.10, 5.10] | 21.60 ± — [21.60, 21.60] |
| S04 | `fixed-A08-M3-k2` | 1 | 41.93 ± — [41.93, 41.93] | 41.62 ± — [41.62, 41.62] | 39.35 ± — [39.35, 39.35] | 4.00 ± — [4.00, 4.00] | 6.12 ± — [6.12, 6.12] | 9.50 ± — [9.50, 9.50] | 41.20 ± — [41.20, 41.20] |
| S04 | `fixed-A08-M3-k3` | 1 | 43.30 ± — [43.30, 43.30] | 42.84 ± — [42.84, 42.84] | 40.85 ± — [40.85, 40.85] | 9.00 ± — [9.00, 9.00] | 4.63 ± — [4.63, 4.63] | 13.91 ± — [13.91, 13.91] | 60.80 ± — [60.80, 60.80] |
| S04 | `fixed-A08-M3-k4` | 1 | 43.53 ± — [43.53, 43.53] | 42.36 ± — [42.36, 42.36] | 39.45 ± — [39.45, 39.45] | 6.00 ± — [6.00, 6.00] | 6.52 ± — [6.52, 6.52] | 18.31 ± — [18.31, 18.31] | 80.40 ± — [80.40, 80.40] |
| S04 | `fixed-A08-M3-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.71 ± — [22.71, 22.71] | 100.00 ± — [100.00, 100.00] |
| S04 | `local-k1` | 1 | 31.93 ± — [31.93, 31.93] | 31.92 ± — [31.92, 31.92] | 29.75 ± — [29.75, 29.75] | 0.00 ± — [0.00, 0.00] | 6.72 ± — [6.72, 6.72] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `local-k2` | 1 | 42.45 ± — [42.45, 42.45] | 42.06 ± — [42.06, 42.06] | 38.45 ± — [38.45, 38.45] | 6.00 ± — [6.00, 6.00] | 3.42 ± — [3.42, 3.42] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `local-k4` | 1 | 43.53 ± — [43.53, 43.53] | 42.64 ± — [42.64, 42.64] | 40.30 ± — [40.30, 40.30] | 6.00 ± — [6.00, 6.00] | 5.47 ± — [5.47, 5.47] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `local-k5` | 1 | 44.75 ± — [44.75, 44.75] | 44.30 ± — [44.30, 44.30] | 41.90 ± — [41.90, 41.90] | 7.00 ± — [7.00, 7.00] | 5.03 ± — [5.03, 5.03] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S04 | `peer-k1` | 1 | 31.93 ± — [31.93, 31.93] | 31.92 ± — [31.92, 31.92] | 29.75 ± — [29.75, 29.75] | 0.00 ± — [0.00, 0.00] | 6.72 ± — [6.72, 6.72] | 5.09 ± — [5.09, 5.09] | 21.60 ± — [21.60, 21.60] |
| S04 | `peer-k2` | 1 | 38.76 ± — [38.76, 38.76] | 39.28 ± — [39.28, 39.28] | 35.85 ± — [35.85, 35.85] | 0.00 ± — [0.00, 0.00] | 6.38 ± — [6.38, 6.38] | 9.49 ± — [9.49, 9.49] | 41.20 ± — [41.20, 41.20] |
| S04 | `peer-k4` | 1 | 42.90 ± — [42.90, 42.90] | 43.54 ± — [43.54, 43.54] | 40.80 ± — [40.80, 40.80] | 3.00 ± — [3.00, 3.00] | 4.07 ± — [4.07, 4.07] | 18.30 ± — [18.30, 18.30] | 80.40 ± — [80.40, 80.40] |
| S04 | `peer-k5` | 1 | 44.75 ± — [44.75, 44.75] | 44.30 ± — [44.30, 44.30] | 41.90 ± — [41.90, 41.90] | 7.00 ± — [7.00, 7.00] | 5.03 ± — [5.03, 5.03] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S04 | `random-k1` | 1 | 36.35 ± — [36.35, 36.35] | 36.42 ± — [36.42, 36.42] | 34.50 ± — [34.50, 34.50] | 0.00 ± — [0.00, 0.00] | 0.75 ± — [0.75, 0.75] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `random-k2` | 1 | 42.44 ± — [42.44, 42.44] | 43.32 ± — [43.32, 43.32] | 38.15 ± — [38.15, 38.15] | 4.00 ± — [4.00, 4.00] | 3.47 ± — [3.47, 3.47] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `random-k4` | 1 | 43.99 ± — [43.99, 43.99] | 43.24 ± — [43.24, 43.24] | 39.75 ± — [39.75, 39.75] | 10.00 ± — [10.00, 10.00] | 4.67 ± — [4.67, 4.67] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S04 | `server-k1` | 1 | 31.93 ± — [31.93, 31.93] | 31.92 ± — [31.92, 31.92] | 29.75 ± — [29.75, 29.75] | 0.00 ± — [0.00, 0.00] | 6.72 ± — [6.72, 6.72] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S04 | `server-k2` | 1 | 38.66 ± — [38.66, 38.66] | 39.22 ± — [39.22, 39.22] | 34.60 ± — [34.60, 34.60] | 1.00 ± — [1.00, 1.00] | 6.32 ± — [6.32, 6.32] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S04 | `server-k4` | 1 | 42.90 ± — [42.90, 42.90] | 43.54 ± — [43.54, 43.54] | 40.80 ± — [40.80, 40.80] | 3.00 ± — [3.00, 3.00] | 4.07 ± — [4.07, 4.07] | 18.29 ± — [18.29, 18.29] | 80.40 ± — [80.40, 80.40] |
| S04 | `server-k5` | 1 | 44.38 ± — [44.38, 44.38] | 44.90 ± — [44.90, 44.90] | 40.30 ± — [40.30, 40.30] | 8.00 ± — [8.00, 8.00] | 4.35 ± — [4.35, 4.35] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A01-M1-k1` | 1 | 37.77 ± — [37.77, 37.77] | 37.78 ± — [37.78, 37.78] | 33.95 ± — [33.95, 33.95] | 1.00 ± — [1.00, 1.00] | 2.32 ± — [2.32, 2.32] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A01-M1-k2` | 1 | 42.50 ± — [42.50, 42.50] | 42.42 ± — [42.42, 42.42] | 38.10 ± — [38.10, 38.10] | 9.00 ± — [9.00, 9.00] | 3.92 ± — [3.92, 3.92] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A01-M1-k3` | 1 | 44.09 ± — [44.09, 44.09] | 44.74 ± — [44.74, 44.74] | 40.55 ± — [40.55, 40.55] | 7.00 ± — [7.00, 7.00] | 2.50 ± — [2.50, 2.50] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A01-M1-k4` | 1 | 43.72 ± — [43.72, 43.72] | 45.00 ± — [45.00, 45.00] | 40.55 ± — [40.55, 40.55] | 7.00 ± — [7.00, 7.00] | 3.87 ± — [3.87, 3.87] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A01-M1-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A01-M2-k1` | 1 | 36.96 ± — [36.96, 36.96] | 36.84 ± — [36.84, 36.84] | 33.05 ± — [33.05, 33.05] | 1.00 ± — [1.00, 1.00] | 3.40 ± — [3.40, 3.40] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A01-M2-k2` | 1 | 42.48 ± — [42.48, 42.48] | 42.56 ± — [42.56, 42.56] | 41.10 ± — [41.10, 41.10] | 0.00 ± — [0.00, 0.00] | 3.15 ± — [3.15, 3.15] | 9.49 ± — [9.49, 9.49] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A01-M2-k3` | 1 | 42.65 ± — [42.65, 42.65] | 43.56 ± — [43.56, 43.56] | 38.95 ± — [38.95, 38.95] | 7.00 ± — [7.00, 7.00] | 2.52 ± — [2.52, 2.52] | 13.90 ± — [13.90, 13.90] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A01-M2-k4` | 1 | 44.92 ± — [44.92, 44.92] | 45.88 ± — [45.88, 45.88] | 41.45 ± — [41.45, 41.45] | 5.00 ± — [5.00, 5.00] | 2.92 ± — [2.92, 2.92] | 18.31 ± — [18.31, 18.31] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A01-M2-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.72 ± — [22.72, 22.72] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A01-M3-k1` | 1 | 36.28 ± — [36.28, 36.28] | 35.58 ± — [35.58, 35.58] | 33.85 ± — [33.85, 33.85] | 0.00 ± — [0.00, 0.00] | 4.47 ± — [4.47, 4.47] | 5.13 ± — [5.13, 5.13] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A01-M3-k2` | 1 | 42.68 ± — [42.68, 42.68] | 43.14 ± — [43.14, 43.14] | 39.50 ± — [39.50, 39.50] | 7.00 ± — [7.00, 7.00] | 3.63 ± — [3.63, 3.63] | 9.53 ± — [9.53, 9.53] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A01-M3-k3` | 1 | 43.04 ± — [43.04, 43.04] | 43.46 ± — [43.46, 43.46] | 40.65 ± — [40.65, 40.65] | 6.00 ± — [6.00, 6.00] | 3.32 ± — [3.32, 3.32] | 13.93 ± — [13.93, 13.93] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A01-M3-k4` | 1 | 45.72 ± — [45.72, 45.72] | 45.74 ± — [45.74, 45.74] | 42.15 ± — [42.15, 42.15] | 6.00 ± — [6.00, 6.00] | 2.37 ± — [2.37, 2.37] | 18.33 ± — [18.33, 18.33] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A01-M3-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.74 ± — [22.74, 22.74] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A02-M1-k5` | 1 | 44.96 ± — [44.96, 44.96] | 46.04 ± — [46.04, 46.04] | 42.70 ± — [42.70, 42.70] | 7.00 ± — [7.00, 7.00] | 3.08 ± — [3.08, 3.08] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A02-M2-k1` | 1 | 38.10 ± — [38.10, 38.10] | 37.78 ± — [37.78, 37.78] | 35.65 ± — [35.65, 35.65] | 1.00 ± — [1.00, 1.00] | 2.72 ± — [2.72, 2.72] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A02-M2-k2` | 1 | 40.43 ± — [40.43, 40.43] | 40.42 ± — [40.42, 40.42] | 39.20 ± — [39.20, 39.20] | 2.00 ± — [2.00, 2.00] | 4.05 ± — [4.05, 4.05] | 9.49 ± — [9.49, 9.49] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A02-M2-k3` | 1 | 44.33 ± — [44.33, 44.33] | 44.16 ± — [44.16, 44.16] | 40.30 ± — [40.30, 40.30] | 7.00 ± — [7.00, 7.00] | 3.05 ± — [3.05, 3.05] | 13.90 ± — [13.90, 13.90] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A02-M2-k4` | 1 | 45.74 ± — [45.74, 45.74] | 46.08 ± — [46.08, 46.08] | 41.00 ± — [41.00, 41.00] | 6.00 ± — [6.00, 6.00] | 2.77 ± — [2.77, 2.77] | 18.31 ± — [18.31, 18.31] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A02-M2-k5` | 1 | 44.96 ± — [44.96, 44.96] | 46.04 ± — [46.04, 46.04] | 42.70 ± — [42.70, 42.70] | 7.00 ± — [7.00, 7.00] | 3.08 ± — [3.08, 3.08] | 22.72 ± — [22.72, 22.72] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A02-M3-k1` | 1 | 36.84 ± — [36.84, 36.84] | 36.80 ± — [36.80, 36.80] | 32.55 ± — [32.55, 32.55] | 0.00 ± — [0.00, 0.00] | 4.45 ± — [4.45, 4.45] | 5.14 ± — [5.14, 5.14] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A02-M3-k2` | 1 | 42.82 ± — [42.82, 42.82] | 41.96 ± — [41.96, 41.96] | 40.80 ± — [40.80, 40.80] | 6.00 ± — [6.00, 6.00] | 4.68 ± — [4.68, 4.68] | 9.54 ± — [9.54, 9.54] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A02-M3-k3` | 1 | 43.28 ± — [43.28, 43.28] | 42.98 ± — [42.98, 42.98] | 38.25 ± — [38.25, 38.25] | 7.00 ± — [7.00, 7.00] | 4.80 ± — [4.80, 4.80] | 13.94 ± — [13.94, 13.94] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A02-M3-k4` | 1 | 44.62 ± — [44.62, 44.62] | 45.78 ± — [45.78, 45.78] | 40.15 ± — [40.15, 40.15] | 7.00 ± — [7.00, 7.00] | 2.32 ± — [2.32, 2.32] | 18.34 ± — [18.34, 18.34] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A02-M3-k5` | 1 | 45.86 ± — [45.86, 45.86] | 45.62 ± — [45.62, 45.62] | 42.00 ± — [42.00, 42.00] | 6.00 ± — [6.00, 6.00] | 4.40 ± — [4.40, 4.40] | 22.75 ± — [22.75, 22.75] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A03-M1-k1` | 1 | 36.91 ± — [36.91, 36.91] | 37.56 ± — [37.56, 37.56] | 33.60 ± — [33.60, 33.60] | 0.00 ± — [0.00, 0.00] | 2.60 ± — [2.60, 2.60] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A03-M1-k2` | 1 | 41.33 ± — [41.33, 41.33] | 41.90 ± — [41.90, 41.90] | 39.65 ± — [39.65, 39.65] | 3.00 ± — [3.00, 3.00] | 4.30 ± — [4.30, 4.30] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A03-M1-k4` | 1 | 43.96 ± — [43.96, 43.96] | 43.92 ± — [43.92, 43.92] | 40.30 ± — [40.30, 40.30] | 3.00 ± — [3.00, 3.00] | 4.60 ± — [4.60, 4.60] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A03-M1-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A03-M2-k1` | 1 | 36.91 ± — [36.91, 36.91] | 37.56 ± — [37.56, 37.56] | 33.60 ± — [33.60, 33.60] | 0.00 ± — [0.00, 0.00] | 2.60 ± — [2.60, 2.60] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A03-M2-k2` | 1 | 42.31 ± — [42.31, 42.31] | 43.72 ± — [43.72, 43.72] | 38.55 ± — [38.55, 38.55] | 4.00 ± — [4.00, 4.00] | 4.27 ± — [4.27, 4.27] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A03-M2-k4` | 1 | 45.05 ± — [45.05, 45.05] | 45.52 ± — [45.52, 45.52] | 41.05 ± — [41.05, 41.05] | 4.00 ± — [4.00, 4.00] | 2.82 ± — [2.82, 2.82] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A03-M2-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A03-M3-k1` | 1 | 36.96 ± — [36.96, 36.96] | 36.84 ± — [36.84, 36.84] | 33.05 ± — [33.05, 33.05] | 1.00 ± — [1.00, 1.00] | 3.40 ± — [3.40, 3.40] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A03-M3-k2` | 1 | 42.84 ± — [42.84, 42.84] | 41.82 ± — [41.82, 41.82] | 40.15 ± — [40.15, 40.15] | 3.00 ± — [3.00, 3.00] | 5.45 ± — [5.45, 5.45] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A03-M3-k3` | 1 | 42.35 ± — [42.35, 42.35] | 42.40 ± — [42.40, 42.40] | 39.50 ± — [39.50, 39.50] | 7.00 ± — [7.00, 7.00] | 4.78 ± — [4.78, 4.78] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A03-M3-k4` | 1 | 44.34 ± — [44.34, 44.34] | 43.90 ± — [43.90, 43.90] | 39.75 ± — [39.75, 39.75] | 9.00 ± — [9.00, 9.00] | 4.42 ± — [4.42, 4.42] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A03-M3-k5` | 1 | 44.99 ± — [44.99, 44.99] | 44.66 ± — [44.66, 44.66] | 40.10 ± — [40.10, 40.10] | 8.00 ± — [8.00, 8.00] | 4.45 ± — [4.45, 4.45] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A04-M1-k1` | 1 | 37.77 ± — [37.77, 37.77] | 37.78 ± — [37.78, 37.78] | 33.95 ± — [33.95, 33.95] | 1.00 ± — [1.00, 1.00] | 2.32 ± — [2.32, 2.32] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A04-M1-k2` | 1 | 40.72 ± — [40.72, 40.72] | 40.50 ± — [40.50, 40.50] | 38.95 ± — [38.95, 38.95] | 2.00 ± — [2.00, 2.00] | 5.32 ± — [5.32, 5.32] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A04-M1-k3` | 1 | 42.64 ± — [42.64, 42.64] | 43.30 ± — [43.30, 43.30] | 39.25 ± — [39.25, 39.25] | 4.00 ± — [4.00, 4.00] | 3.97 ± — [3.97, 3.97] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A04-M1-k4` | 1 | 44.29 ± — [44.29, 44.29] | 44.80 ± — [44.80, 44.80] | 40.90 ± — [40.90, 40.90] | 4.00 ± — [4.00, 4.00] | 3.75 ± — [3.75, 3.75] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A04-M1-k5` | 1 | 44.96 ± — [44.96, 44.96] | 46.04 ± — [46.04, 46.04] | 42.70 ± — [42.70, 42.70] | 7.00 ± — [7.00, 7.00] | 3.08 ± — [3.08, 3.08] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A04-M2-k5` | 1 | 44.99 ± — [44.99, 44.99] | 44.66 ± — [44.66, 44.66] | 40.10 ± — [40.10, 40.10] | 8.00 ± — [8.00, 8.00] | 4.45 ± — [4.45, 4.45] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A04-M3-k1` | 1 | 37.77 ± — [37.77, 37.77] | 37.78 ± — [37.78, 37.78] | 33.95 ± — [33.95, 33.95] | 1.00 ± — [1.00, 1.00] | 2.32 ± — [2.32, 2.32] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A04-M3-k2` | 1 | 41.86 ± — [41.86, 41.86] | 43.48 ± — [43.48, 43.48] | 38.75 ± — [38.75, 38.75] | 3.00 ± — [3.00, 3.00] | 4.00 ± — [4.00, 4.00] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A04-M3-k3` | 1 | 42.82 ± — [42.82, 42.82] | 43.66 ± — [43.66, 43.66] | 38.75 ± — [38.75, 38.75] | 4.00 ± — [4.00, 4.00] | 4.05 ± — [4.05, 4.05] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A04-M3-k4` | 1 | 44.62 ± — [44.62, 44.62] | 45.20 ± — [45.20, 45.20] | 40.75 ± — [40.75, 40.75] | 9.00 ± — [9.00, 9.00] | 2.80 ± — [2.80, 2.80] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A04-M3-k5` | 1 | 44.96 ± — [44.96, 44.96] | 46.04 ± — [46.04, 46.04] | 42.70 ± — [42.70, 42.70] | 7.00 ± — [7.00, 7.00] | 3.08 ± — [3.08, 3.08] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A05-M1-k1` | 1 | 37.77 ± — [37.77, 37.77] | 37.78 ± — [37.78, 37.78] | 33.95 ± — [33.95, 33.95] | 1.00 ± — [1.00, 1.00] | 2.32 ± — [2.32, 2.32] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A05-M1-k2` | 1 | 41.36 ± — [41.36, 41.36] | 42.64 ± — [42.64, 42.64] | 38.70 ± — [38.70, 38.70] | 3.00 ± — [3.00, 3.00] | 3.80 ± — [3.80, 3.80] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A05-M1-k3` | 1 | 43.39 ± — [43.39, 43.39] | 43.56 ± — [43.56, 43.56] | 39.55 ± — [39.55, 39.55] | 10.00 ± — [10.00, 10.00] | 4.83 ± — [4.83, 4.83] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A05-M1-k4` | 1 | 43.86 ± — [43.86, 43.86] | 44.86 ± — [44.86, 44.86] | 41.20 ± — [41.20, 41.20] | 3.00 ± — [3.00, 3.00] | 3.55 ± — [3.55, 3.55] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A05-M1-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A05-M2-k1` | 1 | 37.77 ± — [37.77, 37.77] | 37.78 ± — [37.78, 37.78] | 33.95 ± — [33.95, 33.95] | 1.00 ± — [1.00, 1.00] | 2.32 ± — [2.32, 2.32] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A05-M2-k2` | 1 | 39.40 ± — [39.40, 39.40] | 39.28 ± — [39.28, 39.28] | 37.10 ± — [37.10, 37.10] | 1.00 ± — [1.00, 1.00] | 5.60 ± — [5.60, 5.60] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A05-M2-k3` | 1 | 43.57 ± — [43.57, 43.57] | 43.50 ± — [43.50, 43.50] | 41.60 ± — [41.60, 41.60] | 4.00 ± — [4.00, 4.00] | 3.17 ± — [3.17, 3.17] | 13.89 ± — [13.89, 13.89] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A05-M2-k4` | 1 | 45.37 ± — [45.37, 45.37] | 45.10 ± — [45.10, 45.10] | 42.15 ± — [42.15, 42.15] | 9.00 ± — [9.00, 9.00] | 3.20 ± — [3.20, 3.20] | 18.30 ± — [18.30, 18.30] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A05-M2-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A05-M3-k1` | 1 | 36.97 ± — [36.97, 36.97] | 37.80 ± — [37.80, 37.80] | 33.20 ± — [33.20, 33.20] | 1.00 ± — [1.00, 1.00] | 2.50 ± — [2.50, 2.50] | 5.10 ± — [5.10, 5.10] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A05-M3-k2` | 1 | 42.08 ± — [42.08, 42.08] | 42.52 ± — [42.52, 42.52] | 39.30 ± — [39.30, 39.30] | 6.00 ± — [6.00, 6.00] | 3.25 ± — [3.25, 3.25] | 9.51 ± — [9.51, 9.51] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A05-M3-k4` | 1 | 44.81 ± — [44.81, 44.81] | 45.04 ± — [45.04, 45.04] | 41.95 ± — [41.95, 41.95] | 11.00 ± — [11.00, 11.00] | 4.52 ± — [4.52, 4.52] | 18.31 ± — [18.31, 18.31] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A05-M3-k5` | 1 | 44.99 ± — [44.99, 44.99] | 44.66 ± — [44.66, 44.66] | 40.10 ± — [40.10, 40.10] | 8.00 ± — [8.00, 8.00] | 4.45 ± — [4.45, 4.45] | 22.71 ± — [22.71, 22.71] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A06-M1-k1` | 1 | 37.80 ± — [37.80, 37.80] | 38.46 ± — [38.46, 38.46] | 30.40 ± — [30.40, 30.40] | 0.00 ± — [0.00, 0.00] | 2.97 ± — [2.97, 2.97] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A06-M1-k2` | 1 | 43.05 ± — [43.05, 43.05] | 42.28 ± — [42.28, 42.28] | 38.90 ± — [38.90, 38.90] | 2.00 ± — [2.00, 2.00] | 4.17 ± — [4.17, 4.17] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A06-M1-k3` | 1 | 44.82 ± — [44.82, 44.82] | 44.30 ± — [44.30, 44.30] | 42.65 ± — [42.65, 42.65] | 4.00 ± — [4.00, 4.00] | 3.28 ± — [3.28, 3.28] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A06-M1-k4` | 1 | 44.52 ± — [44.52, 44.52] | 44.92 ± — [44.92, 44.92] | 40.10 ± — [40.10, 40.10] | 3.00 ± — [3.00, 3.00] | 3.67 ± — [3.67, 3.67] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A06-M1-k5` | 1 | 44.96 ± — [44.96, 44.96] | 46.04 ± — [46.04, 46.04] | 42.70 ± — [42.70, 42.70] | 7.00 ± — [7.00, 7.00] | 3.08 ± — [3.08, 3.08] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A06-M2-k1` | 1 | 37.80 ± — [37.80, 37.80] | 37.46 ± — [37.46, 37.46] | 36.50 ± — [36.50, 36.50] | 2.00 ± — [2.00, 2.00] | 2.92 ± — [2.92, 2.92] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A06-M2-k2` | 1 | 42.16 ± — [42.16, 42.16] | 42.56 ± — [42.56, 42.56] | 39.70 ± — [39.70, 39.70] | 6.00 ± — [6.00, 6.00] | 3.70 ± — [3.70, 3.70] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A06-M2-k3` | 1 | 44.29 ± — [44.29, 44.29] | 44.66 ± — [44.66, 44.66] | 39.80 ± — [39.80, 39.80] | 6.00 ± — [6.00, 6.00] | 3.15 ± — [3.15, 3.15] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A06-M2-k4` | 1 | 45.04 ± — [45.04, 45.04] | 44.94 ± — [44.94, 44.94] | 42.05 ± — [42.05, 42.05] | 8.00 ± — [8.00, 8.00] | 3.55 ± — [3.55, 3.55] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A06-M2-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A06-M3-k1` | 1 | 36.53 ± — [36.53, 36.53] | 36.84 ± — [36.84, 36.84] | 33.60 ± — [33.60, 33.60] | 0.00 ± — [0.00, 0.00] | 4.08 ± — [4.08, 4.08] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A06-M3-k2` | 1 | 42.41 ± — [42.41, 42.41] | 42.98 ± — [42.98, 42.98] | 38.95 ± — [38.95, 38.95] | 2.00 ± — [2.00, 2.00] | 4.20 ± — [4.20, 4.20] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A06-M3-k3` | 1 | 44.48 ± — [44.48, 44.48] | 44.50 ± — [44.50, 44.50] | 40.60 ± — [40.60, 40.60] | 8.00 ± — [8.00, 8.00] | 2.57 ± — [2.57, 2.57] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A06-M3-k4` | 1 | 44.45 ± — [44.45, 44.45] | 43.86 ± — [43.86, 43.86] | 40.95 ± — [40.95, 40.95] | 6.00 ± — [6.00, 6.00] | 4.22 ± — [4.22, 4.22] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A06-M3-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A07-M1-k1` | 1 | 36.96 ± — [36.96, 36.96] | 36.84 ± — [36.84, 36.84] | 33.05 ± — [33.05, 33.05] | 1.00 ± — [1.00, 1.00] | 3.40 ± — [3.40, 3.40] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A07-M1-k2` | 1 | 42.74 ± — [42.74, 42.74] | 43.44 ± — [43.44, 43.44] | 39.80 ± — [39.80, 39.80] | 4.00 ± — [4.00, 4.00] | 2.95 ± — [2.95, 2.95] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A07-M1-k3` | 1 | 43.57 ± — [43.57, 43.57] | 43.92 ± — [43.92, 43.92] | 41.65 ± — [41.65, 41.65] | 2.00 ± — [2.00, 2.00] | 4.08 ± — [4.08, 4.08] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A07-M1-k4` | 1 | 44.54 ± — [44.54, 44.54] | 45.30 ± — [45.30, 45.30] | 41.90 ± — [41.90, 41.90] | 6.00 ± — [6.00, 6.00] | 3.57 ± — [3.57, 3.57] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A07-M1-k5` | 1 | 44.99 ± — [44.99, 44.99] | 44.66 ± — [44.66, 44.66] | 40.10 ± — [40.10, 40.10] | 8.00 ± — [8.00, 8.00] | 4.45 ± — [4.45, 4.45] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A07-M2-k1` | 1 | 37.77 ± — [37.77, 37.77] | 37.78 ± — [37.78, 37.78] | 33.95 ± — [33.95, 33.95] | 1.00 ± — [1.00, 1.00] | 2.32 ± — [2.32, 2.32] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A07-M2-k2` | 1 | 40.52 ± — [40.52, 40.52] | 40.70 ± — [40.70, 40.70] | 38.90 ± — [38.90, 38.90] | 1.00 ± — [1.00, 1.00] | 4.98 ± — [4.98, 4.98] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A07-M2-k3` | 1 | 42.20 ± — [42.20, 42.20] | 42.28 ± — [42.28, 42.28] | 38.80 ± — [38.80, 38.80] | 6.00 ± — [6.00, 6.00] | 3.70 ± — [3.70, 3.70] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A07-M2-k4` | 1 | 45.32 ± — [45.32, 45.32] | 45.70 ± — [45.70, 45.70] | 42.10 ± — [42.10, 42.10] | 5.00 ± — [5.00, 5.00] | 2.90 ± — [2.90, 2.90] | 18.29 ± — [18.29, 18.29] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A07-M2-k5` | 1 | 44.99 ± — [44.99, 44.99] | 44.66 ± — [44.66, 44.66] | 40.10 ± — [40.10, 40.10] | 8.00 ± — [8.00, 8.00] | 4.45 ± — [4.45, 4.45] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A07-M3-k1` | 1 | 36.58 ± — [36.58, 36.58] | 38.24 ± — [38.24, 38.24] | 32.85 ± — [32.85, 32.85] | 0.00 ± — [0.00, 0.00] | 1.67 ± — [1.67, 1.67] | 5.09 ± — [5.09, 5.09] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A07-M3-k2` | 1 | 41.50 ± — [41.50, 41.50] | 39.90 ± — [39.90, 39.90] | 38.55 ± — [38.55, 38.55] | 2.00 ± — [2.00, 2.00] | 5.42 ± — [5.42, 5.42] | 9.49 ± — [9.49, 9.49] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A07-M3-k3` | 1 | 42.60 ± — [42.60, 42.60] | 44.00 ± — [44.00, 44.00] | 39.65 ± — [39.65, 39.65] | 10.00 ± — [10.00, 10.00] | 3.68 ± — [3.68, 3.68] | 13.89 ± — [13.89, 13.89] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A07-M3-k4` | 1 | 44.04 ± — [44.04, 44.04] | 43.44 ± — [43.44, 43.44] | 41.65 ± — [41.65, 41.65] | 4.00 ± — [4.00, 4.00] | 4.52 ± — [4.52, 4.52] | 18.29 ± — [18.29, 18.29] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A07-M3-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A08-M1-k1` | 1 | 37.77 ± — [37.77, 37.77] | 36.76 ± — [36.76, 36.76] | 33.05 ± — [33.05, 33.05] | 1.00 ± — [1.00, 1.00] | 3.48 ± — [3.48, 3.48] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A08-M1-k2` | 1 | 42.52 ± — [42.52, 42.52] | 43.36 ± — [43.36, 43.36] | 38.20 ± — [38.20, 38.20] | 5.00 ± — [5.00, 5.00] | 3.45 ± — [3.45, 3.45] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A08-M1-k3` | 1 | 43.75 ± — [43.75, 43.75] | 43.20 ± — [43.20, 43.20] | 41.75 ± — [41.75, 41.75] | 6.00 ± — [6.00, 6.00] | 3.67 ± — [3.67, 3.67] | 13.88 ± — [13.88, 13.88] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A08-M1-k4` | 1 | 44.14 ± — [44.14, 44.14] | 45.06 ± — [45.06, 45.06] | 39.55 ± — [39.55, 39.55] | 7.00 ± — [7.00, 7.00] | 2.97 ± — [2.97, 2.97] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A08-M1-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A08-M2-k5` | 1 | 44.99 ± — [44.99, 44.99] | 44.66 ± — [44.66, 44.66] | 40.10 ± — [40.10, 40.10] | 8.00 ± — [8.00, 8.00] | 4.45 ± — [4.45, 4.45] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S14 | `fixed-A08-M3-k1` | 1 | 36.51 ± — [36.51, 36.51] | 37.40 ± — [37.40, 37.40] | 30.35 ± — [30.35, 30.35] | 0.00 ± — [0.00, 0.00] | 2.30 ± — [2.30, 2.30] | 5.10 ± — [5.10, 5.10] | 21.60 ± — [21.60, 21.60] |
| S14 | `fixed-A08-M3-k2` | 1 | 43.30 ± — [43.30, 43.30] | 44.24 ± — [44.24, 44.24] | 39.65 ± — [39.65, 39.65] | 7.00 ± — [7.00, 7.00] | 2.60 ± — [2.60, 2.60] | 9.50 ± — [9.50, 9.50] | 41.20 ± — [41.20, 41.20] |
| S14 | `fixed-A08-M3-k3` | 1 | 44.05 ± — [44.05, 44.05] | 43.42 ± — [43.42, 43.42] | 40.00 ± — [40.00, 40.00] | 3.00 ± — [3.00, 3.00] | 4.15 ± — [4.15, 4.15] | 13.91 ± — [13.91, 13.91] | 60.80 ± — [60.80, 60.80] |
| S14 | `fixed-A08-M3-k4` | 1 | 44.57 ± — [44.57, 44.57] | 45.52 ± — [45.52, 45.52] | 40.65 ± — [40.65, 40.65] | 3.00 ± — [3.00, 3.00] | 4.02 ± — [4.02, 4.02] | 18.31 ± — [18.31, 18.31] | 80.40 ± — [80.40, 80.40] |
| S14 | `fixed-A08-M3-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.71 ± — [22.71, 22.71] | 100.00 ± — [100.00, 100.00] |
| S14 | `local-k1` | 1 | 36.29 ± — [36.29, 36.29] | 36.94 ± — [36.94, 36.94] | 30.10 ± — [30.10, 30.10] | 0.00 ± — [0.00, 0.00] | 2.88 ± — [2.88, 2.88] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `local-k2` | 1 | 42.37 ± — [42.37, 42.37] | 43.48 ± — [43.48, 43.48] | 38.20 ± — [38.20, 38.20] | 4.00 ± — [4.00, 4.00] | 2.90 ± — [2.90, 2.90] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `local-k4` | 1 | 44.26 ± — [44.26, 44.26] | 45.36 ± — [45.36, 45.36] | 39.55 ± — [39.55, 39.55] | 5.00 ± — [5.00, 5.00] | 3.70 ± — [3.70, 3.70] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `local-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.68 ± — [22.68, 22.68] | 100.00 ± — [100.00, 100.00] |
| S14 | `peer-k1` | 1 | 35.67 ± — [35.67, 35.67] | 35.92 ± — [35.92, 35.92] | 31.05 ± — [31.05, 31.05] | 0.00 ± — [0.00, 0.00] | 3.95 ± — [3.95, 3.95] | 5.09 ± — [5.09, 5.09] | 21.60 ± — [21.60, 21.60] |
| S14 | `peer-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.70 ± — [22.70, 22.70] | 100.00 ± — [100.00, 100.00] |
| S14 | `random-k1` | 1 | 38.12 ± — [38.12, 38.12] | 38.72 ± — [38.72, 38.72] | 36.70 ± — [36.70, 36.70] | 1.00 ± — [1.00, 1.00] | 2.92 ± — [2.92, 2.92] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `random-k2` | 1 | 40.43 ± — [40.43, 40.43] | 40.64 ± — [40.64, 40.64] | 37.90 ± — [37.90, 37.90] | 4.00 ± — [4.00, 4.00] | 3.93 ± — [3.93, 3.93] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `random-k4` | 1 | 44.36 ± — [44.36, 44.36] | 44.60 ± — [44.60, 44.60] | 40.95 ± — [40.95, 40.95] | 1.00 ± — [1.00, 1.00] | 3.82 ± — [3.82, 3.82] | 18.28 ± — [18.28, 18.28] | 80.40 ± — [80.40, 80.40] |
| S14 | `server-k1` | 1 | 35.67 ± — [35.67, 35.67] | 35.92 ± — [35.92, 35.92] | 31.05 ± — [31.05, 31.05] | 0.00 ± — [0.00, 0.00] | 3.95 ± — [3.95, 3.95] | 5.08 ± — [5.08, 5.08] | 21.60 ± — [21.60, 21.60] |
| S14 | `server-k2` | 1 | 42.66 ± — [42.66, 42.66] | 42.90 ± — [42.90, 42.90] | 40.40 ± — [40.40, 40.40] | 3.00 ± — [3.00, 3.00] | 3.23 ± — [3.23, 3.23] | 9.48 ± — [9.48, 9.48] | 41.20 ± — [41.20, 41.20] |
| S14 | `server-k4` | 1 | 43.72 ± — [43.72, 43.72] | 44.64 ± — [44.64, 44.64] | 40.05 ± — [40.05, 40.05] | 6.00 ± — [6.00, 6.00] | 3.82 ± — [3.82, 3.82] | 18.29 ± — [18.29, 18.29] | 80.40 ± — [80.40, 80.40] |
| S14 | `server-k5` | 1 | 45.09 ± — [45.09, 45.09] | 45.38 ± — [45.38, 45.38] | 42.35 ± — [42.35, 42.35] | 6.00 ± — [6.00, 6.00] | 3.72 ± — [3.72, 3.72] | 22.69 ± — [22.69, 22.69] | 100.00 ± — [100.00, 100.00] |
| S14N10 | `fixed-A03-M1-k1` | 1 | 30.37 ± — [30.37, 30.37] | 29.58 ± — [29.58, 29.58] | 24.90 ± — [24.90, 24.90] | 0.00 ± — [0.00, 0.00] | 4.85 ± — [4.85, 4.85] | 5.75 ± — [5.75, 5.75] | 11.80 ± — [11.80, 11.80] |
| S14N10 | `fixed-A03-M1-k10` | 1 | 41.83 ± — [41.83, 41.83] | 41.82 ± — [41.82, 41.82] | 40.00 ± — [40.00, 40.00] | 7.00 ± — [7.00, 7.00] | 2.92 ± — [2.92, 2.92] | 45.37 ± — [45.37, 45.37] | 100.00 ± — [100.00, 100.00] |
| S14N10 | `fixed-A03-M1-k2` | 1 | 37.13 ± — [37.13, 37.13] | 37.46 ± — [37.46, 37.46] | 34.00 ± — [34.00, 34.00] | 0.00 ± — [0.00, 0.00] | 1.67 ± — [1.67, 1.67] | 10.15 ± — [10.15, 10.15] | 21.60 ± — [21.60, 21.60] |
| S14N10 | `fixed-A03-M1-k3` | 1 | 38.79 ± — [38.79, 38.79] | 39.10 ± — [39.10, 39.10] | 36.75 ± — [36.75, 36.75] | 4.00 ± — [4.00, 4.00] | 4.00 ± — [4.00, 4.00] | 14.55 ± — [14.55, 14.55] | 31.40 ± — [31.40, 31.40] |
| S14N10 | `fixed-A03-M1-k4` | 1 | 39.27 ± — [39.27, 39.27] | 38.28 ± — [38.28, 38.28] | 38.15 ± — [38.15, 38.15] | 4.00 ± — [4.00, 4.00] | 4.45 ± — [4.45, 4.45] | 18.96 ± — [18.96, 18.96] | 41.20 ± — [41.20, 41.20] |
| S14N10 | `fixed-A03-M1-k5` | 1 | 40.22 ± — [40.22, 40.22] | 40.50 ± — [40.50, 40.50] | 39.10 ± — [39.10, 39.10] | 4.00 ± — [4.00, 4.00] | 3.20 ± — [3.20, 3.20] | 23.36 ± — [23.36, 23.36] | 51.00 ± — [51.00, 51.00] |
| S14N10 | `fixed-A03-M1-k7` | 1 | 40.54 ± — [40.54, 40.54] | 40.16 ± — [40.16, 40.16] | 38.55 ± — [38.55, 38.55] | 4.00 ± — [4.00, 4.00] | 4.20 ± — [4.20, 4.20] | 32.16 ± — [32.16, 32.16] | 70.60 ± — [70.60, 70.60] |
| S14N10 | `fixed-A03-M1-k8` | 1 | 41.08 ± — [41.08, 41.08] | 40.72 ± — [40.72, 40.72] | 40.15 ± — [40.15, 40.15] | 4.00 ± — [4.00, 4.00] | 4.02 ± — [4.02, 4.02] | 36.56 ± — [36.56, 36.56] | 80.40 ± — [80.40, 80.40] |
| S14N10 | `fixed-A03-M1-k9` | 1 | 40.81 ± — [40.81, 40.81] | 40.80 ± — [40.80, 40.80] | 38.85 ± — [38.85, 38.85] | 3.00 ± — [3.00, 3.00] | 3.85 ± — [3.85, 3.85] | 40.97 ± — [40.97, 40.97] | 90.20 ± — [90.20, 90.20] |
| S14N10 | `fixed-A03-M2-k1` | 1 | 30.37 ± — [30.37, 30.37] | 29.58 ± — [29.58, 29.58] | 24.90 ± — [24.90, 24.90] | 0.00 ± — [0.00, 0.00] | 4.85 ± — [4.85, 4.85] | 5.75 ± — [5.75, 5.75] | 11.80 ± — [11.80, 11.80] |
| S14N10 | `fixed-A03-M2-k10` | 1 | 41.83 ± — [41.83, 41.83] | 41.82 ± — [41.82, 41.82] | 40.00 ± — [40.00, 40.00] | 7.00 ± — [7.00, 7.00] | 2.92 ± — [2.92, 2.92] | 45.37 ± — [45.37, 45.37] | 100.00 ± — [100.00, 100.00] |
| S14N10 | `fixed-A03-M2-k2` | 1 | 35.31 ± — [35.31, 35.31] | 34.70 ± — [34.70, 34.70] | 29.65 ± — [29.65, 29.65] | 2.00 ± — [2.00, 2.00] | 4.00 ± — [4.00, 4.00] | 10.15 ± — [10.15, 10.15] | 21.60 ± — [21.60, 21.60] |
| S14N10 | `fixed-A03-M2-k3` | 1 | 38.60 ± — [38.60, 38.60] | 37.72 ± — [37.72, 37.72] | 36.95 ± — [36.95, 36.95] | 3.00 ± — [3.00, 3.00] | 4.65 ± — [4.65, 4.65] | 14.55 ± — [14.55, 14.55] | 31.40 ± — [31.40, 31.40] |
| S14N10 | `fixed-A03-M2-k4` | 1 | 40.12 ± — [40.12, 40.12] | 40.04 ± — [40.04, 40.04] | 38.10 ± — [38.10, 38.10] | 4.00 ± — [4.00, 4.00] | 3.15 ± — [3.15, 3.15] | 18.96 ± — [18.96, 18.96] | 41.20 ± — [41.20, 41.20] |
| S14N10 | `fixed-A03-M2-k5` | 1 | 39.48 ± — [39.48, 39.48] | 40.16 ± — [40.16, 40.16] | 38.20 ± — [38.20, 38.20] | 4.00 ± — [4.00, 4.00] | 3.95 ± — [3.95, 3.95] | 23.36 ± — [23.36, 23.36] | 51.00 ± — [51.00, 51.00] |
| S14N10 | `fixed-A03-M2-k7` | 1 | 40.34 ± — [40.34, 40.34] | 39.94 ± — [39.94, 39.94] | 38.90 ± — [38.90, 38.90] | 5.00 ± — [5.00, 5.00] | 4.22 ± — [4.22, 4.22] | 32.16 ± — [32.16, 32.16] | 70.60 ± — [70.60, 70.60] |
| S14N10 | `fixed-A03-M2-k8` | 1 | 41.21 ± — [41.21, 41.21] | 40.98 ± — [40.98, 40.98] | 39.90 ± — [39.90, 39.90] | 6.00 ± — [6.00, 6.00] | 3.50 ± — [3.50, 3.50] | 36.57 ± — [36.57, 36.57] | 80.40 ± — [80.40, 80.40] |
| S14N10 | `fixed-A03-M2-k9` | 1 | 41.31 ± — [41.31, 41.31] | 40.40 ± — [40.40, 40.40] | 40.15 ± — [40.15, 40.15] | 5.00 ± — [5.00, 5.00] | 4.20 ± — [4.20, 4.20] | 40.97 ± — [40.97, 40.97] | 90.20 ± — [90.20, 90.20] |
| S14N10 | `fixed-A05-M3-k1` | 1 | 33.01 ± — [33.01, 33.01] | 32.14 ± — [32.14, 32.14] | 29.50 ± — [29.50, 29.50] | 0.00 ± — [0.00, 0.00] | 3.27 ± — [3.27, 3.27] | 5.88 ± — [5.88, 5.88] | 11.80 ± — [11.80, 11.80] |
| S14N10 | `fixed-A05-M3-k10` | 1 | 41.83 ± — [41.83, 41.83] | 41.82 ± — [41.82, 41.82] | 40.00 ± — [40.00, 40.00] | 7.00 ± — [7.00, 7.00] | 2.92 ± — [2.92, 2.92] | 45.49 ± — [45.49, 45.49] | 100.00 ± — [100.00, 100.00] |
| S14N10 | `fixed-A05-M3-k2` | 1 | 36.97 ± — [36.97, 36.97] | 36.14 ± — [36.14, 36.14] | 32.35 ± — [32.35, 32.35] | 0.00 ± — [0.00, 0.00] | 3.70 ± — [3.70, 3.70] | 10.28 ± — [10.28, 10.28] | 21.60 ± — [21.60, 21.60] |
| S14N10 | `fixed-A05-M3-k3` | 1 | 39.35 ± — [39.35, 39.35] | 38.96 ± — [38.96, 38.96] | 38.85 ± — [38.85, 38.85] | 1.00 ± — [1.00, 1.00] | 3.45 ± — [3.45, 3.45] | 14.68 ± — [14.68, 14.68] | 31.40 ± — [31.40, 31.40] |
| S14N10 | `fixed-A05-M3-k4` | 1 | 40.51 ± — [40.51, 40.51] | 39.86 ± — [39.86, 39.86] | 38.90 ± — [38.90, 38.90] | 3.00 ± — [3.00, 3.00] | 3.15 ± — [3.15, 3.15] | 19.08 ± — [19.08, 19.08] | 41.20 ± — [41.20, 41.20] |
| S14N10 | `fixed-A05-M3-k7` | 1 | 41.59 ± — [41.59, 41.59] | 40.48 ± — [40.48, 40.48] | 40.20 ± — [40.20, 40.20] | 6.00 ± — [6.00, 6.00] | 3.60 ± — [3.60, 3.60] | 32.29 ± — [32.29, 32.29] | 70.60 ± — [70.60, 70.60] |
| S14N10 | `fixed-A05-M3-k8` | 1 | 41.34 ± — [41.34, 41.34] | 39.84 ± — [39.84, 39.84] | 40.10 ± — [40.10, 40.10] | 5.00 ± — [5.00, 5.00] | 4.88 ± — [4.88, 4.88] | 36.69 ± — [36.69, 36.69] | 80.40 ± — [80.40, 80.40] |
| S14N10 | `fixed-A05-M3-k9` | 1 | 41.32 ± — [41.32, 41.32] | 41.02 ± — [41.02, 41.02] | 38.75 ± — [38.75, 38.75] | 5.00 ± — [5.00, 5.00] | 4.10 ± — [4.10, 4.10] | 41.09 ± — [41.09, 41.09] | 90.20 ± — [90.20, 90.20] |
| S14N10 | `full` | 1 | 41.73 ± — [41.73, 41.73] | 41.06 ± — [41.06, 41.06] | 41.00 ± — [41.00, 41.00] | 5.00 ± — [5.00, 5.00] | 3.55 ± — [3.55, 3.55] | 45.37 ± — [45.37, 45.37] | 100.00 ± — [100.00, 100.00] |
| S14N10 | `local-k10` | 1 | 41.29 ± — [41.29, 41.29] | 40.96 ± — [40.96, 40.96] | 39.40 ± — [39.40, 39.40] | 6.00 ± — [6.00, 6.00] | 3.70 ± — [3.70, 3.70] | 45.37 ± — [45.37, 45.37] | 100.00 ± — [100.00, 100.00] |
| S14N10 | `local-k2` | 1 | 39.34 ± — [39.34, 39.34] | 39.16 ± — [39.16, 39.16] | 38.30 ± — [38.30, 38.30] | 7.00 ± — [7.00, 7.00] | 2.70 ± — [2.70, 2.70] | 10.15 ± — [10.15, 10.15] | 21.60 ± — [21.60, 21.60] |
| S14N10 | `local-k3` | 1 | 36.86 ± — [36.86, 36.86] | 35.74 ± — [35.74, 35.74] | 35.25 ± — [35.25, 35.25] | 0.00 ± — [0.00, 0.00] | 5.57 ± — [5.57, 5.57] | 14.55 ± — [14.55, 14.55] | 31.40 ± — [31.40, 31.40] |
| S14N10 | `local-k4` | 1 | 39.42 ± — [39.42, 39.42] | 39.38 ± — [39.38, 39.38] | 38.50 ± — [38.50, 38.50] | 5.00 ± — [5.00, 5.00] | 3.05 ± — [3.05, 3.05] | 18.96 ± — [18.96, 18.96] | 41.20 ± — [41.20, 41.20] |
| S14N10 | `local-k5` | 1 | 40.68 ± — [40.68, 40.68] | 40.14 ± — [40.14, 40.14] | 39.90 ± — [39.90, 39.90] | 6.00 ± — [6.00, 6.00] | 3.55 ± — [3.55, 3.55] | 23.36 ± — [23.36, 23.36] | 51.00 ± — [51.00, 51.00] |
| S14N10 | `local-k6` | 1 | 40.63 ± — [40.63, 40.63] | 39.36 ± — [39.36, 39.36] | 39.05 ± — [39.05, 39.05] | 2.00 ± — [2.00, 2.00] | 4.15 ± — [4.15, 4.15] | 27.76 ± — [27.76, 27.76] | 60.80 ± — [60.80, 60.80] |
| S14N10 | `local-k7` | 1 | 39.95 ± — [39.95, 39.95] | 39.52 ± — [39.52, 39.52] | 38.15 ± — [38.15, 38.15] | 1.00 ± — [1.00, 1.00] | 3.82 ± — [3.82, 3.82] | 32.16 ± — [32.16, 32.16] | 70.60 ± — [70.60, 70.60] |
| S14N10 | `local-k8` | 1 | 41.54 ± — [41.54, 41.54] | 40.98 ± — [40.98, 40.98] | 40.10 ± — [40.10, 40.10] | 6.00 ± — [6.00, 6.00] | 3.70 ± — [3.70, 3.70] | 36.56 ± — [36.56, 36.56] | 80.40 ± — [80.40, 80.40] |
| S14N10 | `local-k9` | 1 | 40.91 ± — [40.91, 40.91] | 40.46 ± — [40.46, 40.46] | 39.70 ± — [39.70, 39.70] | 1.00 ± — [1.00, 1.00] | 3.82 ± — [3.82, 3.82] | 40.97 ± — [40.97, 40.97] | 90.20 ± — [90.20, 90.20] |
| S14N10 | `peer-k1` | 1 | 31.04 ± — [31.04, 31.04] | 30.82 ± — [30.82, 30.82] | 26.95 ± — [26.95, 26.95] | 0.00 ± — [0.00, 0.00] | 3.45 ± — [3.45, 3.45] | 5.81 ± — [5.81, 5.81] | 11.80 ± — [11.80, 11.80] |
| S14N10 | `peer-k2` | 1 | 38.51 ± — [38.51, 38.51] | 37.12 ± — [37.12, 37.12] | 37.30 ± — [37.30, 37.30] | 5.00 ± — [5.00, 5.00] | 3.60 ± — [3.60, 3.60] | 10.21 ± — [10.21, 10.21] | 21.60 ± — [21.60, 21.60] |
| S14N10 | `peer-k3` | 1 | 38.77 ± — [38.77, 38.77] | 39.54 ± — [39.54, 39.54] | 37.65 ± — [37.65, 37.65] | 4.00 ± — [4.00, 4.00] | 4.38 ± — [4.38, 4.38] | 14.61 ± — [14.61, 14.61] | 31.40 ± — [31.40, 31.40] |
| S14N10 | `peer-k4` | 1 | 37.38 ± — [37.38, 37.38] | 37.42 ± — [37.42, 37.42] | 35.40 ± — [35.40, 35.40] | 2.00 ± — [2.00, 2.00] | 4.82 ± — [4.82, 4.82] | 19.02 ± — [19.02, 19.02] | 41.20 ± — [41.20, 41.20] |
| S14N10 | `peer-k5` | 1 | 40.54 ± — [40.54, 40.54] | 40.46 ± — [40.46, 40.46] | 38.35 ± — [38.35, 38.35] | 3.00 ± — [3.00, 3.00] | 3.05 ± — [3.05, 3.05] | 23.42 ± — [23.42, 23.42] | 51.00 ± — [51.00, 51.00] |
| S14N10 | `peer-k7` | 1 | 41.34 ± — [41.34, 41.34] | 40.82 ± — [40.82, 40.82] | 39.70 ± — [39.70, 39.70] | 1.00 ± — [1.00, 1.00] | 3.75 ± — [3.75, 3.75] | 32.22 ± — [32.22, 32.22] | 70.60 ± — [70.60, 70.60] |
| S14N10 | `peer-k8` | 1 | 41.06 ± — [41.06, 41.06] | 40.54 ± — [40.54, 40.54] | 39.55 ± — [39.55, 39.55] | 7.00 ± — [7.00, 7.00] | 4.98 ± — [4.98, 4.98] | 36.63 ± — [36.63, 36.63] | 80.40 ± — [80.40, 80.40] |
| S14N10 | `peer-k9` | 1 | 40.55 ± — [40.55, 40.55] | 40.42 ± — [40.42, 40.42] | 39.95 ± — [39.95, 39.95] | 4.00 ± — [4.00, 4.00] | 4.12 ± — [4.12, 4.12] | 41.03 ± — [41.03, 41.03] | 90.20 ± — [90.20, 90.20] |
| S14N10 | `random-k1` | 1 | 33.02 ± — [33.02, 33.02] | 32.54 ± — [32.54, 32.54] | 30.25 ± — [30.25, 30.25] | 0.00 ± — [0.00, 0.00] | 1.73 ± — [1.73, 1.73] | 5.75 ± — [5.75, 5.75] | 11.80 ± — [11.80, 11.80] |
| S14N10 | `random-k2` | 1 | 37.68 ± — [37.68, 37.68] | 37.60 ± — [37.60, 37.60] | 34.05 ± — [34.05, 34.05] | 0.00 ± — [0.00, 0.00] | 2.67 ± — [2.67, 2.67] | 10.15 ± — [10.15, 10.15] | 21.60 ± — [21.60, 21.60] |
| S14N10 | `random-k3` | 1 | 39.66 ± — [39.66, 39.66] | 39.04 ± — [39.04, 39.04] | 38.05 ± — [38.05, 38.05] | 10.00 ± — [10.00, 10.00] | 4.12 ± — [4.12, 4.12] | 14.55 ± — [14.55, 14.55] | 31.40 ± — [31.40, 31.40] |
| S14N10 | `random-k4` | 1 | 40.27 ± — [40.27, 40.27] | 39.88 ± — [39.88, 39.88] | 39.45 ± — [39.45, 39.45] | 6.00 ± — [6.00, 6.00] | 4.23 ± — [4.23, 4.23] | 18.96 ± — [18.96, 18.96] | 41.20 ± — [41.20, 41.20] |
| S14N10 | `random-k5` | 1 | 40.58 ± — [40.58, 40.58] | 40.28 ± — [40.28, 40.28] | 38.90 ± — [38.90, 38.90] | 7.00 ± — [7.00, 7.00] | 3.82 ± — [3.82, 3.82] | 23.36 ± — [23.36, 23.36] | 51.00 ± — [51.00, 51.00] |
| S14N10 | `random-k7` | 1 | 40.45 ± — [40.45, 40.45] | 40.46 ± — [40.46, 40.46] | 38.15 ± — [38.15, 38.15] | 3.00 ± — [3.00, 3.00] | 3.58 ± — [3.58, 3.58] | 32.16 ± — [32.16, 32.16] | 70.60 ± — [70.60, 70.60] |
| S14N10 | `random-k8` | 1 | 40.49 ± — [40.49, 40.49] | 39.42 ± — [39.42, 39.42] | 39.60 ± — [39.60, 39.60] | 3.00 ± — [3.00, 3.00] | 4.82 ± — [4.82, 4.82] | 36.56 ± — [36.56, 36.56] | 80.40 ± — [80.40, 80.40] |
| S14N10 | `random-k9` | 1 | 41.13 ± — [41.13, 41.13] | 40.70 ± — [40.70, 40.70] | 39.15 ± — [39.15, 39.15] | 4.00 ± — [4.00, 4.00] | 3.92 ± — [3.92, 3.92] | 40.97 ± — [40.97, 40.97] | 90.20 ± — [90.20, 90.20] |
| S14N10 | `server-k1` | 1 | 30.44 ± — [30.44, 30.44] | 30.46 ± — [30.46, 30.46] | 26.70 ± — [26.70, 26.70] | 0.00 ± — [0.00, 0.00] | 3.42 ± — [3.42, 3.42] | 5.76 ± — [5.76, 5.76] | 11.80 ± — [11.80, 11.80] |
| S14N10 | `server-k10` | 1 | 41.83 ± — [41.83, 41.83] | 41.82 ± — [41.82, 41.82] | 40.00 ± — [40.00, 40.00] | 7.00 ± — [7.00, 7.00] | 2.92 ± — [2.92, 2.92] | 45.38 ± — [45.38, 45.38] | 100.00 ± — [100.00, 100.00] |
| S14N10 | `server-k2` | 1 | 38.65 ± — [38.65, 38.65] | 39.18 ± — [39.18, 39.18] | 37.05 ± — [37.05, 37.05] | 6.00 ± — [6.00, 6.00] | 1.90 ± — [1.90, 1.90] | 10.16 ± — [10.16, 10.16] | 21.60 ± — [21.60, 21.60] |
| S14N10 | `server-k3` | 1 | 38.99 ± — [38.99, 38.99] | 39.90 ± — [39.90, 39.90] | 37.65 ± — [37.65, 37.65] | 1.00 ± — [1.00, 1.00] | 2.95 ± — [2.95, 2.95] | 14.56 ± — [14.56, 14.56] | 31.40 ± — [31.40, 31.40] |
| S14N10 | `server-k4` | 1 | 38.64 ± — [38.64, 38.64] | 38.36 ± — [38.36, 38.36] | 37.60 ± — [37.60, 37.60] | 2.00 ± — [2.00, 2.00] | 4.12 ± — [4.12, 4.12] | 18.96 ± — [18.96, 18.96] | 41.20 ± — [41.20, 41.20] |
| S14N10 | `server-k5` | 1 | 40.54 ± — [40.54, 40.54] | 40.46 ± — [40.46, 40.46] | 38.35 ± — [38.35, 38.35] | 3.00 ± — [3.00, 3.00] | 3.05 ± — [3.05, 3.05] | 23.36 ± — [23.36, 23.36] | 51.00 ± — [51.00, 51.00] |
| S14N10 | `server-k7` | 1 | 41.34 ± — [41.34, 41.34] | 40.82 ± — [40.82, 40.82] | 39.70 ± — [39.70, 39.70] | 1.00 ± — [1.00, 1.00] | 3.75 ± — [3.75, 3.75] | 32.17 ± — [32.17, 32.17] | 70.60 ± — [70.60, 70.60] |
| S14N10 | `server-k8` | 1 | 41.06 ± — [41.06, 41.06] | 40.54 ± — [40.54, 40.54] | 39.55 ± — [39.55, 39.55] | 7.00 ± — [7.00, 7.00] | 4.98 ± — [4.98, 4.98] | 36.57 ± — [36.57, 36.57] | 80.40 ± — [80.40, 80.40] |
| S14N10 | `server-k9` | 1 | 40.55 ± — [40.55, 40.55] | 40.42 ± — [40.42, 40.42] | 39.95 ± — [39.95, 39.95] | 4.00 ± — [4.00, 4.00] | 4.12 ± — [4.12, 4.12] | 40.97 ± — [40.97, 40.97] | 90.20 ± — [90.20, 90.20] |

