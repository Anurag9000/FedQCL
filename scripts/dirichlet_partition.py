"""Shared private-training partition for the matched incremental streams."""
import math


def validate_partition(spec):
    class_floor = spec.get("min_class_examples_per_client", 0)
    if (type(class_floor) is not int or class_floor < 0
            or not math.isfinite(spec["alpha"]) or spec["alpha"] <= 0
            or type(spec["min_window_examples"]) is not int
            or spec["min_window_examples"] < 32
            or not 0 <= spec["min_pairwise_label_tv"] < 1):
        raise ValueError("invalid Dirichlet partition parameters")


def window_counts(class_sizes, clients, windows, seed, task, spec):
    """Draw per-class shares once per task and spread each client's share over windows."""
    import numpy as np

    validate_partition(spec)
    class_floor = spec.get("min_class_examples_per_client", 0)
    if any(size < clients * class_floor for size in class_sizes):
        raise ValueError("class inventory cannot meet the per-client minimum")
    rng = np.random.default_rng(np.random.SeedSequence([seed, task, 0x444952]))
    for _ in range(1000):
        totals = np.empty((clients, len(class_sizes)), dtype=int)
        for label, size in enumerate(class_sizes):
            shares = rng.dirichlet(np.full(clients, spec["alpha"]))
            remainder = size - clients * class_floor
            cuts = (np.cumsum(shares)[:-1] * remainder).astype(int)
            totals[:, label] = class_floor + np.diff(np.r_[0, cuts, remainder])
        sizes = totals.sum(axis=1)
        if min(sizes) < windows * spec["min_window_examples"]:
            continue
        profiles = totals / sizes[:, None]
        distance = np.abs(profiles[:, None] - profiles[None, :]).sum(axis=2) / 2
        if np.min(distance[np.triu_indices(clients, k=1)]) < spec["min_pairwise_label_tv"]:
            continue

        # Spread the rounding remainders across windows without changing class
        # ownership. This keeps each client's total workload steady over time.
        counts = np.repeat((totals // windows)[:, None, :], windows, axis=1)
        for client in range(clients):
            cursor = 0
            for label, remainder in enumerate(totals[client] % windows):
                counts[client, (cursor + np.arange(remainder)) % windows, label] += 1
                cursor += remainder
        return counts
    raise ValueError("could not draw a Dirichlet split satisfying workload and label skew constraints")
