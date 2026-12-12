# FedQCL utility campaign: complete experimental record

> Current numbers and corrected per-run values are in [the canonical 2026-12-08 results update](FedQCL_Utility_Canonical_Results_Update_20261208.md) and [current verified-job register](FedQCL_Utility_Current_Verified_Job_Register_20261208.jsonl.gz). The original 2026-12-07 export is retained for provenance.


## Scope and question

This retrospective now covers the **528-logical-job `utility-representative-matched-off` campaign**, using the **514 jobs currently marked `VERIFIED_COMPLETE`**. They comprise 491 training runs, 11 data-generation jobs, 11 independent stream validators, and one archive utility audit. The remaining 14 jobs are six running, seven dependency-blocked, and one requiring audit. The original result export was captured at **2026-12-07 19:15:40 UTC**; the canonical 2026-12-08 update rebuilds all current per-job records from final local outputs and corrects 22 earlier summaries that did not match their final-attempt artifacts. The complete campaign-wide analysis stage has not finished, so this is a verified-completed-job retrospective, not final campaign-wide validation.

The research problem is **communication-limited client participation in federated continual learning**: selecting a subset of clients at each global synchronization while their data distributions and learned histories change. The study asks whether utility estimates based on client-local/server/peer reports can choose useful participants under communication constraints, how that choice compares with random/fixed-count/full participation, whether representative mass can compensate for omitted sample mass, and how sensitive behavior is to stale/fresh starts, aggregation rule, telemetry quality, fairness/risk/retention terms, budget, client count, and setting shift.

The motivation is that all-client synchronization can be expensive, while client value changes as class/domain distributions, replay contents, task exposure, model versions and update directions diverge. A selected client may have high current sample mass but redundant evidence, or low count but unique information. Selection must therefore be evaluated jointly against predictive quality, forgetting/retention, actual logical communication, participation fairness, and deadline feasibility. This repository’s campaign operationalizes those factors with controlled streams, explicit communication accounting and counterfactual selection records; it does not demonstrate real network latency or deployment-scale performance.

## What the 514 currently completed jobs are

| Stage | Verified completed jobs | Kind and purpose |
|---|---:|---|
| Data | 22 | 11 controlled stream generation plus 11 independent source/manifest validators |
| Development | 14 | fixed-count baseline/selector comparison |
| Fixed | 297 | pruned signal/reference/election and fixed-k matrix |
| Aggregation | 13 | stale/fresh/delta protocol cases and retained selector variants |
| Budget | 16 | prospective 40%/60% byte-cap comparison |
| Matched | 12 | random schedule controls matched to selected-count schedules |
| Ablation | 16 | score-term, evidence, precision, sketch, skip and horizon ablations |
| Representation | 38 | server/peer represented-mass cases |
| Tuning | 22 | 11 non-default profiles on S04/S14 seed 42; the existing server condition is the default reference label |
| Tuning confirmation | 48 | profiles and random/server controls across seeds 43/44 |
| Confirmation | 12 | random/server transfer across six settings, seed 43 |
| Scale | 3 | random/server/peer at ten clients |
| Archive | 1 | retrospective utility/coalition audit over prior result matrices |
| **Total** | **514** | 491 train + 22 data + 1 archive |

Stage names above are preserved from the SQLite ledger. The fixed-stage matrix is **not** the full cross product: archive-informed pruning removed planned low-priority cells. Planned, incomplete and blocked jobs are documented only as boundary context and are not analyzed as outcomes.

## Common training protocol

- Dataset: CIFAR-100 divided into five sequential task blocks of 20 classes; class-incremental data stream assignment across clients is governed by each setting’s manifest. The server model is evaluated on five disjoint task test slices at the end (2,000 examples per task; 100 examples per class in the captured held-out rows).
- Model and optimizer: ResNet-18; FedAvg server aggregation with current sample-count weighting unless the explicit delta-aggregation ablation is enabled; SGD; learning rate 0.01; five local epochs per synchronization; local batch size 13.
- Continual learning: uniform experience replay on each client; total replay capacity is 2,500 samples, divided evenly (500/client for five clients; 250/client for ten clients); replay batch size 13. Client memories/data remain local. The experiment changes who synchronizes and what telemetry is exchanged; it does not change the local replay objective except where the named ablation does so.
- Schedule: 50 global rounds (round IDs 0–49). The controlled stream has ten windows per task. The job configuration, not a loose narrative, is the authority for each run’s policy, k, mode, signal, budget, seed, fresh-start flag and special options.
- Initialization: bootstrap behavior and any all-client round-zero model/probe work are accounted separately. Full participation and partial participation do not have the same recurring participant count, and equal prospective byte ceilings do not mean equal realized bytes.
- Evaluation: the official run configuration evaluates on validation during development. Captured `heldout_test_metrics.json` is a separate final diagnostic over all five tasks. Do not use that held-out file to retroactively claim a test-set-tuned selection procedure.
- Execution/provenance: all 514 verified outputs report source commit `ffba3c80fb9c5ec57f7be1b921302c6ed09c80a3`; per-job config, manifest ID, ground-truth hash, runtime, receipt, and checksums are in the canonical current job register and local sync-audit manifest. At the source-reference audit, the tracked `anurag9000/utility-representative-matched-off` ref resolved to this same `ffba3c80` commit. The current checkout’s `main` and dirty working tree have later differences; implementation claims here use the frozen commit only, and no repository source files were changed to produce these notes.

## Experimental controls and causal limits

The core controls are random selection, balanced selection, loss-only ordering, local/server/peer utility, and full participation, with exact availability differing by stage. Fresh-start, stale/continued initialization and delta updates are protocol contrasts, not interchangeable names. Byte-budget and count-matched conditions control different quantities. Represented-mass settings change aggregation weights of selected clients subject to evidence gates; they do not add omitted clients’ individual updates. Signal/reference and method matrix cells often differ in reports, model-reference age, communication, and selection schedule at once.

Accordingly, comparisons should be paired within the same setting, seed, client count, mode and stage whenever possible. Means pooled over method families or settings are inventory statistics, not treatment effects. Training seeds are sparse (many blocks use seed 42 only); the 12-setting-transfer check uses seed 43; the tuning confirmation includes seeds 43 and 44. Some per-setting/method cells have n=1. No population-level confidence claim follows from a one-run cell.

## Results and status semantics

`VERIFIED_COMPLETE` is the campaign coordinator’s acceptance state, checked against output receipt and required artifact set. It does not mean this agent reran training. The canonical update reconciles all 514 current ledger rows to their final local output and receipt, checks 491 training trajectories (50 rounds and five task test rows per run), and records artifact hashes. The actual local result tree is the checkout symlink target identified in the sync audit; the historical snapshot path noted in the 2026-12-07 export is absent from this checkout.

The all-491 descriptive pooled held-out test mean is **not** a scientific headline because the pool mixes settings, methods, participant counts, fresh/stale state and ablations. Family reports therefore list per-run values and per-setting/condition summaries. Validation outcomes are used for development interpretation; test outcomes are reported descriptively. No statistical significance or causal gain is claimed without a prespecified matched contrast and adequate replication.
