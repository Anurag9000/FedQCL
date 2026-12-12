# Controlled continual-learning data and stream settings

## Purpose

The 22 completed `data` jobs comprise 11 data-generation jobs and 11 validation jobs. Each validator independently checks the generated source allocation/schedule and writes a receipt. Training jobs refer to these setting/seed datasets by manifest ID and ground-truth hash. Exact full manifests, schedule specifications and validation receipts are in the completed-job register and canonical result directories; `FedQCL_Utility_Controlled_Stream_Settings.json` reproduces the seven setting definitions used by this campaign.

## Shared generator design

The named stream generator builds a 5-task, 100-class CIFAR-100 stream with ten temporal windows per task. The data protocol defines five brightness-domain bins, Dirichlet alpha 10, temporal persistence 0.75, label specialization 0.9 and domain specialization 0.9, then arranges five regimes: similar, clustered, separated, reassigned and conditional. These are target design knobs; measured validation is supplied by each setting’s exact schedule and validation receipt. They are not proof of realized properties until checked against that receipt.

At the 5-client settings, data are assigned separately across clients under the controlled allocation procedure. The S14N10 ten-client setting is a split-dynamic extension; its tolerances differ and its counterfactual audit is narrower. Do not infer every setting has the same task-by-window assignment just from the common template: consult `ground_truth/specification.json` from that exact setting/seed.

## Settings used by completed campaign jobs

| ID | Name | Clients | Generator mode | Intended stress/property | Campaign role |
|---|---|---:|---|---|---|
| S01 | Near-IID stable | 5 | named / similar | relatively similar and stable client data | cross-setting confirmation |
| S04 | Two fixed groups | 5 | named / clustered | persistent two-group structure | main development, fixed matrix, tuning |
| S08 | Asynchronous client-specific drift | 5 | named / asynchronous | client histories drift asynchronously | cross-setting confirmation |
| S13 | Divergent history, matched current labels | 5 | named / history_different_current_similar | prior histories diverge while current labels are constrained to be similar | cross-setting confirmation |
| S14 | Combined cyclic stress test | 5 | balanced_dynamic | cycles through similar, clustered, separated, reassigned and conditional regimes | primary stress setting, profile development and many ablations |
| S18 | Matched history, divergent current labels | 5 | named / history_similar_current_different | similar history but current-label divergence | cross-setting confirmation |
| S14N10 | S14 paired split, ten clients | 10 | split_dynamic | S14-style dynamics after client population expansion | representation and scale check |

All setting JSON files share alpha=10, ten windows/task, five domain bins, persistence 0.75 and specialization 0.9 except where the exact S14N10 tolerance/schedule specification differs. The complete settings JSON is adjacent to this file.

## Schedule and validation semantics

The base five-client settings predefine counterfactual audit rounds 1, 3, 11, 13, 21, 23, 31, 33, 41 and 43, spanning early/late positions in successive task windows. The ten-client paired split uses rounds 13 and 33. Counterfactuals are controlled what-if comparisons at selected checkpoints; they are not extra trained replicates.

The data-generation manifest identifies source files, allocations, class/domain counts, stream schedule and split hashes. The independent validator checks that the received payload matches the declared source and checks design criteria such as label and joint-distribution total variation and pair/cluster relationships. Per-run validation receipt is the evidence for pass/fail; `specification.json` stores the intended task-round and domain schedule. The 22 records in the job register include these exact receipts/specifications, not just this high-level summary.

The generated CIFAR-100 stream contains source training/validation/test partitions and a public probe. For five-client receipts, the captured split accounting is 49,600 train+validation source examples, 10,000 held-out test examples, 400 public-probe examples and 60,000 total verified source examples; within the 49,600, train/validation allocation is further recorded in `validation_receipt.json`. Probes used for common representation or signal construction are public analytical inputs; held-out test is not used for selection. Use each ten-client receipt rather than assuming identical per-client totals.

## Ground truth boundaries

The controlled generator produces a ground-truth allocation index and distribution tables for auditing and counterfactual analysis. These are not available to the online selector as raw private per-client examples or future distributions. Online selection is based on the report protocol and only uses legal delivered observations. Ground truth is an evaluator/auditor reference. Missing/incompatible evidence remains unknown; it is not filled in from the ground-truth tables.

## Artifacts to inspect for any data-backed claim

For each `<setting>-seed<seed>-generate` and matching `-validate` output, see `manifest.json.gz`, `ground_truth/specification.json`, `ground_truth/dataset_manifest.json.gz`, `ground_truth/distributions.npz` exclusion receipt, `ground_truth/allocation_index.npz` exclusion receipt, and `validation_receipt.json`. Checksums and source/stored byte counts appear in the snapshot artifact manifest and row-level completed-job register.
