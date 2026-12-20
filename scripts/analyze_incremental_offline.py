#!/usr/bin/env python3
"""Replay selector decisions on frozen random-control trajectories."""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "system"))

from flcore.sync.comparators import wrap
from flcore.sync.decision_audit import report
from flcore.sync.protocol import Controller
from flcore.sync.wire import quantize_report


def analyze(source, signal, operator, policy, k):
    source = Path(source)
    config = json.loads((source.parent / "config.json").read_text())
    if config["sync_policy"] != "random" or config["sync_k"] != k or not config.get("sync_offline_probes"):
        raise ValueError("offline replay requires its matching random control with shadow probes enabled")
    args = SimpleNamespace(**config)
    args.sync_policy = policy
    args.sync_local_reference = "last_sync"
    args.sync_bank_reference = "aggregate"
    args.sync_peer_transport = "central"
    args.sync_comparison = operator
    args.sync_comparison_view = "native"
    controller = Controller(args, range(args.num_clients))
    output = []
    with source.open() as handle:
        for index, line in enumerate(handle):
            row = json.loads(line)
            if row["round"] != index:
                raise ValueError("random control rounds must be contiguous")
            available = row["available"]
            evidence = row["offline_reports"]
            if set(evidence) != {str(i) for i in available}:
                raise ValueError(f"incomplete shadow report capture at round {index}")
            reports = {}
            for client in available:
                value = evidence[str(client)][signal]["report"]
                current = report(value) if value is not None else None
                if current is not None and (not current.valid() or
                        (current.client, current.round, current.task) != (client, index, row["task"])):
                    raise ValueError(f"invalid shadow report at round {index}, client {client}")
                current = wrap(current, None, args)
                reports[client], _ = quantize_report(current, args.sync_wire_format)
            proposed = controller.decide(index, reports, available)
            decision = controller.decisions[-1]
            output.append({"round": index, "task": row["task"], "proposed": list(proposed),
                           "bootstrap": index == 0, "realized": row["selected"],
                           "reports": sum(value is not None for value in reports.values()),
                           "scores": decision["scores"], "references": decision["references"],
                           "coverage": decision["coverage"]})
            # Advance references using the observed uploads and downloads.
            # Proposed decisions never feed back into the model or reference history.
            controller.model_version = row["version"]
            controller.ingest_uploads(index, reports, row["accepted"], row["uploaded"])
            controller.complete(index, reports, row["accepted"], row["downloaded"],
                                uploaded=row["uploaded"], ingested=True)
    if len(output) != args.global_rounds + 1 or not any(row["reports"] for row in output):
        raise ValueError("offline replay had incomplete rounds or no usable reports")
    return {"schema": 1, "scope": "frozen_random_control", "signal": signal,
            "operator": operator, "policy": policy, "k": k, "rounds": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--signal", required=True)
    parser.add_argument("--operator", required=True)
    parser.add_argument("--policy", choices=("own", "server", "peer"), required=True)
    parser.add_argument("--k", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.source, args.signal, args.operator, args.policy, args.k)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    temporary.replace(args.output)


if __name__ == "__main__":
    main()
