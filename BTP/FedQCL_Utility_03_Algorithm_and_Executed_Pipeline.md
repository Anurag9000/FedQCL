# Synchronization, report, selector, and aggregation mechanisms

## System objective and synchronization boundary

The experiment controls when client models participate in server synchronization. Local continual learning remains client-side: each client receives eligible training tasks in order, trains with local replay memory and sends a dense model state/update when selected. The server combines accepted updates under the configured aggregation rule. Model weights are not exchanged peer-to-peer; peer mode exchanges compact client report/election metadata. M1/M2/M3 identify report-reference/transport structures, while `sync_utility=local/server/peer` identifies who evaluates candidate utility/elections. They are distinct axes and not synonyms.

## Round pipeline in the executed implementation

1. Load current server state, client task stream, local replay buffer and synchronization controller state from the run configuration/checkpoint.
2. At configured window/task boundaries, capture eligible per-client reports. Reports summarize local evidence and include task/round/model-version coordinates. A cached model may be used for probes.
3. Serialize reports and account every delivered control/statistic payload per recipient. A report’s lack of support, version mismatch, insufficient samples or incompatible representation is explicit missing evidence.
4. Apply the selector: random/balanced/loss-only baseline; fixed count; local utility; centrally evaluated server utility; peer telemetry/elections; or full participation, subject to any budget schedule and minimum/maximum participation constraints.
5. For fresh-start jobs, download the current server model to admitted clients immediately before local optimization and upload their dense trained models. The ordinary post-aggregation download to all clients is omitted. This charges actual initialization and pretraining refresh bytes; a client that was not admitted does not silently get a server update. For nonfresh jobs, each client may retain a stale local version until configured refresh/sync behavior applies.
6. Train admitted clients with the same local task/replay optimizer. Aggregate the accepted model states using configured sample weights, unless the explicitly named delta aggregation option applies. FedAvg does not mean all clients participated.
7. Evaluate and record round/task metrics, participation and bytes; generate controlled counterfactual subset comparisons at audit checkpoints. The held-out task-specific test artifact is a final descriptive evaluation, separate from validation used in development.

The exact branch paths at the frozen run source are `system/flcore/sync/engine.py` (round orchestration and aggregate/evaluate), `continuation.py` (model/version deliveries), `protocol.py` (message path and fresh-start communication), `policies.py` and `utility.py` (selection scoring), `tier_a_signals.py`/`tier_a_reports.py` (report extraction/representation), `bandwidth.py`/`wire.py` (byte accounting/serialization), `counterfactual.py` (subset comparisons), `representative.py` (represented-mass gates), and `delta_ablation.py` (delta variant). The exact commit is recorded in every provenance artifact; current main may differ.

## Signal matrix A01–A08

| Code | Evidence concept | Meaning and limitations |
|---|---|---|
| A01 | Activation distribution | Distribution/moments of features under a frozen common feature anchor; describes represented feature statistics, not raw examples. |
| A02 | Functional predictions | Prediction-function evidence on a prescribed probe; depends on probe support and common evaluation coordinates. |
| A03 | Replay loss / forgetting | Local replay-loss and deterioration/retention signals that approximate local utility; proxy evidence, not future test accuracy. |
| A04 | Gradient interference | Current versus past shared-gradient compatibility; requires common native parameter coordinates/version rules. |
| A05 | Class-conditional prototypes | Class-indexed prototype/moment evidence in a common frozen representation; absent classes/support stay unknown. |
| A06 | Current/historical distribution | Reported support/distribution differences summarize current and past class/domain evidence; not ground-truth future distributions. |
| A07 | Cached model-update similarity | Similarity of cached completed updates; cache age and model version matter. |
| A08 | Replay-aware gradients | Current and replay gradient evidence; native-space comparisons need a compatible coordinate basis. |

## Reference/transport methods M1–M3

- **M1 / own:** local reference uses that client’s last successful sync/evidence. Communication can stay local for comparison, though its report may still be sent to the selector.
- **M2 / server:** reports are centrally collected and compared with server/aggregate reference. Central server evaluates utility/coalitions and provides score/roster responses; the communication accounting charges every recipient.
- **M3 / peer:** clients exchange compact telemetry and use deterministic peer elections/reconciliation. It is a logical peer-messaging scheme, not direct parameter averaging; payload deliveries are charged.

Mixed native gradient vectors from incompatible model versions are not treated as comparable. The implementation rejects collective native comparisons or uses its explicit fallback. The common-proxy branch projects to shared fixed coordinates; it is a diagnostic coordinate choice, not a trained global truth model.

## Utility score and sensitivity factors

The utility-based selector combines only delivered report fields and configured score terms: potential acquisition, retention/risk, coverage/novelty, fairness or matching, represented mass and confidence/uncertainty gates as configured. It scores admissible candidate sets and chooses under fixed k, budget or participation restrictions. Missing evidence is not silently replaced with ground-truth data. Term ablations (`no-mass`, `no-match`, `no-fair`, `no-risk`, `no-retention`) test score components; they do not prove each component is independently optimal.

Quantized telemetry/precision ablations affect logical message size and may change decision quality through lower-resolution evidence. FP16/INT8 and sketch dimension are logged by method. Adaptive precision depends on the prior decision reason and can use compact INT8/256 evidence after a confident choice, otherwise FP32/1024. These are algorithm parameters, not a physical link/network benchmark.

## Represented-mass aggregation (RMP)

When `sync_representative_beta` is enabled, the selected client may receive some weight from omitted current sample mass only if class evidence and each available current/historical gradient channel pass the configured discrepancy gate with matching task/round/native version. A common proxy can enable cross-version comparison; unknown or incompatible channels do not get fabricated. FedAvg weights are renormalized, so this reallocates normalized influence rather than increasing the global update magnitude. It does not reproduce omitted clients’ individual gradients or establish data interchangeability. Peer-election plans and related metadata are charged. The counterfactual engine applies the same rule when testing alternative subsets.

## Fresh, stale, and delta aggregation distinctions

- **Fresh-start:** admitted clients receive the current server model just before training; there is no ordinary post-aggregate broadcast to all clients. Client private examples/replay stay local.
- **Stale/continued:** client model versions can differ from the latest server version until a configured delivery. A stale reference/selector result is not the same experiment as fresh-start.
- **Delta aggregation:** applies sample-weighted floating displacements to the latest server state, with guarded variance/integer handling as implemented, while dense uploads still cross the communication boundary. This is an explicit ablation; it should not be described as ordinary FedAvg.

## Byte and participation accounting

The reported communication metric is audited **logical application bytes**, including native dense model tensor payloads, serialized message envelopes, initialization, control/statistic exchanges and per-recipient deliveries. It excludes packet/IP/TLS/network framing and is not wall-clock latency. `total_bytes`, `model_bytes`, `statistics_bytes`, `control_bytes`, upload/download totals, transactions, rounds, selected clients, skipped client-rounds, refreshes and ages appear in every applicable output. Validate the communication ledger with `communication_events`, `communication_rounds`, `communication_clients`, `communication_summary` and `bandwidth` audit artifacts.

## Code-as-run map at the frozen commit

The campaign code commit is `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`. These references are pinned to that commit because the current repository checkout later changed some sync files:

| Question | Executed source |
|---|---|
| Exact experiment inventory, case matrix, default/finalist definitions, tune profile list and validation-only rank | `scripts/utility_campaign.py` (`cases`, `TUNING_PROFILES`, `analyze`, rank function) |
| A01–A08 names and M1/M2/M3 finalist-to-policy mapping | `scripts/core_suite.py` and `configs/sync/core_signal_ledger.jsonl` |
| Controlled stream generation and declared design validation | `scripts/generate_streams.py` (`generate`), `scripts/stream_design.py` (`validate_spec`), `scripts/validate_streams.py` (`validate`), `configs/sync/settings/*.json` |
| Main global-round ordering, report extraction, client training/admission, aggregation and metric emission | `system/flcore/sync/engine.py` (`run_research`, `aggregate`) |
| Fresh/stale model-version delivery and cached client continuation | `system/flcore/sync/continuation.py`, `system/flcore/sync/protocol.py` |
| Utility scoring, report matching and represented-mass integration | `system/flcore/sync/utility.py`, `system/flcore/sync/policies.py`, `system/flcore/sync/representative.py` |
| A01–A08 report construction and feature/gradient/prototype encodings | `system/flcore/sync/tier_a_signals.py`, `system/flcore/sync/tier_a_reports.py`, `system/flcore/sync/signals.py` |
| Logical message schema, model payload sizes and byte ledger validation | `system/flcore/sync/wire.py`, `system/flcore/sync/bandwidth.py`, `system/flcore/sync/metrics.py` |
| Counterfactual subset rollout and ground-truth comparisons | `system/flcore/sync/counterfactual.py`, `system/flcore/sync/ground_truth.py` |
| Delta aggregation variant | `system/flcore/sync/delta_ablation.py` plus `engine.py` dispatch |
| Archive utility audit | `scripts/archive_utility_audit.py` |

The full per-job CLI and resolved configuration are carried in the captured `config.json`/job register. The source implementation explains semantics; the resulting logs and receipts establish what actually ran. A source comment or planned case alone is not treated as evidence that a run completed.

## Important interpretation constraints

Probes have compute cost; equal selected-client counts can cover different examples. The exact subset enumerator is restricted to small client counts (five here), and counterfactual results share the same trained model/checkpoint, so they are not independent training replications. The analytical risk term is not a calibrated confidence interval. The utility proxy was not trained for every scenario. No actual network congestion, packet loss, latency or deployment energy was measured. See the stage reports and per-job logs for method-specific evidence and exceptions.
