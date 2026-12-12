# FedQCL local content synchronization record — 2026-12-12

## Scope and result

This synchronization packages the eligible FedQCL project content found in the accessible Kakarot checkout and its local campaign/archive locations. The target is the `main` branch of `Anurag9000/FedQCL`. The separate utility implementation branch `codex/utility-campaign-audit-20261128` already exists on the matching GitHub remote at its local commit; this sync does not merge it into `main`.

The content set includes the project documentation and poster material already tracked in `BTP/` and `POSTER/`, current result and campaign artifacts, eligible research results, five-seed Task-IL records, output reports, and a path/hash-indexed archive of eligible local coordinator and temporary campaign files. Repeated file contents are naturally deduplicated by Git. The recoverable 137,102,128-byte trajectory overlay is stored as normal Git chunks under `BTP/large_archives/`; its README records the reconstruction command and SHA-256.

## Exclusions

Excluded by user instruction or because they are not distributable project artifacts: virtual environments, datasets and dataset replicas, model/checkpoint payloads, Python bytecode and caches, temporary/partial SQLite files, transient hidden snapshot staging data, and generated test caches. Large raw communication logs already have byte-identical gzip representations in tracked result paths, so those redundant raw copies are omitted. Private Codex agent conversation dumps and the local machine inventory report are omitted. The archived coordinator database has internal private IPv4 literals redacted in its command/event JSON fields, with the source state left unchanged. Dangling symlinks into unavailable remote paths are omitted.

## Known coverage limits

The completed trajectory archive represented by historical hash manifests could not be recovered. The local Git LFS cache only yielded the 137,102,128-byte overlay; the two archived completed-trajectory chunks were not available from the GitHub LFS endpoint, and the original archive was not present in the searched local locations. Its old manifests remain useful for a later recovery attempt.

The B550 machine was not included in this push verification because its SSH route required an interactive Tailscale authentication step. No authentication was performed. The files and branches present on that machine therefore cannot be certified as included here.

## Verification

The push is verified by checking the `main` remote ref and the already-hosted utility branch ref after upload. Git LFS is not used for this synchronization. No training jobs or tests were run. This record describes the accessible and inspected local content; it does not claim that inaccessible machine contents or the unrecoverable archive are present.
