"""Shadow reports for offline replay of the incremental selector roster."""
from copy import copy
from dataclasses import asdict

from .signals import SignalExtractor


PROBE_VIEWS = {
    "A33": ("tier_a_ext_temporal_trajectory", "derivative_functional"),
    "A93": ("tier_a_ext_temporal_dependence", "derivative_functional"),
    "A144": ("tier_a_ext_feature_split_half_reliability", "bray_curtis"),
}


def make_extractors(args):
    extractors = {}
    for signal, (kind, operator) in PROBE_VIEWS.items():
        config = copy(args)
        config.sync_signal = kind
        config.sync_comparison = operator
        config.sync_comparison_view = "native"
        extractors[signal] = SignalExtractor(config)
    return extractors


def capture(extractors, client, data, task, round_index, model_version):
    """Use independent history and keep shadow evidence out of selection."""
    shadow = copy(client)
    history = client.signal_history.setdefault("offline_probe_history", {})
    reports = {}
    for signal, extractor in extractors.items():
        shadow.signal_history = history.setdefault(signal, {})
        report, cost = extractor.before(shadow, data, None, task, round_index, model_version)
        reports[signal] = {"report": asdict(report) if report is not None else None,
                           "cost": cost}
    return reports
