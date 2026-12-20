#!/usr/bin/env python3
"""Read-only integrity validation for transferred utility dataset streams."""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--archive-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--host", required=True)
    args = parser.parse_args()

    repo = args.repo.resolve()
    sys.path.insert(0, str(repo / "scripts"))
    sys.path.insert(0, str(repo / "system"))

    import build_ground_truth
    from validate_streams import validate

    bundle = json.loads(args.archive_manifest.read_text())
    if bundle.get("source_commit") != "ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3":
        raise ValueError("dataset bundle source commit mismatch")

    # validate_streams calls build_ground_truth.build for controlled streams.
    # Replace that writer with verification of the archived ground-truth bundle.
    # This keeps validation read-only with respect to the data roots.
    def verify_existing(root, manifest):
        receipt = json.loads((Path(root) / "validation_receipt.json").read_text())
        if not build_ground_truth.verify_bundle(root, receipt):
            raise ValueError(f"ground-truth bundle mismatch: {root}")
        return {
            "ground_truth_hash": receipt["ground_truth_hash"],
            "ground_truth_files": receipt["ground_truth_files"],
        }

    build_ground_truth.build = verify_existing
    results = []
    started = time.time()
    for stream in bundle["streams"]:
        root = repo / stream["folder"]
        manifest_path = root / "manifest.json"
        receipt_path = root / "validation_receipt.json"
        manifest_hash = sha256(manifest_path)
        receipt_hash = sha256(receipt_path)
        if manifest_hash != stream["manifest_sha256"]:
            raise ValueError(f"manifest hash differs from bundle: {root}")
        if receipt_hash != stream["validation_receipt_sha256"]:
            raise ValueError(f"receipt hash differs from bundle: {root}")
        receipt = json.loads(receipt_path.read_text())
        if receipt.get("manifest_id") != stream["manifest_id"]:
            raise ValueError(f"manifest ID differs from bundle: {root}")

        result = validate(root)
        if not result.get("valid") or result.get("manifest_id") != stream["manifest_id"]:
            raise ValueError(f"stream validator rejected {root}: {result}")
        if result.get("ground_truth_hash") != receipt.get("ground_truth_hash"):
            raise ValueError(f"ground-truth receipt mismatch: {root}")
        results.append({
            "folder": stream["folder"],
            "setting": stream["setting"],
            "seed": stream["seed"],
            "manifest_sha256": manifest_hash,
            "validation_receipt_sha256": receipt_hash,
            "validation": result,
        })

    report = {
        "host": args.host,
        "source_commit": bundle["source_commit"],
        "archive_sha256": bundle["archive_sha256"],
        "streams_expected": len(bundle["streams"]),
        "streams_validated": len(results),
        "read_only": True,
        "started_at": started,
        "completed_at": time.time(),
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temp = args.output.with_suffix(args.output.suffix + ".tmp")
    temp.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    with temp.open("rb") as stream:
        os.fsync(stream.fileno())
    os.replace(temp, args.output)
    print(json.dumps({
        "host": args.host,
        "validated": len(results),
        "report": str(args.output),
        "read_only": True,
    }, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
