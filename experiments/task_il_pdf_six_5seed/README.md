# Six Task-IL studies with five random seeds

This directory records five-seed replications of the six experiment sections selected from `Anurag_Basistha_2024092.pdf`. Each entry in the ledger is one fixed experimental configuration; each configuration is executed once with each seed in `seed_manifest.json`. The same five seeds are paired across configurations so differences between settings can be compared under the same randomization values.

## Study coverage

The selected sections map to the repository's Task-IL experiment families as follows:

| PDF section | Repository family | Configurations | Training runs |
|---|---:|---:|---:|
| 4.2 | E01 | 8 | 40 |
| 4.3 | E02 | 3 | 15 |
| 4.4 | E03 | 6 | 30 |
| 4.5 | E05 | 8 | 40 |
| 4.6 | E07 | 6 | 30 |
| 4.7 | E10 | 3 | 15 |
| **Total** | **6 families** | **34** | **170** |

E10-02 repeats the width-five condition listed in E05-05. Both ledger entries are retained because the repository's experiment specification enumerates both; they are treated as two labeled entries, not as independent conditions or extra statistical replications.

## Random seeds

The five unique seeds were sampled uniformly without replacement from the integer range 10,000–99,999 using Python's operating-system-backed `SystemRandom`. The exact values and selection method are preserved in `seed_manifest.json`. Seeds control the experiment's documented random processes, including class/task construction, data allocation and reservation, client participation, model initialization, minibatch ordering, and replay sampling wherever the implementation uses the training seed. Parameters, budgets, curricula, and evaluation split otherwise remain as specified by the original configurations.

## Ledger and execution

- `job_ledger.jsonl` is the portable campaign ledger: 170 training entries plus the dataset-generation and validation dependencies referenced by those entries.
- `runtime/<host>/job_ledger.jsonl` resolves each host's executable subset and absolute paths. The H100 entries are dynamically admitted to either H100 GPU according to measured free VRAM.
- `runtime/<host>/live_state.json` records per-host job state, attempts, progress, memory estimates, and verification evidence during execution.
- Each accepted output receives a `verification_receipt.json` after a final pass through the repository's result validator; the receipt also records checksums for the run artifacts.
- The source revision used by the remote checkouts is `856e82d24ee838485af4e2819113b30468d6ccb2`; the local checkout differs only in later archival documentation, not Task-IL implementation files.
- Each run has a unique experiment-and-seed output directory. Failed attempts remain in the attempt log tree; they do not replace a successful run's artifacts.

The campaign uses the original CIFAR-100 Task-IL implementation, model, replay, schedules, and metrics. It does not add or change the scientific method. A result is accepted only after the existing campaign validator confirms its configuration, schedule, data manifest, completed rounds, metrics, communication accounting, provenance, and terminal model artifact. Model checkpoints remain on the execution hosts; they are not included in the local metric archive.

## Large aggregate CSV storage

The two aggregate CSVs that exceed GitHub's regular Git per-file limit are stored losslessly as gzip files: `aggregate/observations_by_seed.csv.gz` and `aggregate/metric_averages.csv.gz`. `aggregate/GZIP_MANIFEST.json` records the source and archive SHA-256 values and byte counts. Reconstruct either original CSV from this directory with:

```sh
gzip -dk aggregate/observations_by_seed.csv.gz
gzip -dk aggregate/metric_averages.csv.gz
```

## Results and aggregation

After completion, verified run artifacts are organized as `results/<experiment-id>/<seed>/`. Per-seed files remain individually available. `aggregate_results.py` checks the expected 34 configurations and five distinct seeds per configuration, then writes:

- one per-seed table for each source of measurements;
- a long-form `metric_averages.csv` with the mean, sample standard deviation, minimum, maximum, and number of contributing seeds for every numeric field at its matching round/task/client/event scope;
- per-class measurements aligned by CIFAR-100 class ID, round, and task rather than by position in a seed-specific task label list;
- `missing_runs.csv` if `--allow-incomplete` is explicitly requested.

Means are descriptive summaries of five runs. The paired seed values are retained so uncertainty and individual-run variation remain inspectable. The duplicate E10-02/E05-05 entries must not be counted as independent evidence when making claims across distinct settings.
