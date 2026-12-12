# FedQCL local archive additions

This folder preserves project-specific local sync state that was not present in GitHub, plus a coverage map for files whose content was already in Git history. Exact duplicate blobs are not copied redundantly.

- `kakarot_sync_state/STATE_FILE_COVERAGE_20261212.csv` maps the local sync-state files to their GitHub disposition. Dataset replicas, model/checkpoint data, compiled caches, and a repair tar containing dataset shards are excluded. The SQLite database is a backup snapshot. Internal private IPv4 literals were replaced with `[PRIVATE_IPV4_REDACTED]` in the `attempts.command_json` and `events.details_json` fields before publication; the source state was not changed.
- `analysis_recovery_worktree/` preserves uncommitted code edits from detached base `65ced619...` as a patch and includes its new test file; this snapshot is not merged into `main`.
- `var_tmp/` preserves the unique task ledger/status sync files and mirrors the five-seed runtime archive. `VAR_TMP_FILE_COVERAGE_20261212.csv` records exact source/archive hashes.
- `kakarot_sync_state/systemd/` stores the active user service unit. The service itself was left running.

No virtual environment, dataset payload, model checkpoint, or LFS object is stored here.
