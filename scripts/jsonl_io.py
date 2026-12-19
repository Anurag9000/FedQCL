"""Small JSONL helpers that transparently support plain and gzip files."""
from __future__ import annotations

import gzip
import json
import os
from pathlib import Path


def open_jsonl(path, mode="rt", **kwargs):
    path = Path(path)
    if path.suffix == ".gz":
        return gzip.open(path, mode, **kwargs)
    return path.open(mode, **kwargs)


def read_jsonl(path):
    with open_jsonl(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_jsonl_atomic(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    compressed = path.suffix == ".gz"
    temporary = path.with_name(f".{path.name}.building" + (".gz" if compressed else ""))
    try:
        with open_jsonl(temporary, "wt", encoding="utf-8") as stream:
            for row in rows:
                stream.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
