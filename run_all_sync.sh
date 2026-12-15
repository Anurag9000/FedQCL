#!/usr/bin/env bash
# Core: 360 primary + 22 paired ten-client runs, seed 42; three LR prefixes.
# Pilot: 285 primary signal-mechanism trajectories (diagnostic only).
# Generation, ground truth, ten counterfactual checkpoints per run, analysis.
# Historical combinatorial suite requires explicit opt-in.
set -euo pipefail
cd "$(dirname "$0")"
python -m unittest discover -s tests -v
suite="${SYNC_SUITE:-core}"
case "$suite" in
  core) ledger=experiments/job_ledger.jsonl ;;
  pilot) ledger=experiments/job_ledger_pilot.jsonl ;;
  extended) ledger=experiments/job_ledger_extended.jsonl ;;
  exhaustive) ledger=experiments/job_ledger_exhaustive.jsonl ;;
  utility) ledger=experiments/job_ledger_utility.jsonl ;;
  comparisons) ledger=experiments/job_ledger_comparisons.jsonl ;;
  comparison_exhaustive) ledger=experiments/job_ledger_comparison_exhaustive.jsonl ;;
  *) echo "Unknown SYNC_SUITE: $suite" >&2; exit 2 ;;
esac
if [[ -n "${SYNC_COMPARISON_SHARD:-}" ]]; then ledger="${ledger%.jsonl}_${SYNC_COMPARISON_SHARD/:/_seed}.jsonl"; fi
args=(--suite "$suite" --output "$ledger")
if [[ -n "${SYNC_COMPARISON_SHARD:-}" ]]; then args+=(--comparison-shard "$SYNC_COMPARISON_SHARD"); fi
if [[ -n "${TINYIMAGENET_ROOT:-}" ]]; then args+=(--tiny-root "$TINYIMAGENET_ROOT"); fi
python scripts/build_job_ledger.py "${args[@]}"
if [[ $# -eq 0 ]]; then
  python scripts/run_campaign.py --ledger "$ledger" --resume
elif [[ "$1" == "--all" ]]; then
  shift
  python scripts/run_campaign.py --ledger "$ledger" --resume "$@"
else
  python scripts/run_campaign.py --ledger "$ledger" "$@"
fi
