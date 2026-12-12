# Archive utility audit and retrospective counterfactual analysis

One completed `archive` analysis job is included among the 509 verified jobs. Its purpose is to audit older completed matrices and controlled counterfactual results for utility/selection structure; it is not a new training run and it does not fit or deploy a learned predictor. The job output is `verified_results/utility-archive-audit/` in the canonical snapshot and its exact summary/hash/CSV inventory is included in the register.

## Questions and procedures

- Compare selectors at the same selected-client count when that exact schedule is available; report regret against enumerated subsets only at recorded checkpoint/round coordinates.
- Compute uniform expected gains only when all subsets in the declared comparison set exist. Exact Shapley values require a complete powerset. Do not interpolate or extrapolate from missing coalitions.
- Compute pairwise coalition interactions only from complete matched coalition records. Such interaction is local to a trained checkpoint and selected context.
- Analyze client reports/selection under prior bytes, visits, ages, model version, model size, cap and setting context; include telemetry/peer-plan bytes.
- Construct Pareto frontiers per setting/seed using validation accuracy, forgetting and actual bytes. Byte-cap target crossings are observed only at tested points; do not interpolate a curve between them.

## Interpretation

The audit supplies structural diagnostic evidence about which signals/coalitions may explain a chosen subset’s counterfactual value. Its comparisons are conditioned on a fixed model history and may have incomplete coverage. It cannot establish that an online method generalizes, that a proposed utility score is optimal, or that a signal causes a training accuracy improvement. `archive_summary.json`, `archive_rounds.csv.gz`, `archive_interactions.csv.gz`, and `archive_shapley.csv.gz` are the source evidence; all 16,204 CSV rows are also flattened into [`FedQCL_Utility_Archive_Audit_Tables.jsonl.gz`](FedQCL_Utility_Archive_Audit_Tables.jsonl.gz). The verified-job register and snapshot manifest preserve exact identity and source/stored hashes. The complete campaign-wide `utility-analysis` aggregate was not verified complete in the latest ledger, so this archive audit does not substitute for it.
