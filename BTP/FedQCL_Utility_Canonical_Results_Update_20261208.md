# Canonical results update — utility campaign, 2026-12-08

## Scope and evidence

This update rebuilds result records from the current local output directory for each of the **491 verified training trajectories**. It replaces the earlier BTP register values for 22 existing runs whose stored top-level summaries did not match their current final-attempt artifacts, and adds five runs completed after the 2026-12-07 export. The full 514-job register, artifact SHA audit, and round overlay are linked in the index. All result files use source commit `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`.

The 514 verified logical jobs are 491 training runs, 11 stream-generation jobs, 11 independent stream validators, and one archive analysis. At this audit, six jobs remained running, seven dependency-blocked, and one required audit. Results below are per-run and descriptive; the held-out test metrics were not used to select settings.

## Common training design

CIFAR-100 is represented as five sequential task blocks with 20 classes each. The shared backbone is ResNet-18 and the server uses FedAvg; clients use uniform experience replay. The commonly used task-IL protocol in this campaign has five clients, five local epochs per synchronization, local batch size 13, local SGD rate 0.01, replay capacity 500/client, and 50 global rounds (IDs 0–49). Setting, client count, k, selector, communication signals, fresh/stale state, aggregation and ablation switches vary by run and are preserved in the full configuration register. The S14 seed-42 update jobs used manifest `18ac0532329a578042655ba5d123020baee4f2f01ee28e5314215aad0747f2e1` and ground-truth hash `a29121f6253681a9e96e91476e85c7a218200b8db5c3c45327719aa863fbfa27`.

## Stage coverage and descriptive outcomes

| Stage | Verified training jobs | Mean held-out test accuracy | Mean validation accuracy | Mean forgetting | Mean logical communication (GB) |
|---|---:|---:|---:|---:|---:|
| ablation | 16 | 43.02% | 43.57% | 4.11% | 13.883 |
| aggregation | 13 | 41.03% | 41.15% | 4.08% | 13.885 |
| budget | 16 | 33.73% | 33.92% | 8.01% | 8.253 |
| confirmation | 12 | 43.19% | 43.05% | 3.78% | 13.882 |
| development | 14 | 42.69% | 42.66% | 4.67% | 15.140 |
| fixed | 297 | 41.07% | 41.09% | 4.07% | 16.389 |
| matched | 12 | 31.72% | 31.94% | 8.55% | 7.202 |
| representation | 38 | 40.22% | 40.23% | 4.07% | 18.505 |
| scale | 3 | 40.63% | 40.56% | 3.42% | 27.783 |
| tuning | 22 | 43.30% | 43.40% | 4.12% | 13.884 |
| tuning-confirmation | 48 | 43.41% | 43.71% | 3.54% | 13.883 |

These are inventory means over stage-specific, non-identical configurations and seeds. They are not pooled causal estimates. `FedQCL_Utility_Current_Stratum_Summary_20261208.csv` reports n, mean, sample SD, minimum and maximum across the exact setting/condition groups. The exact per-job values and full task/class held-out vectors live in the canonical register.

## Corrected and newly completed runs

The following 27 records differ from or were absent in the previous 509-job BTP result export. Their configurations, per-task/class test vectors, communication summaries, final-attempt details and per-artifact receipt hashes are in the canonical register. Test results are descriptive only.

| Run | Status | Stage | Validation accuracy | Test accuracy | Worst task | Worst class | Forgetting | Logical GB | Participation |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-balanced__policy-random__utility-balanced__variant-balanced` | canonical result corrected | development | 43.08% | 43.53% | 39.80% | 5.00% | 4.42% | 13.8802 | 60.8% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__retained-start__selection-delta-random__policy-random__aggregation-delta` | canonical result corrected | aggregation | 41.18% | 41.25% | 36.75% | 4.00% | 5.58% | 13.8802 | 60.8% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-loss__policy-own__utility-loss__variant-loss` | canonical result corrected | development | 37.60% | 37.12% | 34.00% | 0.00% | 8.65% | 13.8802 | 60.8% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-peer__policy-peer__utility-peer__variant-peer` | canonical result corrected | development | 43.58% | 43.93% | 40.20% | 5.00% | 3.57% | 13.8938 | 60.8% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-random__policy-random__utility-random` | canonical result corrected | development | 42.44% | 42.58% | 38.40% | 6.00% | 4.13% | 13.8802 | 60.8% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-rmp-peer-k3__policy-peer__utility-peer__variant-rmp-peer-k3` | canonical result corrected | representation | 43.58% | 43.93% | 40.20% | 5.00% | 3.57% | 13.8938 | 60.8% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-rmp-peer-k4__policy-peer__utility-peer__variant-rmp-peer-k4` | canonical result corrected | representation | 43.02% | 43.28% | 39.00% | 5.00% | 5.55% | 18.2959 | 80.4% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-rmp-peer-k5__policy-peer__utility-peer__variant-rmp-peer-k5` | canonical result corrected | representation | 44.90% | 44.38% | 40.30% | 8.00% | 4.35% | 22.6980 | 100.0% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-rmp-server-k2__policy-server__utility-server__variant-rmp-server-k2` | canonical result corrected | representation | 39.28% | 38.76% | 35.85% | 0.00% | 6.38% | 9.4815 | 41.2% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-rmp-server-k3__policy-server__utility-server__variant-rmp-server-k3` | canonical result corrected | representation | 43.58% | 43.93% | 40.20% | 5.00% | 3.57% | 13.8836 | 60.8% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-rmp-server-k4__policy-server__utility-server__variant-rmp-server-k4` | canonical result corrected | representation | 43.54% | 42.90% | 40.80% | 3.00% | 4.07% | 18.2857 | 80.4% |
| `setting-s04__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | canonical result corrected | development | 43.58% | 43.93% | 40.20% | 5.00% | 3.57% | 13.8836 | 60.8% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__retained-start__selection-delta-random__policy-random__aggregation-delta` | canonical result corrected | aggregation | 40.44% | 40.37% | 37.65% | 3.00% | 4.83% | 13.8802 | 60.8% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__signal-replay-loss-forgetting__descriptor-defined__reference-client-history-last-sync__operator-native-default__policy-own__variant-base` | canonical result corrected | aggregation | 44.22% | 43.86% | 41.05% | 6.00% | 3.10% | 13.8802 | 60.8% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-full__policy-full` | canonical result corrected | development | 44.66% | 44.99% | 40.10% | 8.00% | 4.45% | 22.6844 | 100.0% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-local__policy-own__utility-local__variant-local` | canonical result corrected | development | 42.96% | 42.64% | 39.05% | 7.00% | 4.40% | 13.8802 | 60.8% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-peer__policy-peer__utility-peer__variant-peer` | canonical result corrected | development | 43.68% | 43.41% | 39.70% | 4.00% | 4.25% | 13.8938 | 60.8% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-peer-k2__policy-peer__utility-peer__variant-peer-k2` | new after export | fixed | 42.64% | 42.76% | 40.30% | 3.00% | 3.45% | 9.4917 | 41.2% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-peer-k4__policy-peer__utility-peer__variant-peer-k4` | new after export | fixed | 44.64% | 43.72% | 40.05% | 6.00% | 3.82% | 18.2959 | 80.4% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-rmp-peer-k2__policy-peer__utility-peer__variant-rmp-peer-k2` | canonical result corrected | representation | 42.90% | 42.66% | 40.40% | 3.00% | 3.23% | 9.4917 | 41.2% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-rmp-server-k2__policy-server__utility-server__variant-rmp-server-k2` | canonical result corrected | representation | 42.70% | 42.25% | 39.15% | 2.00% | 2.88% | 9.4815 | 41.2% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-5__fresh-start__selection-rmp-server-k5__policy-server__utility-server__variant-rmp-server-k5` | canonical result corrected | representation | 46.04% | 44.96% | 42.70% | 7.00% | 3.08% | 22.6878 | 100.0% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | canonical result corrected | development | 43.68% | 43.41% | 39.70% | 4.00% | 4.25% | 13.8836 | 60.8% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-horizon3__policy-server__utility-server__variant-server-horizon3` | new after export | ablation | 43.68% | 43.41% | 39.70% | 4.00% | 4.25% | 13.8836 | 60.8% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-no-risk__policy-server__utility-server__variant-server-no-risk` | new after export | ablation | 43.68% | 43.41% | 39.70% | 4.00% | 4.25% | 13.8836 | 60.8% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-skip8__policy-server__utility-server__variant-server-skip8` | new after export | ablation | 44.12% | 43.33% | 41.15% | 5.00% | 3.75% | 13.8836 | 60.8% |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__retained-start__signal-replay-loss-forgetting__descriptor-defined__reference-server-aggregate-history__operator-native-default__policy-server__variant-base` | canonical result corrected | aggregation | 41.90% | 39.84% | 37.50% | 4.00% | 2.52% | 13.8804 | 60.8% |

### Design-matched new comparisons

| Contrast | Validation delta | Test delta (descriptive) | Worst-task delta | Worst-class delta | Forgetting delta | Bytes delta |
|---|---:|---:|---:|---:|---:|---:|
| `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-peer-k2__policy-peer__utility-peer__variant-peer-k2` vs `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-random-k2__policy-random__utility-random__variant-random-k2` | +2.00 pp | +2.33 pp | +2.40 pp | -1.00 pp | -0.47 pp | +0.0136 GB |
| `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-peer-k4__policy-peer__utility-peer__variant-peer-k4` vs `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-random-k4__policy-random__utility-random__variant-random-k4` | +0.04 pp | -0.64 pp | -0.90 pp | +5.00 pp | +0.00 pp | +0.0136 GB |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-no-risk__policy-server__utility-server__variant-server-no-risk` vs `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | +0.00 pp | +0.00 pp | +0.00 pp | +0.00 pp | +0.00 pp | +0.0000 GB |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-skip8__policy-server__utility-server__variant-server-skip8` vs `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | +0.44 pp | -0.08 pp | +1.45 pp | +1.00 pp | -0.50 pp | -0.0000 GB |
| `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-horizon3__policy-server__utility-server__variant-server-horizon3` vs `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server__policy-server__utility-server__variant-server` | +0.00 pp | +0.00 pp | +0.00 pp | +0.00 pp | +0.00 pp | +0.0000 GB |

The peer k=2 and k=4 runs match the corresponding random k baselines in the S14 seed-42 stream and training sample/replay accounting. The three server ablations differ from the server reference only in their named setting: no-risk disables risk and gate terms; skip8 raises `sync_max_skip` from 4 to 8; horizon3 raises the counterfactual horizon from 1 to 3. Each cell has one trajectory, so none of these individual contrasts supports a population-level significance claim.

## Local artifact integrity

The Kakarot local audit matched SHA-256 for all 9,857 required non-LFS files across the 514 verified jobs. All 1,495 checkpoint/dataset payload entries were present and excluded from this non-LFS verification set. The five new Mtech runs were also rehashed directly on Mtech: all 115 source files matched their local copies and final receipts. See `FedQCL_Utility_Local_Sync_Audit_20261208.md` and `FedQCL_Utility_Local_Sync_Audit_20261208.json`.

The archive analysis output was also reconciled cell-by-cell against the BTP archive table bundle: 1,054 round rows, 10,100 pair-interaction rows, and 5,050 Shapley rows match the local final archive CSVs.

## Interpretation and limitations

This update repairs result provenance for 22 previously registered runs and adds five more. It does not alter training configurations or rerun work. Pooled accuracy by stage is descriptive because each stage mixes conditions; test scores are reported after training and were not used for profile selection. The campaign is not fully complete while 14 logical jobs remain running, blocked, or awaiting audit.
