# Verified FedQCL utility campaign snapshot

Snapshot time: **2026-12-07T19:15:40.847835+00:00**. This is a point-in-time archival snapshot of the 528-job `utility-representative-matched-off` campaign (source commit `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`). The coordinator ledger marked **509 jobs VERIFIED_COMPLETE** at capture time.

## Captured scope

- Every one of the 509 verified job output directories, matched by logical job ID and semantic ID to the authoritative SQLite snapshot.
- All terminal attempt provenance and diagnostics (1088 attempts); active attempt metadata only, to avoid copying changing logs.
- The 528-row campaign ledger, its runner status supplement, SQLite coordinator snapshot, inspectable job/attempt/event/resource tables, all remote and dataset receipts, campaign reports, runtime fingerprints, orchestration sources, and the utility overhead correction patch and record.
- Each output collection receipt is included and its listed artifact checksums were checked against the local collected files while exporting. `rounds.jsonl.partial` (if present) is retained as an unlisted extra, clearly marked in the manifest.

## Files and checksums

`ARTIFACT_MANIFEST.jsonl` maps every included file to its source path, destination, original and stored SHA-256, byte counts, compression, job/attempt identity and receipt status. Compressed files are decompressed and checked against the source digest during export. `EXCLUDED_PAYLOADS.jsonl` records excluded model, checkpoint, dataset, array, cache and live-attempt payload files with sizes and receipt hashes when available. `campaign_snapshot.json` contains state counts, source revision, ledger hash, host assignment counts and coverage totals.

JSONL and log files are deterministic gzip files ending in `.gz`; JSON files larger than 64 KiB are also gzip-compressed. Dataset manifests, specifications, schedules, configs, metrics, communications, decisions, summaries, validation receipts, collection receipts and diagnostics are retained. Model/checkpoint weights, dataset/array payloads, environments, caches, credentials and access inventories are excluded. The full final aggregate campaign analysis is not included because the campaign was not complete at snapshot time.

The previous `research_results/utility-ffba3c80fb9c` files remain historical snapshots. This dated directory is the complete verified-result export at the timestamp above.

## Secondary mirror coverage

A separate audit compared 490 older local result mirrors against the receipt-backed outputs. `SECONDARY_MIRROR_REFERENCES.jsonl` maps 9,465 byte-identical non-payload files to their canonical snapshot copies; every reference was resolved and source SHA-256 matched the included canonical file (decompressing gzip where applicable). The 789 distinct or additional non-payload files are retained under `historical_mirrors/`, with source and stored hashes in `ARTIFACT_MANIFEST.jsonl` and row-level details in `SECONDARY_MIRROR_DIFFERENCES.jsonl`. `SECONDARY_MIRROR_AUDIT.json` summarizes this comparison. Historical differences are not treated as canonical verified results.

The final manifest contains 15739 included files (19075613523 source bytes; 6344189206 stored bytes) and 2170 explicit exclusions (222224595044 source bytes). Exclusions are listed individually in `EXCLUDED_PAYLOADS.jsonl`; model/checkpoint and dataset/array payloads remain out of this text-result publication.
