# Fresh-start job and result inventory

**Snapshot:** `/home/anurag-basistha/Projects/Untapped/FedQCL_Task/research_results/utility-ffba3c80fb9c/snapshots/verified_20261207T191540Z`  
**Captured at:** 2026-12-07 19:15:40 UTC  
**Ledger:** 528 jobs, commit `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`  
**Scope here:** all ledger training rows with `config.fresh=true`.

## Current snapshot counts

- Fresh-start jobs in ledger: **495** of 503 training jobs.
- Coordinator state at snapshot: **478 VERIFIED_COMPLETE**, **10 RUNNING**, **6 BLOCKED_DEPENDENCY**, **1 NEEDS_AUDIT**. The snapshot is point-in-time, not live status.
- Complete fresh-start outputs captured: **478**. The other 17 have no verified output directory in this snapshot.
- Snapshot-wide: 509/528 jobs verified complete (486 training, 11 generation, 11 validation, 1 analysis); 11 running, 7 blocked on dependency, 1 needs audit. The final aggregate analysis was not complete in this snapshot.

## Repository and branch coverage

The 528-job ledger and verified snapshot are tracked in the Kakarot checkout on branch `main` (current checkout HEAD `5cab6e0aca35ec3849a9ccf0e36707f0b241b3ed`; snapshot publication commit `bf1a8437c5e744a4f7206eb64a45672627b6d032`). All 495 fresh-start ledger rows have exact `semantic_id`, ledger job ID, and expected output directory recorded in the job CSV. Every row has the same campaign source commit `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`, which is on source branch `codex/utility-campaign-audit-20261128` in the utility source worktree.

For 478 `VERIFIED_COMPLETE` jobs, the verified result directory and artifact paths are present in the snapshot tracked on `main`. For the remaining 17, the ledger still provides each expected output directory and current coordinator state, but there is no verified result directory yet in this snapshot. The five generated inventory/document files in the checkout root are currently untracked; they are present on disk but are not yet committed to `main`.

## Shared implementation

Fresh-start mode downloads the current server model to each admitted client immediately before local optimization, then uploads the client model for server aggregation. The engine omits its usual post-aggregation delivery loop when fresh-start is enabled. Client examples and replay memories remain client-side; report telemetry is what selectors exchange. Selection reports are created before selection and before the fresh download, so model-dependent reports may reflect an older cached client model even though subsequent local training starts from the current server model. See [engine.py](system/flcore/sync/engine.py) and [utility.py](system/flcore/sync/utility.py) in the implementation checkout.

The shared campaign design uses CIFAR-100 controlled continual streams, five sequential tasks, FedAvg-style sample weighting, SGD, local uniform replay, and validation-based evaluation. The five-client settings are S04/S14; S14N10 has ten clients. The ledger runs 50 global rounds. Fresh-start changes the client synchronization point, not the local data privacy boundary.

### Signal and selection mechanism codes

- **A01:** activation distribution from frozen common features.
- **A02:** functional prediction evidence.
- **A03:** replay-loss/forgetting evidence.
- **A04:** current-versus-past shared-gradient interference.
- **A05:** class-conditional prototypes in the frozen common representation.
- **A06:** current/historical class-distribution evidence.
- **A07:** cached model-update similarity.
- **A08:** replay-aware native parameter gradients.
- **M1:** local/own reference (last successful sync); **M2:** server aggregate reference; **M3:** direct peer transport/election.
- **Local utility** scores client reports; **server utility** evaluates candidate coalitions centrally; **peer utility** distributes compact telemetry and reconciles peer elections. Native gradients from mixed model versions are rejected for collective comparison; the prescribed missing-evidence fallback applies. Proxy mode uses common fixed coordinates.

## Fresh-start experiment families

Counts below are exact fresh-start ledger rows and coordinator states. All 495 rows, exact names, and ledger IDs are in the linked CSV.

| Stage | Count and snapshot state | Question and mechanism |
|---|---:|---|
| `fixed` | 301: 295 VERIFIED_COMPLETE, 5 RUNNING, 1 NEEDS_AUDIT | ('Signal and reference/election matrix', 'How do different client evidence signals and report-sharing/reference arrangements affect partial participation? Eight signal families A01-A08 cross local (M1), server (M2), and peer (M3) methods where retained, plus random/local/server/peer/full controls. S04 and S14 use 5 clients with available k=1-5 combinations; S14N10 explores retained finalists and controls over available k settings. This is a pruned archive-informed design, not the full Cartesian product.') |
| `development` | 14: 14 VERIFIED_COMPLETE | ('Baseline/selector comparison', 'At fixed k=3, compare random, balanced, loss-only, local utility, server utility, peer utility, and full participation on S04/S14, seed 42.') |
| `aggregation` | 5: 5 VERIFIED_COMPLETE | ('Fresh-start and aggregation protocol comparison', 'Test selected signal/reference cases under fresh client initialization. The fresh-A03-M1/M2 and fresh-A05-M3 names identify the retained signal/method cases; this is alongside nonfresh/stale/delta protocol cases elsewhere in the 528-job ledger.') |
| `budget` | 16: 16 VERIFIED_COMPLETE | ('Communication cap', 'Compare random/local/server/peer selection under prospective 40% and 60% logical-byte ceilings. The budget mechanism reserves estimated future round costs and charges model/control/telemetry traffic.') |
| `matched` | 12: 12 VERIFIED_COMPLETE | ('Participant-count control', 'Random controls follow the selected-count schedule from paired budgeted local/server/peer jobs. Counts are matched; client identities and actual bytes are not guaranteed equal.') |
| `ablation` | 16: 13 VERIFIED_COMPLETE, 3 RUNNING | ('Utility score and telemetry sensitivity', 'Remove individual utility score terms or vary precision, sketch dimension, skip schedule, proxy, adaptive precision, and counterfactual horizon. Random skip controls isolate skip-policy effects.') |
| `representation` | 40: 38 VERIFIED_COMPLETE, 2 RUNNING | ('Represented-mass aggregation', 'Test whether a selected client with sufficiently similar delivered reports can represent part of omitted clients’ current sample mass. Server/peer modes vary k across the five- and ten-client settings.') |
| `tuning` | 22: 22 VERIFIED_COMPLETE | ('Bounded validation profile search', 'Eleven profiles vary retention, geometry/matching/mass, fairness/risk, acquisition, represented mass/proxy distance, and a joint profile; S04/S14 seed 42.') |
| `tuning-confirmation` | 48: 48 VERIFIED_COMPLETE | ('Independent profile confirmation', 'Run the same profiles on seeds 43/44, with random/server controls listed in the ledger. Seed 42 is development ranking; these are independent confirmations, not exhaustive hyperparameter search.') |
| `confirmation` | 12: 12 VERIFIED_COMPLETE | ('Setting transfer check', 'Random/server pairs at seed 43 across S01, S04, S08, S13, S14, and S18.') |
| `learned` | 6: 6 BLOCKED_DEPENDENCY | ('Learned utility policy', 'Six server-learned jobs depend on calibration/qualification. The campaign plan fits a frozen ridge model on validation counterfactuals, qualifies it on held-setting validation outcomes, and specifies randomized fallback if qualification fails.') |
| `scale` | 3: 3 VERIFIED_COMPLETE | ('Ten-client scale check', 'Random/server/peer at S14N10, seed 42, k=6; checks selector operation at larger federation size, not production-scale deployment.') |

### Exact variants by family

- **Fixed matrix (301):** exact row names have the form `fixed-Axx-My-kK`; the ledger includes available retained signal/method/k combinations, plus controls named `random-kK`, `local-kK`, `server-kK`, `peer-kK`, and `full`. The full exact row list and settings are in the job CSV.
- **Development (14):** `balanced`, `full`, `local`, `loss`, `peer`, `random`, `server` on S04/S14.
- **Aggregation (5):** `fresh-A03-M1`, `fresh-A03-M2`, `fresh-A05-M3`.
- **Budget (16):** `local-b40`, `local-b60`, `peer-b40`, `peer-b60`, `random-b40`, `random-b60`, `server-b40`, `server-b60`.
- **Matched-count (12):** `local-b40-count`, `local-b60-count`, `peer-b40-count`, `peer-b60-count`, `server-b40-count`, `server-b60-count`.
- **Ablation (16):** `random-skip2`, `random-skip8`, `server-adaptive-precision`, `server-fp16`, `server-horizon3`, `server-int8`, `server-large-sketch`, `server-no-fair`, `server-no-mass`, `server-no-match`, `server-no-retention`, `server-no-risk`, `server-proxy`, `server-skip2`, `server-skip8`, `server-small-sketch`.
- **Representation (40):** `rmp-server-k1` through `rmp-server-k10` and `rmp-peer-k1` through `rmp-peer-k10`, for the specific settings/k combinations in the ledger.
- **Tuning (22):** `tune-acquisition`, `tune-fair`, `tune-geometry`, `tune-joint-tuned`, `tune-retention`, `tune-rmp-full`, `tune-rmp-half`, `tune-rmp-proxy`, `tune-rmp-proxy-broad`, `tune-rmp-proxy-strict`, `tune-rmp-retention` on S04/S14.
- **Tuning confirmation (48):** those eleven `tune-*` names plus `random` and `server` across the listed S04/S14 seed 43/44 rows.
- **Cross-setting confirmation (12):** `random`, `server` across six settings.
- **Learned (6):** `server-learned` across six settings, all blocked on dependency in this snapshot.
- **Scale (3):** `random`, `server`, `peer` on S14N10.

## Jobs without verified complete results in this snapshot

**RUNNING (10):** `S14-seed42-server-no-risk`, `S14-seed42-server-skip8`, `S14-seed42-server-horizon3`, `S04-seed42-fixed-A08-M1-k4`, `S14-seed42-peer-k2`, `S14-seed42-peer-k4`, `S14N10-seed42-local-k1`, `S14N10-seed42-rmp-peer-k9`, `S14N10-seed42-peer-k10`, `S14N10-seed42-rmp-peer-k10`.

**BLOCKED_DEPENDENCY (6):** `S01-seed43-server-learned`, `S04-seed43-server-learned`, `S08-seed43-server-learned`, `S13-seed43-server-learned`, `S14-seed43-server-learned`, `S18-seed43-server-learned`.

**NEEDS_AUDIT (1):** `S14N10-seed42-fixed-A05-M3-k5`.

## Result and provenance artifacts

The snapshot’s artifact manifest links each captured file to its source path, hashes, encoding, job/attempt identity, and receipt status. For fresh-start job IDs, this filtered inventory contains **14,137 captured records**: 10,039 canonical verified-output records, 3,836 terminal-attempt provenance files, 30 active-attempt metadata files, and 232 historical secondary-mirror records. The matching exclusion inventory contains **2,074 records**: 1,912 verified-output payloads and 162 terminal-attempt payloads/locks excluded by snapshot policy.

Every one of the 478 complete fresh-start output folders has `collection_receipt.json`, `config.json`, `status.json`, `final_summary.json`, `rounds.jsonl.gz`, `decisions.jsonl.gz`, `communication_events.jsonl.gz`, `communication_rounds.jsonl.gz`, `communication_clients.jsonl.gz`, `communication_summary.json`, `server_metrics.jsonl.gz`, `report_arrivals.jsonl.gz`, `counterfactuals.jsonl.gz`, `heldout_test_metrics.json`, `ground_truth_comparison.json.gz`, `dataset_manifest.json.gz`, `specification.json`, `validation_receipt.json`, `model_wire_schema.json`, `participation_schedule.json`, and `provenance.json`. One also contains `rounds.jsonl.partial.gz` as an extra. The snapshot explicitly excludes per-job `checkpoint.pt`, `server.pt`, `ground_truth/allocation_index.npz`, and `ground_truth/distributions.npz`; these are listed with source-relative paths, sizes, hashes, and exclusion reasons in the artifact CSV.

## Companion inventories

- [Exact fresh-start jobs and current coordinator state](fresh_start_jobs_ffba3c80fb9c.csv)
- [Filtered artifact inventory: captured files, exclusions, attempt provenance, mirrors](fresh_start_artifacts_ffba3c80fb9c.csv)
- [Absolute snapshot paths and source-relative excluded paths](fresh_start_result_file_paths_ffba3c80fb9c.txt)
- [Campaign design and limitations](UTILITY_CAMPAIGN.md)
- [Snapshot README](research_results/utility-ffba3c80fb9c/snapshots/verified_20261207T191540Z/README.md)
- [Full unfiltered artifact manifest](research_results/utility-ffba3c80fb9c/snapshots/verified_20261207T191540Z/ARTIFACT_MANIFEST.jsonl)
- [Full unfiltered exclusion list](research_results/utility-ffba3c80fb9c/snapshots/verified_20261207T191540Z/EXCLUDED_PAYLOADS.jsonl)

**Interpretation limits:** the snapshot was captured at 2026-12-07 19:15:40 UTC. Its coordinator states and output receipts are point-in-time. `VERIFIED_COMPLETE` means the coordinator verified the job output and receipt; it does not mean the completed jobs have been re-run here or that the aggregate analysis establishes a method’s empirical advantage. Historical mirror files are labeled and kept separate from canonical verified results. The snapshot omits model/checkpoint and dataset payload contents by stated archive policy.
