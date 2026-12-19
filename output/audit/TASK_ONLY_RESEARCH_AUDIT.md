# Research audit of the 8,814 TASK_ONLY jobs

The research question is whether compact evidence available before selection can reduce total two-way communication while preserving accuracy and limiting forgetting. The primary scientific comparison is against random selection at comparable cost. Full participation measures the accuracy, forgetting and bytes traded away. See the [project research question](../../docs/FEDQCL_COMMUNICATION_RESEARCH_PLAN.md#research-question).

## What is in scope

All 2,938 signal/operator pairs in the current ledger are covered under each of M1, M2 and M3. This is a new assessment of scientific priority for TASK_ONLY. The previous tick decision defines the roster. It does not determine its priority. Registry support is reported independently. This is a static audit of the design and implementation. A family-level reason is shared across jobs where the same research constraint applies. There are no measured rankings, reports, or training outcomes in this audit.

Within each task all five clients receive identical class counts and workloads, using randomly allocated distinct examples. Replay composition, example difficulty, optimization, and retained model versions can still differ. The campaign can test learning and retention under balanced client streams. Its current joint distribution reference is an unstratified class table. It cannot establish robustness to brightness drift, deliberately varied label mixtures, or other within-task shift regimes. The scheduler's data coverage regret has little discriminating power when every equal-size subset has the same current class proportions.

## Recommended first training cohort

Use one operator for each hypothesis and cross it with the three mechanisms to compare how the reference and selection objective affect the result. All 30 have a registered comparator. That is a precondition for a pilot. A short runtime diagnostic still needs to check that the intended report blocks are emitted and used.

| Pair | Question |
|---|---|
| A01 + JS | Does fixed-encoder activation coverage explain which clients can be omitted? |
| A02 + Hellinger | Does prediction disagreement on the same labelled public probes explain omission harm across seen heads? |
| A04 + Bray–Curtis | Are differences in current versus replay gradient conflict predictive of retention harm? |
| A05 + angular | Do class prototype directions capture meaningful residual differences given identical class proportions? |
| A08 + angular | Are similar current and replay gradient directions associated with interchangeable updates? |
| A09 + Bray–Curtis | Do virtual SGD effects anticipate learning or retention harm on the actual candidate updates? |
| A14 + quantile W1 | Does example difficulty, measured through ordered loss quantiles, provide useful evidence at comparable probe and communication cost? |
| A112 + Bray–Curtis | Does past-head retention measured on fixed probes explain omission harm? |
| A191 + chordal | Does task gradient subspace overlap improve on comparing a single gradient direction? |
| A243 + profile L1 | Do directed held-out loss changes after virtual task updates explain actual current and prior task costs? |

M1 scores departure from the client's last synchronized report. M2 scores departure from the bank aggregate delivered to that client. For both, availability, task identity and reference age can drive choices. M3 asks whether selected clients cover the current reports of omitted clients. A useful signal for M1 novelty can fail for M3 representation. For example, covering clients with divergent replay risks does not mean the chosen set minimizes forgetting. Comparing M1, M2 and M3 jointly changes the reference and decision rule, so a difference between mechanisms does not isolate either factor alone.

## Controls, measurements and promotion

1. Materialize matched TASK_ONLY random and oldest-first controls at k=3, plus full participation at k=5. All should share the dataset, seeds, synchronization protocol, bootstrap convention and applicable max-skip rule. The 8,814 statistical rows contain none of these control trajectories. They are recommendations outside the audited count. A03 native replay loss is another direct retention reference outside the tick ledger. A06 compares a constant current class histogram plus potentially varying replay composition. A pure current-label control should omit the replay block explicitly.
2. Start with shared validation checkpoints from the controls. Record report availability and coverage, model version, report and sync age, whether a fallback or the mandatory age rule selected the client, and how often a statistic changes the selected set. Check M1/M2 near task transitions where reports from the previous task cannot be compared. Use matched model-state probes as a separate analysis for version-sensitive signals. All of these distinguish evidence from stale models, random example variation, and scheduling safeguards.
3. At each available counterfactual checkpoint, compare the selected three-client coalition with the ten possible three-client coalitions and the full reference from the same pre-round state. Report current-task and past-task validation loss separately using the existing outcome fields. Compute how often the selector beats an age-constrained random choice and whether any improvement survives the same constraints for oldest-first. One-round results support screening and cannot establish lasting retention.
4. Promote signals that discriminate among coalitions with usable reports and then repeat the better candidates on paired partition and training seeds. Predeclare the accuracy and forgetting tolerances used against full participation before final testing. Compare at measured communication cost including probes, reports and bank delivery. A shared k controls training budget approximately. It does not guarantee equal bytes. Report final Average Accuracy, First-Task Average Accuracy, Average Forgetting, First-Task Forgetting, Lowest Class Accuracy, logical bytes and probe compute. Composite communication utility can supplement the individual metrics when the full reference is available.
5. Use the 12 diagnostic rows for targeted offline or abbreviated checks of replay composition, age, inferred label-shift false alarms and measurement reliability. Use the 30 follow-up rows only after their primary operator is informative. Three follow-up rows still lack a registry path. If an operator changes the descriptor, log that as a joint descriptor/operator sensitivity study.

## Audit outputs

- [Complete audit with reasons and mechanism conditions](task_only_research_audit_8814.csv)
- [Pilot, diagnostic and follow-up rows](task_only_research_shortlist.csv)
- [Reconciled counts and ledger hash](task_only_research_audit_summary.json)
- [Audit generator and prespecified choices](../../scripts/audit_task_only_tick_campaign.py)
