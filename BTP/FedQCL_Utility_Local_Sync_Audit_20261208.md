# Kakarot local result sync audit — 2026-12-08

This audit verifies the existing utility campaign result tree at:

`/home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800/research_results/utility-ffba3c80fb9c`

The checkout path is a symlink to `/home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/verified_results`. No run directories were recopied or duplicated. The five runs completed after the earlier 509-job export were already in this same result tree; only this audit subfolder was added.

## Reconciled coverage

- Current ledger: 528 logical jobs; 514 `VERIFIED_COMPLETE`, six `RUNNING`, seven `BLOCKED_DEPENDENCY`, and one `NEEDS_AUDIT`.
- Verified jobs: 491 training, 11 stream generation, 11 stream validation, and one archive analysis.
- The earlier completed-job register contains 509 logical jobs. All 509 join to a currently verified ledger row, and its 11,182 final-attempt checksum entries agree with the current ledger.
- Required non-LFS artifacts: 9,857 expected, all present locally, all SHA-256 matches, zero missing or mismatched.
- Excluded checkpoint/dataset payload entries: 1,495 expected and present locally. They are recorded as excluded from the non-LFS sync set and were not rehashed in the local pass.

## New completions

These five runs postdate the 509-job export and are present in the same local result tree:

- `setting-s14__seed-42__clients-5__mode-fixed__k-2__fresh-start__selection-peer-k2__policy-peer__utility-peer__variant-peer-k2`
- `setting-s14__seed-42__clients-5__mode-fixed__k-4__fresh-start__selection-peer-k4__policy-peer__utility-peer__variant-peer-k4`
- `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-no-risk__policy-server__utility-server__variant-server-no-risk`
- `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-skip8__policy-server__utility-server__variant-server-skip8`
- `setting-s14__seed-42__clients-5__mode-fixed__k-3__fresh-start__selection-server-horizon3__policy-server__utility-server__variant-server-horizon3`

All five ran on Mtech. Their 23 source artifacts per job (115 total) were SHA-256 checked directly on Mtech and matched the local files and ledger receipts. No second copy was made.

## Audit files

- `artifact_hashes.jsonl.gz` records every expected artifact, its source receipt hash, local hash result and LFS scope for all 514 completed jobs.
- `audit_summary.json` gives the reconciled counts and evidence boundary.

The historical BTP export path `research_results/utility-ffba3c80fb9c/snapshots/verified_20261207T191540Z` is not present in this checkout. The actual local result tree is the symlink path above. Separately, the older BTP register's top-level metric summaries differ from the canonical local `final_summary.json` for 22 earlier training jobs; this does not invalidate the artifact hash audit, but those analysis rows need reconciliation before relying on the old BTP result summaries.
