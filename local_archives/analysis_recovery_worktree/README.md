# Detached recovery worktree snapshot

Source base commit: `65ced6195777d824c77f3c26152b066ef5f47f18`. The original linked worktree remains untouched and detached. `source_changes.patch` records its uncommitted tracked edits to `scripts/run_campaign.py` and `system/flcore/sync/ground_truth.py`; the added portability test is stored under `tests/`. These changes are archived for review and are not merged into the active `main` implementation.

The worktree's `research_data` and `research_results` entries are symlinks to the main checkout. Dataset contents are excluded; eligible research results are synced from the main checkout. Its changed `.pyc` file is a cache and is excluded. No tests were run for this archive.
