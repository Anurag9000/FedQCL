# Verified results and graceful-pause status — 2027-01-01

## Campaign snapshot

- Authoritative live ledger: `~/.local/state/fedqcl/incremental-fcl/fleet.sqlite3`.
- Campaign source revision recorded in the ledger: `d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0`.
- Locally verified logical jobs: **460** — 384 training, 72 offline analysis, 2 generation, and 2 validation jobs.
- Every one of the 384 training jobs has local `final_summary.json`, `communication_summary.json`, `status.json`, `config.json`, `provenance.json`, and `participation_schedule.json`. Class-IL results use the aligned validation metrics retained in `final_summary.json` and per-sync `server_metrics.jsonl`; the misaligned Class-IL held-out test artifacts and test-labelled summary fields were removed. All 72 offline-analysis jobs have `offline_analysis.json`.
- GitHub target is configured `anurag9000/main`. Its tip matched local `main` before this results-sync work. `origin` is a different repository and is not the selected target.
- Current logical ledger states: **460 VERIFIED_COMPLETE**, **10 RETRY_READY** (nine graceful pauses recorded here plus one previously retry-ready), **358 PENDING**, and **84,168 BLOCKED_DEPENDENCY**. The attempt table still contains 41 rows marked `RUNNING` on H100 (39) and V100 (2); those hosts are unavailable/out of scope, so their current liveness was not checked or changed.

## Artifact inventory and boundaries

The accompanying CSV inventories the retained artifact paths declared by the 460 verified jobs; misaligned Class-IL held-out test-result paths are excluded. It records each owning job, local presence, size, SHA-256 for GitHub-eligible files, and the inclusion or exclusion reason. Eligible result and provenance files are placed in the existing suite/job directories; no new result folder is introduced.

The following remain local and are not added to GitHub: model/checkpoint files (`.pt`/`.pth`/`.ckpt`), binary data (`.npz`), dataset and ground-truth bundle paths, per-round/event trace files that would add multiple gigabytes (`rounds.jsonl`, `communication_events.jsonl`, and `report_arrivals.jsonl`), and any individual file above GitHub’s 100 MiB limit. They remain present at their recorded paths where available. The exact inventory is in [`FEDQCL_VERIFIED_RESULTS_ARTIFACT_INVENTORY_20270101.csv`](FEDQCL_VERIFIED_RESULTS_ARTIFACT_INVENTORY_20270101.csv).

There are **384 declared artifact paths absent locally**, all outside the final-metric set: 160 `server.pt` model files, 91 `ground_truth/distributions.npz`, 91 `ground_truth/allocation_index.npz`, and 14 each of `ground_truth/dataset_manifest.json`, `ground_truth/validation_receipt.json`, and `ground_truth/specification.json`. The final summaries (using validation fields for Class-IL), remaining non-Class-IL held-out metrics, communication summaries, and offline-analysis outputs are present despite these ancillary omissions. Each absent path and owning job is listed in the CSV; these omissions are not claimed as transferred or archived.

## Mtech graceful pause

The Mtech-only coordinator service was stopped before pausing workers, preventing new dispatch. Exactly nine recorded training children received SIGTERM after an atomic checkpoint was confirmed. All nine wrappers wrote terminal receipts (`exit_code=-15`, `valid=false`) and `NEEDS_AUDIT` heartbeats. The local authoritative ledger now records each attempt as `INTERRUPTED` and each logical job as `RETRY_READY`, with checkpoint path, byte size, SHA-256, and same-configuration resume instructions in the job diagnosis. No `.tmp` checkpoint was present beside any of the nine files. All nine checkpoints were then loaded successfully with the Mtech campaign Python environment on CPU; each had the complete required state keys. Saved rounds were 20, 10, 20, 20, 12, 12, 20, 10, and 20 in table order. The recorded runtime commit `ece8cdcdf7bbe082a2b0eec4d529484f3544e0c0` matches the interrupted attempts. No retries or new jobs were launched.

| Logical job | Attempt | Checkpoint bytes | SHA-256 | Loaded / saved round |
|---|---|---:|---|
| TASK_ONLY-seed42-k3-signal-A05-operator-angular-M1 | 3a2a2b79-92a6-4201-9a73-b42c54514de1 | 609,508,676 | d702c47e1238b81690b0bdf3fdc1aa097c304e0b6fa4236db693339f6a10ae85  Loaded; round 20 |
| TASK_ONLY-seed42-k5-signal-A05-operator-angular-M1 | c6894afe-f9a9-49dd-ad05-02d1256462c7 | 605,685,090 | b2127971b8b0597a4de0de071d1a2f7e2a0e673609e8bf2a6bf0894f7e46060c  Loaded; round 10 |
| TASK_ONLY-seed42-k3-signal-A04-operator-bray_curtis-M2 | f47e7628-9367-4db0-ac49-7ada3fab02bd | 559,794,942 | bc079691bc06adb61428496afe379eb9444127bb93c72776a68b69a338b86532  Loaded; round 20 |
| TASK_ONLY-seed42-k7-signal-A04-operator-bray_curtis-M1 | 6bd0592a-fadd-489c-85f0-48137001da02 | 559,825,598 | 3fd452ba945820338c59b9abb7fbf0d30f7a4797735ac3306fcfaa4224eac91b  Loaded; round 20 |
| TASK_ONLY-seed42-k5-signal-A04-operator-bray_curtis-M1 | 597f067d-717e-4805-8d71-082476b625ba | 559,160,028 | afb76f24f352a6fc4782d271c042f16e57e52427211437093b7a29e23066acb2  Loaded; round 12 |
| TASK_ONLY-seed42-k5-signal-A04-operator-bray_curtis-M2 | 643f264b-40c1-4199-a644-c27dfa9f003d | 559,239,580 | 79e3a832e0e12e76b981efd3dcc0a023f8b5b82d3d7ed625b067a13929b06428  Loaded; round 12 |
| TASK_ONLY-seed42-k3-signal-A04-operator-bray_curtis-M3 | cdd5d20b-cfa3-40b2-b218-010f3d5c0550 | 559,859,326 | 9e3f9c89d1d1f628d07ff91d54367bb18b334495235129a3fb98b74b49801d91  Loaded; round 20 |
| TASK_ONLY-seed42-k5-signal-A04-operator-bray_curtis-M3 | c15d0cd6-1bf6-44ae-b47b-5c1af4878737 | 559,011,932 | f3d4c42f6c895530f13e63b0c1fc14d07a0e470b3a640176bb98b6fb9d198959  Loaded; round 10 |
| TASK_ONLY-seed42-k7-signal-A04-operator-bray_curtis-M2 | 4f78fe48-5ed0-48f1-9830-1b02d2617dfd | 560,136,574 | 9af9390235615a7a503e8f5a63b6be3e12f60e1d8f0d1613abf746fd4afad24c  Loaded; round 20 |

The checkpoints remain on Mtech, where the output trees are already located. Resume should use each existing `checkpoint.pt` with its original command/configuration plus `--sync-resume`; no scientific setting changed. Dispatch remains disabled until an operator restarts the coordinator.

## GitHub push scope

Eligible files are checksummed in the CSV and were committed explicitly by existing result root in separate commits, together with this status report and CSV. The result-root commits are `f97acb5b` (class incremental), `ed236f15` (permuted domain incremental), `596730e7` (rotated domain incremental), and `7ddc1371` (task incremental); the first documentation/inventory commit is `5bfd0d25`. No LFS, checkpoint, dataset, ground-truth bundle, unrelated dirty worktree file, cache, or file over 100 MiB is included. Detailed multi-gigabyte traces remain local at the paths recorded in the inventory.

Inventory: **7146** retained job-artifact references / **7146** unique paths; **5169** GitHub-candidate files totaling **589,532,479 bytes**; **384** remaining declared paths missing locally. Misaligned Class-IL held-out test result rows were removed.

## Push verification

At verification, all **5,302** eligible result paths were present in the local `main` tree, none had a Git LFS filter, and `anurag9000/main` matched local commit `5bfd0d25baba89b193bf346d1a894471880ce62c`. A final documentation commit records this verification and is pushed afterward.
