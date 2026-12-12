# Reconstructing the trajectory overlay

The original gzip archive is stored as ordinary Git chunks so each file stays below GitHub's regular Git per-file limit. LFS is not used.

From the repository root, reconstruct it with:

```sh
cat BTP/large_archives/FedQCL_Utility_Current_Round_Trajectory_Overlay_20261208.jsonl.gz.parts/part-* > BTP/FedQCL_Utility_Current_Round_Trajectory_Overlay_20261208.jsonl.gz
```

Expected reconstructed size: `137102128` bytes  
Expected SHA-256: `dd0d67515bad2a8e9768437ce17897e2609859eaa5ea36ef355ab07ca01fb44b`

The parts are ordered lexicographically (`part-00`, `part-01`). Verify the reconstructed archive with `sha256sum` before decompression.
