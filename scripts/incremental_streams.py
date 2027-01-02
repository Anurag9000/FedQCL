#!/usr/bin/env python3
"""Build and validate the matched Class-IL and Domain-IL CIFAR-100 streams.

The generated shards use the controlled-window format consumed by the research
engine, while keeping this protocol separate from the existing Task-IL stream.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEAN = (.5071, .4867, .4408)
STD = (.2675, .2565, .2761)
PROTOCOLS = ("class_il", "domain_permuted", "domain_rotated")
ROTATION_DEGREES = (0, 15, 30, 45, 60)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                  allow_nan=False).encode()).hexdigest()


def spatial_permutation(seed: int, task: int) -> np.ndarray:
    import numpy as np
    if task == 0:
        return np.arange(32 * 32, dtype=np.int32)
    rng = np.random.default_rng(np.random.SeedSequence([seed, 0x5045524D, task]))
    return rng.permutation(32 * 32).astype(np.int32)


def transform_images(images: np.ndarray, protocol: str, task: int,
                     permutation: np.ndarray | None = None) -> np.ndarray:
    """Transform NHWC uint8 RGB images. Rotations are fixed, bilinear, mean-filled."""
    import numpy as np
    x = np.asarray(images)
    if x.ndim != 4 or x.shape[1:] != (32, 32, 3) or x.dtype != np.uint8:
        raise ValueError("expected NHWC CIFAR-100 uint8 RGB images")
    if protocol == "class_il":
        return x.copy()
    if protocol == "domain_permuted":
        p = spatial_permutation(42, task) if permutation is None else np.asarray(permutation)
        if p.shape != (1024,) or not np.array_equal(np.sort(p), np.arange(1024)):
            raise ValueError("invalid spatial permutation")
        # Move RGB triplets as a unit; never shuffle color channels.
        return x.reshape(len(x), 1024, 3)[:, p, :].reshape(-1, 32, 32, 3).copy()
    if protocol == "domain_rotated":
        from PIL import Image
        angle = ROTATION_DEGREES[task]
        fill = tuple(int(round(255 * float(v))) for v in MEAN)
        out = np.empty_like(x)
        for i, image in enumerate(x):
            out[i] = np.asarray(Image.fromarray(image, mode="RGB").rotate(
                angle, resample=Image.Resampling.BILINEAR, expand=False,
                fillcolor=fill), dtype=np.uint8)
        return out
    raise ValueError(f"unknown incremental protocol {protocol!r}")


def normalized(images: np.ndarray) -> np.ndarray:
    import numpy as np
    x = images.astype(np.float32).transpose(0, 3, 1, 2) / 255.0
    mean = np.asarray(MEAN, dtype=np.float32)[None, :, None, None]
    std = np.asarray(STD, dtype=np.float32)[None, :, None, None]
    return (x - mean) / std


def write_shard(root: Path, task: int, split: str, client: int,
                x: np.ndarray, y: np.ndarray, ids: np.ndarray,
                windows: np.ndarray, transform: dict) -> tuple[str, str]:
    import numpy as np
    rel = Path(f"task_{task}") / split / f"{client}.npz"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"x": x, "y": y.astype(np.int64), "ids": ids.astype(np.int64),
               "window": windows.astype(np.int64)}
    np.savez_compressed(path, data=payload, transform=json.dumps(transform, sort_keys=True))
    return rel.as_posix(), sha256(path)


def class_counts(protocol: str, seed: int) -> np.ndarray:
    """Return exact counts indexed by task, client, window and class."""
    import numpy as np
    from dirichlet_partition import window_counts

    setting = stream_setting(protocol)
    spec = setting["private_dirichlet"]
    clients, tasks, windows = (setting[k] for k in ("clients", "tasks", "windows_per_task"))
    classes, task_classes = setting["num_classes"], setting["classes_per_task"]
    if protocol == "class_il":
        counts = np.zeros((tasks, clients, windows, classes), dtype=np.int16)
        for task in range(tasks):
            counts[task, :, :, task * task_classes:(task + 1) * task_classes] = window_counts(
                [setting["training_examples_per_class"]] * task_classes, clients, windows, seed, task, spec)
        return counts

    # Use one set of class quotas for both transforms and all domains.
    # Source image identities are allocated independently of these quotas.
    counts = window_counts([setting["training_examples_per_class_per_domain"]] * classes,
                           clients, windows, seed, 0, spec)
    if not np.all(counts.sum(axis=1) >= 1):
        raise ValueError("every client must see every class over each domain")
    return np.repeat(counts[None, ...], tasks, axis=0)


def stream_setting(protocol: str) -> dict:
    settings = {
        "class_il": "CLASS_INCREMENTAL.json",
        "domain_permuted": "DOMAIN_PERMUTED_CIFAR100.json",
        "domain_rotated": "DOMAIN_ROTATED_CIFAR100.json",
    }
    path = ROOT / "configs/sync/settings" / settings[protocol]
    return json.loads(path.read_text())


def _cifar(raw_root: Path, download: bool):
    import numpy as np
    from torchvision.datasets import CIFAR100
    train = CIFAR100(str(raw_root), train=True, download=download)
    test = CIFAR100(str(raw_root), train=False, download=download)
    return np.asarray(train.data), np.asarray(train.targets, dtype=np.int64), \
        np.asarray(test.data), np.asarray(test.targets, dtype=np.int64)


def evaluation_view(images, labels, protocol: str, task: int, classes_per_task: int,
                   permutation=None):
    """Select and transform aligned evaluation rows, retaining source IDs."""
    import numpy as np
    if protocol == "class_il":
        ids = np.flatnonzero((labels >= task * classes_per_task) &
                             (labels < (task + 1) * classes_per_task))
    else:
        ids = np.arange(len(labels), dtype=np.int64)
    ids = ids.astype(np.int64, copy=False)
    return transform_images(images[ids], protocol, task, permutation), labels[ids], ids


def generate(protocol: str, output: Path, seed: int = 42,
             raw_root: Path | None = None, download: bool = False) -> dict:
    import numpy as np
    if protocol not in PROTOCOLS:
        raise ValueError(f"protocol must be one of {PROTOCOLS}")
    root = output.resolve()
    if (root / "manifest.json").exists():
        raise FileExistsError(f"refusing to overwrite {root / 'manifest.json'}")
    raw_root = (raw_root or ROOT / "data/raw").resolve()
    train_alloc.clear(); train_alloc_slots.clear()
    train_x, train_y, test_x, test_y = _cifar(raw_root, download)
    if len(train_y) != 50000 or len(test_y) != 10000 or not np.all(np.bincount(train_y) == 500):
        raise ValueError("unexpected CIFAR-100 inventory")
    root.mkdir(parents=True, exist_ok=True)
    setting = stream_setting(protocol)
    clients, tasks, windows = (setting[k] for k in ("clients", "tasks", "windows_per_task"))
    classes, task_classes = setting["num_classes"], setting["classes_per_task"]
    val_count, probe_count = setting["validation_per_class"], setting["public_probe_per_class"]
    reserved_count = val_count + probe_count
    counts = class_counts(protocol, seed)
    manifest = {
        "schema": 2, "dataset": "cifar100", "protocol": protocol, "seed": seed,
        "clients": clients, "tasks": tasks, "classes_per_task": classes, "num_classes": classes,
        "windows": windows, "train_inventory": int(counts.sum()), "test_inventory": 10000,
        "validation_per_class": val_count, "public_probe_per_class": probe_count,
        "normalization": {"mean": list(MEAN), "std": list(STD)},
        "transform": {"permutation": "identity_then_seeded_spatial_rgb_triplet" if protocol == "domain_permuted" else None,
                      "rotation_degrees": list(ROTATION_DEGREES) if protocol == "domain_rotated" else None,
                      "rotation_interpolation": "bilinear", "rotation_fill_rgb": [int(round(255 * float(v))) for v in MEAN]},
        "shards": {}, "tasks_data": [],
    }
    manifest["private_dirichlet"] = setting["private_dirichlet"]
    allocated_ids: set[int] = set()
    for cls in range(classes):
        perm = np.random.default_rng(np.random.SeedSequence([seed, cls, 1])).permutation(
            np.flatnonzero(train_y == cls))
        val_ids = perm[:val_count]
        probe_ids = perm[val_count:reserved_count]
        private_ids = perm[reserved_count:]
        if protocol == "class_il":
            task = cls // task_classes
            domain_chunks = [private_ids]
        else:
            task = -1
            domain_chunks = np.array_split(private_ids, tasks)
            if any(len(v) != setting["training_examples_per_class_per_domain"] for v in domain_chunks):
                raise AssertionError("domain stream must allocate 90 distinct source images per class")
        allocated_ids.update(map(int, val_ids)); allocated_ids.update(map(int, probe_ids))
        for task_i, ids in enumerate(domain_chunks):
            if protocol == "class_il": task_i = task
            if task_i < 0: raise AssertionError("task assignment")
            # Fill storage after constructing the exact per-class allocation.
            yield_key = (task_i, cls)
            train_alloc.setdefault(yield_key, []).extend(map(int, ids))
        allocated_ids.update(map(int, val_ids)); allocated_ids.update(map(int, probe_ids))
    # The temporary inventory is collected above; allocate each class/task over
    # client-window slots using the exact margin table.
    for task_i in range(tasks):
        for cls in range(classes):
            if protocol == "class_il" and cls // task_classes != task_i:
                continue
            ids = np.asarray(train_alloc.get((task_i, cls), ()), dtype=np.int64)
            expected = int(counts[task_i, :, :, cls].sum())
            if len(ids) != expected:
                raise ValueError(f"task {task_i}, class {cls}: expected {expected} train IDs, found {len(ids)}")
            order = np.random.default_rng(np.random.SeedSequence([seed, task_i, cls, 4])).permutation(len(ids))
            ids = ids[order]
            if set(map(int, ids)) & allocated_ids:
                raise ValueError("training source IDs overlap validation/probes or another task")
            allocated_ids.update(map(int, ids))
            cursor = 0
            for client in range(clients):
                for window in range(windows):
                    n = int(counts[task_i, client, window, cls])
                    selected = ids[cursor:cursor + n]; cursor += n
                    if len(selected) != n: raise AssertionError("allocation underflow")
                    train_alloc_slots.setdefault((task_i, client, window), []).extend(map(int, selected))
            if cursor != len(ids): raise AssertionError("allocation overflow")
        if protocol == "class_il":
            # Class-IL and Domain-IL intentionally have distinct class support.
            expected_class_ids = range(task_i * task_classes, (task_i + 1) * task_classes)
        else:
            expected_class_ids = range(classes)
        per_task = {int(k): v for (t, k), v in train_alloc.items() if t == task_i}
        if set(per_task) != set(expected_class_ids): raise AssertionError("task class support mismatch")
        transforms = transform_parameters(protocol, seed, task_i)
        for client in range(clients):
            images, labels, ids, window_ids = [], [], [], []
            for window in range(windows):
                cell = np.asarray(train_alloc_slots[(task_i, client, window)], dtype=np.int64)
                cell = np.asarray(sorted(cell), dtype=np.int64)
                pixels = train_x[cell]
                pixels = transform_images(pixels, protocol, task_i,
                    np.asarray(transforms["permutation"], dtype=np.int32) if transforms.get("permutation") else None)
                images.extend(normalized(pixels)); labels.extend(train_y[cell]); ids.extend(cell)
                window_ids.extend([window] * len(cell))
            rel, checksum = write_shard(root, task_i, "train", client, np.asarray(images),
                np.asarray(labels), np.asarray(ids), np.asarray(window_ids), transforms)
            manifest["shards"][rel] = checksum
        # Evaluation and public-probe shards exist for every task/domain.
        test_task = task_i
        eval_transform = transform_parameters(protocol, seed, test_task)
        test_pixels, test_labels, test_ids = evaluation_view(
            test_x, test_y, protocol, test_task, task_classes,
            np.asarray(eval_transform["permutation"], dtype=np.int32)
            if eval_transform.get("permutation") else None)
        for split, source_x, source_y, source_ids in (("test", test_pixels, test_labels, test_ids),):
            for client, piece in enumerate(np.array_split(np.arange(len(source_ids)), clients)):
                rel, checksum = write_shard(root, task_i, split, client,
                    normalized(source_x[piece]), source_y[piece], source_ids[piece],
                    np.zeros(len(piece), dtype=np.int64), eval_transform)
                manifest["shards"][rel] = checksum
        # Each task gets its own transformed view of the held-out training
        # validation and public-probe identities. No training image is reused.
        if protocol == "class_il":
            eval_classes = range(task_i * task_classes, (task_i + 1) * task_classes)
        else:
            eval_classes = range(classes)
        for split, per_class_slice in (("validation", slice(0, val_count)),
                                       ("public_probe", slice(val_count, reserved_count))):
            eval_ids = []
            for cls in eval_classes:
                source_ids = np.random.default_rng(np.random.SeedSequence([seed, cls, 1])).permutation(
                    np.flatnonzero(train_y == cls))
                eval_ids.extend(source_ids[per_class_slice].tolist())
            eval_ids = np.asarray(eval_ids, dtype=np.int64)
            eval_transform = transform_parameters(protocol, seed, task_i)
            view = transform_images(train_x[eval_ids], protocol, task_i,
                np.asarray(eval_transform["permutation"], dtype=np.int32)
                if eval_transform.get("permutation") is not None else None)
            for client, piece in enumerate(np.array_split(np.arange(len(eval_ids)), clients)):
                rel, checksum = write_shard(root, task_i, split, client,
                    normalized(view[piece]), train_y[eval_ids[piece]], eval_ids[piece],
                    np.zeros(len(piece), dtype=np.int64), eval_transform)
                manifest["shards"][rel] = checksum
        manifest["tasks_data"].append({"task": task_i, "class_ids": list(expected_class_ids),
            "counts": counts[task_i].sum(1).tolist(), "window_counts": counts[task_i].sum(-1).tolist(),
            "transform": eval_transform})
    manifest["manifest_id"] = hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    tmp = root / "manifest.json.tmp"
    tmp.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    tmp.replace(root / "manifest.json")
    return manifest


def transform_parameters(protocol: str, seed: int, task: int) -> dict:
    if protocol == "domain_permuted":
        return {"protocol": protocol, "task": task,
                "permutation": spatial_permutation(seed, task).tolist(), "rgb_triplets": True}
    if protocol == "domain_rotated":
        return {"protocol": protocol, "task": task, "degrees": ROTATION_DEGREES[task],
                "interpolation": "bilinear", "fill_rgb": [int(round(255 * float(v))) for v in MEAN]}
    return {"protocol": protocol, "task": task}


def validate(root: Path, protocol: str, raw_root: Path | None = None,
             verify_source: bool = False) -> dict:
    import numpy as np
    root = root.resolve(); m = json.loads((root / "manifest.json").read_text())
    if m.get("protocol") != protocol or m.get("seed") != 42:
        raise ValueError("protocol/seed mismatch")
    payload={k:v for k,v in m.items() if k!="manifest_id"}
    if hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()!=m.get("manifest_id"):
        raise ValueError("manifest fingerprint mismatch")
    setting = stream_setting(protocol)
    clients, tasks, num_windows = (setting[k] for k in ("clients", "tasks", "windows_per_task"))
    classes, task_classes = setting["num_classes"], setting["classes_per_task"]
    if (m["clients"], m["tasks"], m["windows"], m["num_classes"]) != (clients, tasks, num_windows, classes):
        raise ValueError("stream dimensions do not match the setting")
    splits = ("train", "validation", "public_probe", "test")
    expected_shards = {f"task_{t}/{split}/{i}.npz"
                       for t in range(tasks) for split in splits for i in range(clients)}
    if len(m.get("tasks_data", [])) != tasks or set(m["shards"]) != expected_shards:
        raise ValueError("task or shard inventory mismatch")
    eval_totals = {"validation": task_classes * setting["validation_per_class"],
                   "public_probe": task_classes * setting["public_probe_per_class"],
                   "test": task_classes * 100}
    for rel, expected in m["shards"].items():
        path = root / rel
        if not path.is_file() or sha256(path) != expected:
            raise ValueError(f"shard hash mismatch: {rel}")
    expected_counts = class_counts(protocol, m["seed"])
    if m.get("private_dirichlet") != setting["private_dirichlet"]:
        raise ValueError("stream Dirichlet configuration mismatch")
    private_ids = set()
    source_test = None
    if verify_source:
        _, _, test_x, test_y = _cifar((raw_root or ROOT / "data/raw").resolve(), False)
        if len(test_y) != 10000:
            raise ValueError("unexpected CIFAR-100 test source inventory")
        source_test = (test_x, test_y)
    for t in range(tasks):
        for split in splits:
            for i in range(clients):
                path = root / f"task_{t}" / split / f"{i}.npz"
                if not path.exists(): raise ValueError(f"missing shard {path.relative_to(root)}")
                with np.load(path, allow_pickle=True) as z: data = z["data"].item()
                if len(data["x"]) != len(data["y"]) or len(data["x"]) != len(data["ids"]):
                    raise ValueError(f"row count mismatch in {path}")
                if split == "train":
                    expected_rows = int(expected_counts[t, i].sum())
                else:
                    quotient, remainder = divmod(eval_totals[split], clients)
                    expected_rows = quotient + (i < remainder)
                if len(data["x"]) != expected_rows:
                    raise ValueError(f"{split} row count mismatch in {path}")
                if split == "train":
                    labels, windows = data["y"], data["window"]
                    if np.any((labels < 0) | (labels >= classes) | (windows < 0) | (windows >= num_windows)):
                        raise ValueError(f"label or window out of range in {path}")
                    actual = np.bincount(windows * classes + labels, minlength=num_windows * classes).reshape(num_windows, classes)
                    if not np.array_equal(actual, expected_counts[t, i]):
                        raise ValueError(f"client label allocation mismatch in {path}")
                    ids = set(map(int, data["ids"]))
                    if len(ids) != expected_rows or ids & private_ids:
                        raise ValueError(f"duplicate private training IDs in {path}")
                    private_ids.update(ids)
                elif split == "test" and source_test is not None:
                    test_x, test_y = source_test
                    source_ids = np.asarray(data["ids"], dtype=np.int64)
                    transform = transform_parameters(protocol, m["seed"], t)
                    expected_x = transform_images(test_x[source_ids], protocol, t,
                        np.asarray(transform["permutation"], dtype=np.int32)
                        if transform.get("permutation") else None)
                    if (not np.array_equal(data["y"], test_y[source_ids]) or
                            not np.array_equal(data["x"], normalized(expected_x))):
                        raise ValueError(f"test image/label/source-ID alignment mismatch: {path.relative_to(root)}")
    receipt = {"valid": True, "protocol": protocol, "manifest_id": m["manifest_id"],
               "source_test_alignment_verified": source_test is not None,
               "shards": len(m["shards"]), "train_examples": int(expected_counts.sum()),
               "validation_views": tasks * eval_totals["validation"],
               "public_probe_views": tasks * eval_totals["public_probe"],
               "test_views": tasks * eval_totals["test"]}
    (root / "validation_receipt.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    return receipt


# These inventories are intentionally module-local so each generation call has
# a fresh isolated allocation state.
train_alloc: dict[tuple[int, int], list[int]] = {}
train_alloc_slots: dict[tuple[int, int, int], list[int]] = {}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("generate", "validate"))
    p.add_argument("--protocol", choices=PROTOCOLS, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--raw-root", type=Path, default=ROOT / "data/raw")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--download", action="store_true")
    p.add_argument("--verify-source", action="store_true",
                   help="compare held-out test shard pixels and labels with their CIFAR source IDs")
    a = p.parse_args()
    if a.action == "generate":
        train_alloc.clear(); train_alloc_slots.clear()
        m = generate(a.protocol, a.output, a.seed, a.raw_root, a.download)
        print(json.dumps({"manifest_id": m["manifest_id"], "root": str(a.output.resolve())}))
    else:
        print(json.dumps(validate(a.output, a.protocol, a.raw_root, a.verify_source), sort_keys=True))


if __name__ == "__main__":
    main()
