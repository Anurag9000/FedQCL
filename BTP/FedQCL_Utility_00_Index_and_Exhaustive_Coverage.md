# FedQCL utility campaign records in BTP

## Start here

This folder retains the 2026-12-07 analysis export for 509 logical jobs and now includes a canonical 2026-12-08 reconciliation of all 514 jobs currently accepted as `VERIFIED_COMPLETE`. The current ledger state is 514 verified, six running, seven dependency-blocked and one audit-required. Use the canonical 2026-12-08 register, results update, current summaries and artifact audit linked below for current results. The 2026-12-07 export remains for provenance; 22 of its training summaries do not match the current final-attempt outputs.

## Canonical current results — 2026-12-08

The prior export covered 509 jobs. The current ledger has 514 verified jobs: 491 training, 11 stream generation, 11 independent validators and one archive analysis. It still has six running, seven dependency-blocked and one audit-required job, so campaign completion is not claimed.

- [`FedQCL_Utility_Canonical_Results_Update_20261208.md`](FedQCL_Utility_Canonical_Results_Update_20261208.md) — current stage summaries, correction of 22 earlier per-run records, full results for five new training completions, paired contrasts and interpretation limits.
- [`FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz`](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz) — canonical row for each of the 514 current verified jobs, including final attempt, exact training configuration, validation and held-out task/class metrics, communication summary, provenance and artifact checksums.
- [`FedQCL_Utility_Current_Round_Trajectory_Overlay_20261208.jsonl.gz`](FedQCL_Utility_Current_Round_Trajectory_Overlay_20261208.jsonl.gz) — 1,350 current round records for 22 corrected jobs and five new jobs. Use it to replace those semantic IDs in the 24,300-row historical trajectory file; the remaining historical trajectories are unchanged.
- [`FedQCL_Utility_Current_Completed_Job_Coverage_20261208.csv`](FedQCL_Utility_Current_Completed_Job_Coverage_20261208.csv) — current 514-job coverage map.
- [`FedQCL_Utility_Current_Stratum_Summary_20261208.csv`](FedQCL_Utility_Current_Stratum_Summary_20261208.csv) — current n, mean, sample SD, minimum and maximum for 19 metrics by stage, setting and exact condition.
- [`FedQCL_Utility_Current_Paired_Comparisons_20261208.csv`](FedQCL_Utility_Current_Paired_Comparisons_20261208.csv) and [`FedQCL_Utility_Current_Paired_Comparison_Summary_20261208.csv`](FedQCL_Utility_Current_Paired_Comparison_Summary_20261208.csv) — all 357 previous matched contrasts recalculated from final local outputs, plus five new design-matched contrasts; no comparison IDs were unmatched.
- [`FedQCL_Utility_Local_Sync_Audit_20261208.md`](FedQCL_Utility_Local_Sync_Audit_20261208.md) and [`FedQCL_Utility_Local_Sync_Audit_20261208.json`](FedQCL_Utility_Local_Sync_Audit_20261208.json) — Kakarot file-integrity audit. All 9,857 required non-LFS files match receipt hashes; the five post-export runs were also rehashed directly on Mtech (115/115 files).
- [`FedQCL_Utility_Canonical_Analysis_Receipt_20261208.json`](FedQCL_Utility_Canonical_Analysis_Receipt_20261208.json) and [`FedQCL_Utility_Canonical_20261208_SHA256SUMS.txt`](FedQCL_Utility_Canonical_20261208_SHA256SUMS.txt) — generated coverage receipt and checksums for the canonical files.

The older `Verified_Job_Register`, coverage, trajectory, stratum and paired files below describe the frozen 2026-12-07 export. The older per-stage reports remain useful for their method explanations; consult the canonical update for current numeric results. The documented `snapshots/verified_20261207T191540Z` path is absent from this checkout. The actual result tree is the checkout's `research_results/utility-ffba3c80fb9c` symlink, which resolves to the local campaign result directory recorded in the sync audit.

## Files

- [`FedQCL_Utility_01_Research_Question_Protocol_and_Interpretation.md`](FedQCL_Utility_01_Research_Question_Protocol_and_Interpretation.md) — research question, motivation, scope, common training design, controls and causal interpretation limits.
- [`FedQCL_Utility_02_Data_Generation_and_Stream_Design.md`](FedQCL_Utility_02_Data_Generation_and_Stream_Design.md) — data generation, validation, seven exact settings, splits, ground-truth boundary and schedule artifacts.
- [`FedQCL_Utility_Controlled_Stream_Settings.json`](FedQCL_Utility_Controlled_Stream_Settings.json) — exact setting configuration JSON copied from the executed repository configuration.
- [`FedQCL_Utility_03_Algorithm_and_Executed_Pipeline.md`](FedQCL_Utility_03_Algorithm_and_Executed_Pipeline.md) — executed synchronization path, M1/M2/M3, A01–A08 evidence, utility, fresh/stale/delta, representative mass and byte accounting.
- [`FedQCL_Utility_04_Archive_Audit_Method_and_Findings.md`](FedQCL_Utility_04_Archive_Audit_Method_and_Findings.md) — completed archive counterfactual/coalition analysis procedure and limits.
- [`FedQCL_Utility_Archive_Audit_Tables.jsonl.gz`](FedQCL_Utility_Archive_Audit_Tables.jsonl.gz) — all 16,204 rows from the completed archive round, interaction and Shapley tables.
- [`FedQCL_Utility_05_Paired_Comparisons_and_Profile_Ranking.md`](FedQCL_Utility_05_Paired_Comparisons_and_Profile_Ranking.md) — design-matched paired contrasts and exact validation-only tuning rule, with full per-pair CSV.
- [`FedQCL_Utility_Paired_Comparisons.csv`](FedQCL_Utility_Paired_Comparisons.csv) and [`FedQCL_Utility_Paired_Comparison_Summary.csv`](FedQCL_Utility_Paired_Comparison_Summary.csv) — individual comparison ledger and n/mean/sample SD/min/max summaries.
- `FedQCL_Utility_<stage>_Completed_Results.md` — one report per completed training stage. Each contains the stage research question, all individual completed runs, stratified descriptive summaries and evidence pointers.
- [`FedQCL_Utility_Verified_Job_Register.jsonl.gz`](FedQCL_Utility_Verified_Job_Register.jsonl.gz) — authoritative row-per-completed-job supplement with each job’s exact configuration and coordinator command, config hash, dependencies, execution host/device/environment and final attempt provenance, all five final held-out task/class metric rows, full communication summary, receipt, and associated artifact-manifest rows/checksums. Data jobs include the exact generated manifest/validation specification and receipt; archive includes its full summary and CSV row coverage.
- [`FedQCL_Utility_Completed_Round_Trajectories.jsonl.gz`](FedQCL_Utility_Completed_Round_Trajectories.jsonl.gz) — all 24,300 round records (50 for each of 486 completed training jobs), keyed by logical and semantic job ID. The canonical `rounds.jsonl.gz` files remain available for byte-exact artifact verification.
- [`FedQCL_Utility_Completed_Job_Coverage.csv`](FedQCL_Utility_Completed_Job_Coverage.csv) — 509-row identity and coverage map, with per-job artifact counts and training round/task-row counts.
- [`FedQCL_Utility_Stratum_Summary.csv`](FedQCL_Utility_Stratum_Summary.csv) — machine-readable 19 metrics with n, mean, sample SD, minimum and maximum for each stage/setting/condition stratum.

## Historical 2026-12-07 export coverage receipt

| Evidence class | Verified jobs | Register entries | Output receipts matched | Full trajectories / validation evidence |
|---|---:|---:|---:|---|
| Training | 486 | 486 | 486 | 486 × 50 round rows in trajectory register; 486 × 5 task test rows with per-class count/correct vectors |
| Data generation | 11 | 11 | 11 | 11 manifests |
| Independent data validation | 11 | 11 | 11 | 11 validation receipts and full schedule specifications |
| Archive analysis | 1 | 1 | 1 | archive summary plus round/interaction/Shapley CSV row counts and checksums |
| **Total** | **509** | **509** | **509** | every verified logical job represented exactly once |

Checks performed for the 2026-12-07 export: the ledger snapshot then had 509 `VERIFIED_COMPLETE` rows; unique semantic IDs = 509; every semantic ID has one canonical result folder; receipt logical ID, semantic ID and source commit match the ledger; every train provenance commit matches ledger source; each training run has 50 round rows and five test-task rows; counts reconcile to 486 training + 11 generate + 11 validate + 1 archive. The old export stored per-artifact SHA-256 values in its register; the declared snapshot directory is absent from the current checkout. The 2026-12-08 local sync audit records the actual current local file hashes. Model/checkpoint and source dataset payloads are explicitly excluded from this non-LFS result snapshot; their exclusion rows and any receipt hashes are in `EXCLUDED_PAYLOADS.jsonl`.

## Historical live execution boundary at the 2026-12-07 audit poll

At 2026-12-07 22:36:48 UTC, the 528-job ledger state was 509 `VERIFIED_COMPLETE`, 11 `RUNNING`, seven `BLOCKED_DEPENDENCY`, and one `NEEDS_AUDIT`. The 11 running logical jobs were 10 GPU training attempts on Mtech plus the CPU calibration analysis. The 10 training semantic IDs were `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__selection-rmp-peer-k1__policy-peer__utility-peer__variant-rmp-peer-k10`, `S14N10-seed42-rmp-peer-k9`, `S14N10-seed42-local-k1`, `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-peer-k4__policy-peer__utility-peer__variant-peer-k4`, `setting-s14n10__seed-42__clients-10__mode-fixed__k-1__fresh-start__selection-peer-k1__policy-peer__utility-peer__variant-peer-k10`, `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-peer-k2__policy-peer__utility-peer__variant-peer-k2`, `S04-seed42-fixed-A08-M1-k4`, `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-horizon3__policy-server__utility-server__variant-server-horizon3`, `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-no-risk__policy-server__utility-server__variant-server-no-risk`, and `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-skip8__policy-server__utility-server__variant-server-skip8`. The six blocked jobs are the seed-43 `server-learned` variants on S01/S04/S08/S13/S14/S18; the other blocked job is `utility-analysis`. The single audit-required job is `S14N10-seed42-fixed-A05-M3-k5`.

At 22:37 UTC, direct VRAM-only samples showed 4,477 MiB free on Mtech V100 and 8,644 MiB free on V100-server; the V100-server GPU processes belonged to another user and there were no FedQCL jobs there. Supervisor samples at 22:36 UTC showed 36,543 MiB free on L40, 91,929 MiB and 93,537 MiB free on the H100 pair, and zero FedQCL GPU allocations on those hosts. H100 dispatch was disabled. Direct SSH to L40/H100 failed in that poll, so those figures are the supervisor’s latest device samples. This section is operational context only; it is not part of the experimental result analysis.

## Fixed provenance and paths

Campaign: `utility-representative-matched-off`. Code-as-run commit: `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`; the tracked `anurag9000/utility-representative-matched-off` ref resolved to that commit when checked. The current main/working tree has later differences and pre-existing dirty/untracked files; none were used as executed-source evidence or modified for this BTP set. Result export capture: `2026-12-07T19:15:40Z`. That export recorded the snapshot root `research_results/utility-ffba3c80fb9c/snapshots/verified_20261207T191540Z/`, but that directory is not present in the current checkout. Current results live at `research_results/utility-ffba3c80fb9c`, a symlink to `/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/verified_results`; see the 2026-12-08 local sync audit.

The register normalizes host-specific absolute paths; the exact captured file paths remain in the snapshot artifact manifest. This avoids leaking or binding the analysis to per-host home directories while retaining checksums and semantic identity. The active campaign ledger is under `/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/orchestration/campaign.sqlite3`; it is operational state and may advance after the frozen result snapshot.

## Reading results responsibly

Every metric value is tied to a specific configuration, seed, task/schedule and source. Family documents report validation and held-out test separately. All pooled results combine non-identical experimental conditions and are descriptive only. Counterfactual checkpoints, client decisions and message traces describe one trained trajectory; they are not new independent jobs. The final utility-analysis stage and learned-policy qualification are incomplete, so do not present this retrospective as final campaign-wide validation.
