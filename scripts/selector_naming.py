"""Canonical, explicit names for signal-based selective-participation jobs.

Legacy A/M selector codes remain accepted as provenance aliases. New semantic
job names spell out the measured signal, descriptor mode, reference mode,
comparison operator, and any selector modifier.
"""
import re

REFERENCE_MODES = {
    "M1": "client_history_last_sync",
    "M2": "server_aggregate_history",
    "M3": "peer_reports",
    "M12": "client_and_server_history",
    "M13": "client_history_and_peer_reports",
    "M23": "server_history_and_peer_reports",
    "M123": "client_server_peer_references",
}

_AXIS_FLAGS = {
    "--sync-signal",
    "--sync-local-reference",
    "--sync-bank-reference",
    "--sync-peer-transport",
    "--sync-comparison",
    "--sync-comparison-view",
}
_RUNTIME_FLAGS = {
    "--sync-windowed",
    "--sync-controlled-stream",
    "--sync-audit-references",
    "--sync-counterfactual",
    "--sync-charge-control",
    "--sync-bandwidth-audit",
    "--sync-all-subsets",
    "--sync-forward-transfer-audit",
    "--sync-complementarity-audit",
}


def _slug(value):
    value = re.sub(r"[^a-zA-Z0-9]+", "-", str(value)).strip("-").lower()
    return value or "none"


def selector_dimensions(selector, signal, mechanism, policy, flags):
    """Return canonical axes plus the original selector code as an alias."""
    flags = list(flags)
    if mechanism == "baseline":
        baseline = "full" if policy == "full" else "random" if policy == "random" else _slug(policy)
        variant = "base"
        if selector.startswith("B-COUNT-"):
            baseline, variant = "random", "matched-count"
        elif selector.startswith("B-BYTES-"):
            baseline, variant = "random", "matched-bytes"
        return {
            "signal_name": "none",
            "signal_key": "none",
            "legacy_signal_family_id": "none",
            "descriptor_mode": "not-applicable",
            "reference_mode": "not-applicable",
            "comparison_operator": "not-applicable",
            "signal_operator_pair": "not-applicable",
            "selection_baseline": baseline,
            "selection_policy": policy,
            "selector_variant": variant,
            "legacy_selector_id": selector,
        }

    reference = REFERENCE_MODES.get(mechanism, _slug(mechanism))
    operator = "native-default"
    if "--sync-comparison" in flags:
        i = flags.index("--sync-comparison")
        if i + 1 < len(flags):
            operator = flags[i + 1]
    descriptor = "native" if "--sync-native-space" in flags else "defined"
    if "--sync-comparison-view" in flags:
        i=flags.index("--sync-comparison-view")
        if i+1<len(flags):descriptor=f"view-{_slug(flags[i+1])}"

    modifiers = []
    i = 0
    while i < len(flags):
        flag = flags[i]
        if flag in _AXIS_FLAGS:
            i += 2 if i + 1 < len(flags) else 1
            continue
        if flag in _RUNTIME_FLAGS:
            i += 1
            continue
        if flag == "--sync-native-space":
            i += 1
            continue
        if flag.startswith("--"):
            value = flags[i + 1] if i + 1 < len(flags) and not flags[i + 1].startswith("--") else "enabled"
            modifiers.append(f"{_slug(flag.removeprefix('--'))}-{_slug(value)}")
            i += 2 if value != "enabled" else 1
            continue
        i += 1
    variant = "__".join(modifiers) if modifiers else "base"
    pair = f"signal-{_slug(signal)}__operator-{_slug(operator)}"
    return {
        "signal_name": signal,
        "signal_key": signal,
        "legacy_signal_family_id": (re.search(r"A\d{2,3}", selector).group(0) if re.search(r"A\d{2,3}", selector) else "none"),
        "descriptor_mode": descriptor,
        "reference_mode": reference,
        "comparison_operator": operator,
        "signal_operator_pair": pair,
        "selection_baseline": "not-applicable",
        "selection_policy": policy,
        "selector_variant": variant,
        "legacy_selector_id": selector,
    }


def canonical_selector_name(selector, signal, mechanism, policy, flags):
    """Human-readable selector name with all independent axes spelled out."""
    d = selector_dimensions(selector, signal, mechanism, policy, flags)
    if d["selection_baseline"] != "not-applicable":
        parts = [f"selection-{d['selection_baseline']}"]
        if d["selector_variant"] != "base":
            parts.append(f"control-{d['selector_variant']}")
        return "__".join(parts)
    return "__".join((
        f"signal-{_slug(d['signal_name'])}",
        f"descriptor-{_slug(d['descriptor_mode'])}",
        f"reference-{_slug(d['reference_mode'])}",
        f"operator-{_slug(d['comparison_operator'])}",
        f"policy-{_slug(d['selection_policy'])}",
        f"variant-{_slug(d['selector_variant'])}",
    ))
