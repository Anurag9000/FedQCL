# Core synchronization campaign artifacts

This directory contains the non-model result artifacts for the `core` synchronization campaign (source run revision `65ced6195777d824c77f3c26152b066ef5f47f18`). The per-run JSON/JSONL/CSV metrics, schedules, configurations, statuses, communication records, provenance, and analysis outputs are retained here.

To stay within GitHub's per-file size limit, the four raw JSONL files larger than 90 MB are represented in this repository as adjacent `.jsonl.gz` files. The uncompressed originals remain in the local checkout. After cloning, restore them with `gzip -dk path/to/file.jsonl.gz`; the artifact manifest records the compressed and uncompressed SHA-256 hashes.

Model weights/checkpoints (`.pt`, `.pth`, `.ckpt`), dataset payloads (`.npz`, `.npy`), archives containing bundled data/dependencies (`.tar`), environments, and caches are excluded. Dataset manifests and validation receipts are metadata and remain included.
