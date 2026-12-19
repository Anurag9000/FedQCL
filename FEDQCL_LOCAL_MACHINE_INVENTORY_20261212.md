# FedQCL local machine inventory — 2026-12-12

Read-only inventory of FedQCL-related checkout, branch, backup, pull/merge, and sync evidence collected on 2026-12-12. Later synchronization evidence is recorded in the follow-up section below.

## Coverage and boundary

- Host: `Kakarot` (the current machine). Scanned `/home`, `/media`, `/mnt`, `/tmp`, `/var/tmp`, and checked `/root`, `/opt`, `/srv`, `/workspace`, `/data`; the latter roots had no FedQCL-named directories. The mounted `/media/anurag-basistha/Windows_D` had no FedQCL path matches.
- B550 (`100.93.38.91`) could not be inventoried: Tailscale SSH required interactive authentication. No authentication was completed. Other remote compute hosts were not scanned as local machines.
- The filesystem name scan found 160 directories whose basename contains `FedQCL`. This includes deeply nested paths embedded inside archived per-run result bundles; these are not 160 separate checkouts. Full matched path list is in the appendix.

## Actual Git checkout and worktree state

| State | Path / ref | Evidence |
|---|---|---|
| Active primary checkout | `/home/anurag-basistha/Projects/Untapped/FedQCL_Task` — `main` at `4fb7934bc5330101b982f94aacaf960ff22bf905` | Tracks `anurag9000/main`; local and remote-tracking refs match. At inventory time, the primary checkout had 8 modified tracked files and 17 pre-existing untracked entries; this report adds one untracked file. All were preserved. |
| Active linked worktree | `/home/anurag-basistha/.local/state/fedqcl-sync-campaign-65ced6195777/worktrees/fedqcl-65ced6195777-analysis-recovery` — detached at `65ced6195777d824c77f3c26152b066ef5f47f18` | Same repository object database. Three tracked modifications and three untracked entries were visible; preserved. |
| Stale worktree registration | `.git/worktrees/FedQCL_Task-utility-7d52800` under the primary checkout | Git reports the registered path `/home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800` as prunable; that checkout directory is absent. The branch remains in refs. No prune/cleanup was performed. |

No other FedQCL Git repository marker was found in the scanned local roots. Five `/home/anurag-basistha/codex_agents/FEDQCL_1` through `FEDQCL_5` are large newline-delimited JSON files, not directories or Git checkouts.

## Local branches and remote-tracking refs

| Ref | Commit | Relation / note |
|---|---|---|
| `main` | `4fb7934b` | Current branch; pushed and synced with `anurag9000/main`. |
| `codex/utility-campaign-audit-20261128` | `ffba3c80` | Local branch retained; utility checkout path is missing. It has 15 commits not in `main`, while `main` has 143 commits not in this branch. |
| `anurag9000/main` | `4fb7934b` | Current GitHub remote-tracking ref, equal to local `main`. |
| `anurag9000/utility-representative-matched-off` | `ffba3c80` | Remote-tracking ref at the same commit as the local utility branch. |
| `mtech/FedQCL_Task-main` | `856e82d2` | Fetched tracking ref; ancestor of current `main`, 167 commits behind by local graph comparison. |
| `origin/main` | `2370c4fe` | Older alternate remote (`Naveensomireddy4/FedQCL_Task`); ancestor of current `main`, 246 commits behind. |

Remotes configured: `anurag9000` → `https://github.com/Anurag9000/FedQCL.git`; `origin` → `git@github.com:Naveensomireddy4/FedQCL_Task.git`; `mtech` is not configured as a named Git remote; `FETCH_HEAD` records a direct fetch from `ssh://mtech/home/anurag24092/Projects/FedQCL_Task`. These are local Git config/ref facts; remote-only branches were not enumerated.

## Pull, fetch, merge, and push traces

- Latest observed GitHub push: 2026-12-12, `main` updated to `4fb7934b` (the BTP/POSTER materials commit).
- Reflog records 102 utility artifact batch commits pushed on 2026-12-08, ending at `5cab6e0a`; commit subjects are “Publish verified utility snapshot batch 001–102”.
- Latest observed pull: 2026-11-28 from `anurag9000/main`, fast-forward to `0df5b466`.
- Reflog records earlier fast-forward merges from `anurag9000/main` on 2026-11-25 and 2026-11-26. `git log --all --merges` found zero merge commits: the recorded merges were fast-forwards.
- Mtech fetch recorded 2026-12-03 for `856e82d24ee838485af4e2819113b30468d6ccb2` into `mtech/FedQCL_Task-main`.
- Reflog also records a `main` reset to `HEAD~1` on 2026-11-30; no destructive recovery was attempted.

## Active local sync/event watcher

- User systemd service `/home/anurag-basistha/.config/systemd/user/fedqcl-sync-event-coordinator.service` is enabled and active; its main process started 2026-12-12 19:37 IST from `/home/anurag-basistha/.local/state/fedqcl-sync-campaign-65ced6195777/event_coordinator.py`. It is an event coordinator, not a Git checkout.
- Its current start log lists intended watched hosts `kakarot`, `mtech`, `v100`, `l40`, and `h100`, but only the Kakarot watcher reported ready at the time checked. An earlier 2026-12-10 startup log had all five watchers ready. This does not establish present remote checkout state. Service and processes were left untouched.

## Backup, sync, and result-storage roots

| Path | Size observed | Contents / role |
|---|---:|---|
| `/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c` | no longer present on recheck | It measured 233 GB during the first inventory, then was absent in the subsequent content-sync inventory. Its contents could not be re-enumerated or copied. |
| `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/research_results` | 24 GB | `compact-65ced6195777`, `task_il_48`, and `utility-ffba3c80fb9c`. |
| `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync` | 3.3 GB | Dated host result/source sync snapshots for 2026-11-25, 2026-11-27, and 2026-11-30. It contains 99 directory path matches named `FedQCL_Task`, mostly nested source snapshots inside run-level artifacts, not standalone Git checkouts. |
| `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/campaign_archive` | 498 MB | Dated campaign snapshots: 2026-11-27, 2026-11-28, 2026-11-29, and 2026-12-03. |
| `/home/anurag-basistha/.local/state/fedqcl-sync-campaign-65ced6195777` | 2.9 GB | Sync/recovery campaign state, verification/mirror receipts, logs, tests, and the detached recovery worktree. |
| `/home/anurag-basistha/.local/share/Trash/files/BTP` | absent on recheck | The earlier 3.2 GB copy disappeared before this synchronization pass; its two large trajectory files were not found elsewhere in scanned local roots. |
| `/home/anurag-basistha/.local/share/Trash/files/POSTER` | absent on recheck | Earlier 54 MB copy was absent by the synchronization pass; canonical POSTER files are in the Git checkout. |
| `/home/anurag-basistha/.local/share/Trash/files/results_7` and `/home/anurag-basistha/.local/share/Trash/files/Results_new` | included in Trash | Historical run/source archives contain 18 and 24 exact `FedQCL_Task` path matches respectively, mostly nested in per-run archive/result paths. |
| `/var/tmp/fedqcl-h100-ledger-sync.tgz`, `fedqcl-mtech-ledger-sync.tgz`, `fedqcl-v100-ledger-sync.tgz` | 65,892 B; 1,516 B; 12,306 B | Host/GPU job-ledger sync tarballs dated 2026-11-28. |
| `/var/tmp/fedqcl_taskil_live_{h100,iiitd,mtech,v100}.json`, `fedqcl_taskil_status.sh`, `/var/tmp/fedqcl_taskil_pdf_six_5seed_live` | dated 2026-11-28/29 | Task-IL live status snapshots and status helper. |

The former standalone source paths `/home/anurag-basistha/BTP` and `/home/anurag-basistha/POSTER` are absent now. Their copies are present in the main checkout at `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/BTP` (7.3 MB) and `.../POSTER` (54 MB), and in Trash at `/home/anurag-basistha/.local/share/Trash/files/BTP` (3.2 GB) and `.../POSTER` (54 MB). Other FedQCL-named supporting paths found: `/home/anurag-basistha/FEDQCL_GPU_CAMPAIGN_RUNBOOK.md`; `/home/anurag-basistha/.config/fedqcl`; `/home/anurag-basistha/.config/systemd/user/fedqcl-sync-event-coordinator.service`; `/home/anurag-basistha/.local/tmp/fedqcl-tests-20261126`; `/home/anurag-basistha/.cache/fedqcl-test-tmp`; `/home/anurag-basistha/.cache/fedqcl-sync-test-tmp`; `/home/anurag-basistha/.venvs/fedqcl-sync-py312`; `/var/tmp/fedqcl-campaign-validation-venv`; and `/var/tmp/fedqcl_taskil_pdf_six_5seed_live`.

## Follow-up synchronization — 2026-12-20

The campaign and repository changes were pushed to `Anurag9000/FedQCL` on
`main` at commit `0ef150573333f3f53884b8dce58479d9752f82a2`. Kakarot, B550,
Mtech, V100, and H100 were verified at that commit. L40 had no checkout, so a
clean, shallow `main` checkout was created at
`/home/agrim/Projects/FedQCL_Task`; its commit matched the same hash. The L40
working tree has the current commit's files but only shallow history.

At that verification, Mtech retained 20 untracked run/data paths and H100 had
one modified Python bytecode cache; those local artifacts were preserved.
Kakarot also had modified bytecode caches and this inventory plus PDF QA
previews untracked. This follow-up records their publication in the next
repository commit; the historical inventory tables above remain snapshots of
their stated dates.

## Full directory-name match appendix

All 160 matching directory paths from the local scan are listed below. Repeated embedded paths are retained so the inventory is auditable; they should not be counted as independent checkouts.

- `/home/anurag-basistha/.cache/fedqcl-sync-test-tmp`
- `/home/anurag-basistha/.cache/fedqcl-test-tmp`
- `/home/anurag-basistha/.config/fedqcl`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_1_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/MtechDEServer1/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_2_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_1_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/Results_new/03_Historical_reference/older_sweep/host_copies/iiitd/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_2_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_1/offline_1/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_1/offline_1/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_1/offline_2/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_1/offline_2/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_10/offline_0/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_10/offline_0/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_10/offline_1/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_10/offline_1/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_10/offline_2/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_10/offline_2/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_10/offline_3/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_10/offline_3/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_2/offline_0/audit_evidence/remote_results/mtech/fedqcl_local_epochs_visibility`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_2/offline_0/source_outputs/repo_archive/remote_results/mtech/fedqcl_local_epochs_visibility`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_2/offline_0/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_2/offline_0/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_2/offline_1/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_2/offline_1/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_2/offline_2/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/share/Trash/files/results_7/epochs_2/offline_2/source_outputs/repo_archive/server_outputs/mtech/Projects/FedQCL_Task/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/.local/state/fedqcl-sync-campaign-65ced6195777`
- `/home/anurag-basistha/.local/state/fedqcl-sync-campaign-65ced6195777/pycache_validation/home/anurag-basistha/.venvs/fedqcl-sync-py312`
- `/home/anurag-basistha/.local/state/fedqcl-sync-campaign-65ced6195777/pycache_validation/home/anurag-basistha/Projects/Untapped/FedQCL_Task`
- `/home/anurag-basistha/.local/state/fedqcl-sync-campaign-65ced6195777/worktrees/fedqcl-65ced6195777-analysis-recovery`
- `/home/anurag-basistha/.local/tmp/fedqcl-tests-20261126`
- `/home/anurag-basistha/.venvs/fedqcl-sync-py312`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/.git/worktrees/FedQCL_Task-utility-7d52800`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/.git/worktrees/fedqcl-65ced6195777-analysis-recovery`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_1_retry1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_1_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_2_retry1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_2_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_oom_full_visibility_20261122_1445/full_epochs_1_oom_retry1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_1_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261125/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_2_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_1_retry1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_1_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_2_retry1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_2_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/MtechDEServer1/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_oom_full_visibility_20261122_1445/full_epochs_1_oom_retry1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/1_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/2_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/3_off_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_10/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/full_epochs_2/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_1_retry1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_1_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_2_retry1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_20261122_114057/3_off_epochs_2_retry1/results/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/campaigns/cifar100_12_local_epoch_runs_20261122_012754/retries_oom_full_visibility_20261122_1445/full_epochs_1_oom_retry1/pycache/home/anurag24092/Projects/FedQCL_Task`
- `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/server_artifacts_sync/20261127/iiitd/research_results/fedqcl_sync_preflight_65ced6195777`
- `/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c`
- `/home/anurag-basistha/Trash/FedQCL_task_il_pdf_six_5seed_hostsync_20261128T1933Z`
- `/var/tmp/fedqcl-campaign-validation-venv`
- `/var/tmp/fedqcl_taskil_pdf_six_5seed_live`
