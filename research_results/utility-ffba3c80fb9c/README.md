# FedQCL utility campaign results snapshot

This folder contains a point-in-time copy of the verified results collected for the `ffba3c80fb9c` utility-representative-matched-off campaign. It is separate from the already completed compact 179-job campaign.

## Snapshot status

The ledger contained 528 logical jobs when this snapshot was captured at **2026-11-30 06:23:52 UTC**. Of those, 202 had reached `VERIFIED_COMPLETE`:

| Job type | Verified |
|---|---:|
| Training | 179 |
| Dataset generation | 11 |
| Dataset validation | 11 |
| Analysis | 1 |
| **Total** | **202** |

The other 326 logical jobs were still outstanding at capture time: 45 running, 58 ready, 211 retry-ready, and 12 dependency-blocked. This is therefore a snapshot of completed results, not evidence that the full 528-job suite had finished. The fleet supervisor may have advanced since this timestamp; consult `campaign_snapshot.json` for the exact captured counts.

## What is included

- One output folder for every one of the 202 ledger jobs marked verified at capture time.
- Terminal attempt metadata and available diagnostic logs for failed, interrupted, and completed attempts. The 45 active attempts were omitted so the snapshot would not contain changing logs.
- The portable 528-entry job ledger, its status file, available remote verification receipts, and a separately labeled auxiliary archive audit.
- `ARTIFACT_MANIFEST.jsonl`, which maps each copied artifact to its source-relative path, original SHA-256 and size, stored SHA-256 and size, and storage encoding.

## Storage and exclusions

The original campaign files were left unchanged under the local campaign archive. JSONL records are stored here as deterministic gzip files ending in `.jsonl.gz`; decompress one with:

```bash
gzip -dk path/to/file.jsonl.gz
```

Model weights and checkpoints (`.pt`, `.pth`, `.ckpt`, and related files), dataset and array payloads (`.npy`, `.npz`, pickle and archive payloads), environment folders, caches, locks, and partial checkpoint files are excluded. The manifest's source and stored hashes allow the copied files to be checked; for compressed JSONL, decompressing yields the recorded source SHA-256.

## Provenance and scope

The snapshot records source revision `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3` and the full ledger hash in `campaign_snapshot.json`. Do not treat this folder as a final consolidated analysis of the unfinished suite, and do not combine its results with the compact campaign unless their configurations and source provenance are explicitly reconciled.


## Completed results transfer snapshot (2026-11-30T20:50:06+00:00)

This supplementary snapshot records all **254 jobs marked `VERIFIED_COMPLETE`** in the 528-job campaign ledger at capture time. It includes each verified job's collected result artifacts and available remote verification receipt. The campaign was still active at capture; this does not claim the full 528-job campaign is complete. The point-in-time job and state inventory is in `campaign_snapshot_20261201.json`.

The complete per-file transfer inventory is `COMPLETED_RESULTS_TRANSFER_20261201.jsonl`. It records source and repository paths, source and stored SHA-256 values, byte counts, storage encoding, and excluded payload paths. Included JSONL files use deterministic gzip; each compressed file was decompressed and checked against the source and collection-receipt SHA-256.

The transfer includes 4917 result files (7,968,576,314 raw source bytes) and 232 remote verification receipts. It excludes 946 model/checkpoint and dataset/array payload files (91,648,727,353 bytes), including `.pt` model/checkpoint files and `.npz` arrays. Textual dataset manifests, specifications, schedules, configurations, metrics, communications, decisions, summaries, and validation/collection receipts are retained.


## Follow-up completion snapshot (2026-11-30T21:08:17+00:00)

Three additional jobs reached `VERIFIED_COMPLETE` while the first results push was in progress, bringing the ledger snapshot to **257 verified jobs**. Their outputs and terminal receipts are recorded in `COMPLETED_RESULTS_SUPPLEMENT_20261201.jsonl`; the refreshed full job/state snapshot is `campaign_snapshot_20261201_latest.json`. Together with the base transfer manifest, these files cover every job verified at 2026-11-30T21:08:17+00:00. The supplement includes 64 result files (58,442,490 raw bytes) and 3 remote verification receipts, and excludes 12 model/checkpoint and array payloads (1,122,927,600 bytes).


## Current verified results update (2026-11-30T21:15:36+00:00)

Two more jobs reached `VERIFIED_COMPLETE` after the prior snapshot, bringing the ledger to **259 verified jobs**. Their outputs and receipts are in `COMPLETED_RESULTS_SUPPLEMENT_20261201_B.jsonl`; `campaign_snapshot_20261201_current.json` contains the full updated job list and state counts. Use it alongside the base manifest and prior supplement for complete coverage. This update adds 40 result files (10,289,023 raw bytes) and 2 remote verification receipts, excluding 8 model/checkpoint and array payloads (698,167,199 bytes).


## Latest ledger snapshot

The live database was inspected at 2026-12-01T14:58:04.320725+00:00. It contains 528 logical jobs and 327 verified completions. The detailed state counts and timestamp of the last fleet event are in [`campaign_snapshot_20261201_1450UTC.json`](campaign_snapshot_20261201_1450UTC.json). The snapshot records all currently verified outputs in the manifest. It does not claim that the remaining jobs have finished.


## Latest verified artifacts snapshot (2026-12-07 19:15:40 UTC)

The dated directory [`snapshots/verified_20261207T191540Z`](snapshots/verified_20261207T191540Z) captures the 528-job utility campaign at one point in time: **509 jobs were VERIFIED_COMPLETE**, 11 RUNNING, 7 BLOCKED_DEPENDENCY and 1 NEEDS_AUDIT. It contains all 509 receipt-backed output directories, terminal attempt evidence and metadata for active attempts. This is not a final campaign analysis or a claim that all 528 jobs completed.

The snapshot has 15,739 included non-payload files (19,075,613,523 source bytes, 6,344,189,206 stored bytes), 2,170 individually listed exclusions (222,224,595,044 bytes), and hash-checked coverage for 9,465 identical files in 490 secondary mirrors; 789 distinct/additional non-payload mirror files are preserved as historical records. Model/checkpoint and dataset/array payloads are excluded. See the dated snapshot README and manifest for per-file provenance and checksums.
