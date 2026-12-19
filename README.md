> **Active signal/reference matrix:** 95 signal families × three explicit reference modes = 285 selectors, plus one shared random baseline and one shared full-participation baseline: 287 screening runs. The staged compact campaign expands to 360 five-client and 22 ten-client trajectories (382 total, 438 jobs). Older counts and artifacts are historical; see [statistical audit v2](docs/STATISTICAL_AUDIT_V2.md).

> **M3 protocol migration:** New M3 runs use one client report to the server and one server-side coalition election; see [central M3 specification](docs/M3_CENTRAL_PROTOCOL.md). Historical peer-fanout artifacts retain their original source commit and byte totals. Do not combine them with new M3 runs as if they used the same protocol.

## Utility-selection follow-up (opt-in)

The archived 123-trajectory compact core campaign remains unchanged. Use `SYNC_SUITE=utility bash run_all_sync.sh --estimate-only` for the independent fresh-start and utility-selection study; see [design and limitations](docs/UTILITY_CAMPAIGN.md). No training is triggered by building the ledger.

# Active comprehensive synchronization campaign

The default ledger is **360 primary five-client runs + 22 paired ten-client scale runs (382 production trajectories, 438 jobs)**, seed 42, with three 20-round validation-only LR calibration prefixes. See [the current specification](docs/CONTROLLED_CAMPAIGN.md). Staged execution expands after calibration and screening. The exhaustive suite is opt-in (`SYNC_SUITE=exhaustive`).

# Historical pilot: eight-signal research goal

**24 training runs, 27 total jobs** on a shared controlled dynamic stream.
Five regimes recur within every task; exact researcher-only ground truth and ten
counterfactual checkpoints are required for completion. Eight independent high-priority statistical
signals crossed with client-history, server-aggregate-history, and peer-report
reference modes. M1/M2/M3 are legacy aliases. See [ledger](configs/sync/core_signal_ledger.jsonl)
and [runbook](docs/EXPERIMENT_LEDGER.md).
```bash
python scripts/build_job_ledger.py
bash run_all_sync.sh --dry-run
bash run_all_sync.sh --estimate-only
bash run_all_sync.sh --all
```

All material below describes legacy or optional studies, not this active goal.

---

# Federated Continual Learning as a Distributed Drift-Plus-Penalty Control Problem

Official code for our paper published at the **5th Conference on Lifelong Learning Agents (CoLLAs), 2026**:

> **Federated Continual Learning as a Distributed Drift-Plus-Penalty Control Problem**
> Nazreen Shah¹, Naveen Kumar Reddy Somireddy¹, Zubair Shaban¹, Bharath B. N.², Ranjitha Prasad¹
> ¹IIIT Delhi, ²IIT Dharwad

## Overview

This repository implements **FEDQCL (Federated Queue-regulated Continual Learning)**, a federated
continual learning (FCL) algorithm that casts the stability–plasticity trade-off across clients as
a **Lyapunov drift-plus-penalty (DPP) control problem**. 


## Repository structure

```
FedQCL_Task/
├── dataset.py                        # Builds per-task, per-client federated CL datasets
└── system/
    ├── main.py                       # Entry point / experiment driver
    ├── flcore/
    │   ├── clients/
    │   │   ├── clientbase.py         # Base FL client (data loading, train/test metrics)
    │   │   ├── clientavg_tl.py       # Drift-plus-penalty client (Q-weighted replay) — main method
    │   │   └── clientavg_er.py       # Experience-replay baseline client
    │   ├── servers/
    │   │   ├── serverbase.py         # Base FL server (aggregation, evaluation, logging)
    │   │   ├── serveravg.py          # FedAvg server with parallel client training
    │   │   └── helper.py             # Client/server weight comparison utilities
    │   ├── optimizers/
    │   │   └── fedoptimizer.py
    │   └── trainmodel/
    │       ├── resnet.py             # ResNet18 with per-task classification heads (ResNet18_dpp)
    │       ├── resnet_cil.py
    │       ├── custom_resnet18.py
    │       ├── models.py
    │       └── whisper.py
    └── utils/
        ├── data_utils.py             # Reads per-client/per-task .npz shards
        ├── privacy.py                # Differential privacy (Opacus)
        ├── dlg.py                    # Deep leakage from gradients evaluation
        ├── mem_utils.py              # GPU memory reporting
        └── result_utils.py           # Aggregation of results across runs
```

## Requirements

- Python 3.8+
- PyTorch, torchvision
- numpy, scikit-learn, h5py, matplotlib
- wandb
- calmsize (GPU memory reporting)
- Pillow

Install with:

```bash
pip install -r requirements.txt
```

## 1. Prepare the dataset

`dataset.py` downloads a vision dataset, splits its classes into sequential tasks, and partitions
each task's samples across clients with a Dirichlet non-IID split. Supported datasets: `CIFAR10`,
`CIFAR100`, `TinyImageNet`.

Edit the config block at the bottom of `dataset.py` (dataset name, number of clients, number of
tasks, Dirichlet `alpha`) and run:

```bash
python dataset.py
```

This writes per-task, per-client `.npz` shards plus a `config.json` per task under
`./dataset/<DATASET>_NONIID_alpha<alpha>_clients<N>_tasks<T>/task_<i>/{train,test}/<client_id>.npz`.

## 2. Run federated continual learning

The easiest way to run the method is via [run.sh](run.sh):

```bash
./run.sh cifar10          # Split-CIFAR-10:  5 tasks, V=20
./run.sh cifar100         # Split-CIFAR-100: 5 tasks, V=200
./run_cifar100_one_hidden.sh  # Same setup, one random client hidden each round
./run_cifar100_two_hidden.sh  # Same setup, two random clients hidden each round
./run_cifar100_three_hidden.sh # Same setup, three random clients hidden each round
./run.sh tinyimagenet     # Split-TinyImageNet: 10 tasks, V=220

# override any hyperparameter via env vars or extra args, e.g.:
V=50 DELTA=0 ./run.sh cifar10 -t 3   # sweep V/delta, average over 3 seeds
```

Or call `system/main.py` directly:

```bash
cd system
python main.py \
  -data ../dataset/CIFAR10_NONIID_alpha10.0_clients5_tasks5 \
  -m resnet18 -algo FedAvg \
  -tasks 5 -nb 2 -nc 5 -jr 1.0 \
  -gr 49 -lbs 13 -lr 0.005 -ls 5 \
  -V 20 -delta 1 -memory_size 500 -memory_batch_size 13
```

### Key arguments

| Flag | Meaning | Default |
|---|---|---|
| `-data` | Path to the prepared task/client dataset | `CIFAR10` |
| `-m` | Backbone (`resnet18` is the DPP-ready model) | `cnn` |
| `-algo` | Federated aggregation algorithm | `FedAvg` |
| `-tasks` | Number of sequential tasks | `10` |
| `-nb` | Number of classes per task | `10` |
| `-nc` | Total number of clients (paper uses `5`) | `20` |
| `-jr` | Fraction of clients sampled per round | `1.0` |
| `-gr` | Total global communication rounds (split evenly across tasks) | `2000` |
| `-ls` | Local epochs per round | `1` |
| `-lbs` | Local batch size | `10` |
| `-lr` | Local learning rate | `0.005` |
| `-V` | Penalty weight on the current-task loss | `1` |
| `-delta` | Target drift / slack in the queue update | `0` |
| `-memory_size` | Per-client episodic memory budget (samples, shared across seen tasks) | `10` |
| `-memory_batch_size` | Replay batch size sampled from memory per previous task | `20` |
| `-dp` | Enable differential privacy | `False` |
| `-dlg_eval` | Enable DLG (gradient leakage) evaluation | `False` |

Run `python main.py -h` for the full list of options.

Results (accuracy/loss per run) are written under the folder given by `-go`/results utilities and
averaged across `-t` repeated runs via `utils/result_utils.average_data`.


## Acknowledgements

The federated learning system code (client/server abstractions, FedAvg, privacy and DLG utilities)
builds on [PFLlib](https://github.com/TsingZ0/PFLlib) (GPL-2.0).

## Citation

```bibtex
@inproceedings{shah2026fedqcl,
  title     = {Federated Continual Learning as a Distributed Drift-Plus-Penalty Control Problem},
  author    = {Shah, Nazreen and Somireddy, Naveen Kumar Reddy and Shaban, Zubair and B. N., Bharath and Prasad, Ranjitha},
  booktitle = {5th Conference on Lifelong Learning Agents (CoLLAs)},
  year      = {2026}
}
```

## Selective synchronization research

All research jobs use plain sample-weighted FedAvg and vanilla experience replay (500 private examples/client, uniform task-balanced admission, one pooled replay batch of 13). The original launchers still use the legacy simulator and are not part of either research suite. The research path adds
own-history, server-history and peer-representative policies, controlled CIFAR-100
streams, communication accounting, global-model evaluation, and a staged campaign.

Start with [the experiment ledger and runbook](docs/EXPERIMENT_LEDGER.md)
and [the implementation traceability/status matrix](docs/IMPLEMENTATION_TRACEABILITY.md).

From the repository root:

```bash
python -m unittest discover -s tests -v
python scripts/build_job_ledger.py
bash run_all_sync.sh --dry-run
bash run_all_sync.sh --all
# Explicitly execute all core jobs (still requires GPU time):
bash run_all_sync.sh --all
python scripts/aggregate_results.py
python scripts/match_budgets.py
```

The campaign is not empirically validated yet. Run a small end-to-end smoke
test on the target environment before launching all training jobs.

The expanded campaign includes cached/combined/adaptive selectors, binary reports,
rich statistics, sparse and lossy peer variants, counterfactual continuations,
rate matching and scaling to 10/20/50 clients. The historical pilot synchronization ledger has 27 jobs (24 training configurations); separate Task-IL launchers are optional and outside this goal. The historical 3,934-job and 86-job matrices are available only through explicit `--suite extended` (launcher variables `SYNC_SUITE=extended` and `TASK_IL_SUITE=extended`). The active compact campaign automatically expands only after verified screening. The exact matrix and remaining
limitations are documented in the runbook above. Parallel execution: bash run_all_sync.sh --stage screening --resume --workers 2 --gpu-ids 0,1. Use --estimate-only to inspect the scope without training. Development uses validation;
held-out adaptive jobs use separate partition seeds. Do not use --all before
validating the full-data pilot.

## Task-IL analysis campaign (22 core runs; 48 extended entries)

The separate conventional Task-IL suite uses the same direct FedAvg and pooled vanilla experience replay backbone, explicit
client curricula and communication-only participation/outage schedules. It does
not launch the FEDQCL selective-synchronization campaign.

    bash run_all_task_il.sh --dry-run
    bash run_all_task_il.sh --stage experiment_01
    bash run_all_task_il.sh

See [the exact Task-IL specification](docs/TASK_IL_EXPERIMENT_SPEC.md) and the
[committed portable job ledger](configs/task_il/job_ledger.jsonl). Training results
are not bundled with the implementation.

## Temporal-overlap Task-IL mirror

For consecutive local class overlap (e.g. {0,1} -> {1,2}), run
`bash run_all_task_il_joint.sh --dry-run` or `bash run_all_task_il_joint.sh`.
The separate [44-entry mirror specification](docs/TASK_IL_JOINT_SPEC.md) and
[portable ledger](configs/task_il_joint/job_ledger.jsonl) exclude existing E08
interventions and reuse the width-five baseline. The temporal-overlap mirror is outside the active compact goal.

### Opt-in research expansion (ResNet-18 / CIFAR-100)

The comparison screen uses explicit signal, descriptor, reference-mode, comparison-operator, selection-policy, and methodology-variant axes. Generate it with `python scripts/build_job_ledger.py --suite comparisons`; use `--suite comparison_exhaustive` for the full runtime plan. New semantic job names spell out these axes and retain previous A/M names as aliases. The original compact and historical suites remain source-bound. See [Research expansion](docs/RESEARCH_EXPANSION.md) for details and limits.

The [26,442-run audited tick campaign](experiments/README_SIGNAL_OPERATOR_TICK_2938.md) uses the `TASK_ONLY` stream. It changes the class set at each task boundary and splits each task class across clients using independent Dirichlet draws with α = 0.1.

The distribution-shift expansion also provides the independent `--suite shift_domains` ledger (384 trajectories, including 96 control-setting trajectories) and `--stage shift-validation` synthetic calibration. See the research expansion document for limits.

Additional prespecified panels: `--suite shift_interventions` (540 trajectories), `--suite shift_budgets` (156 trajectories), and `--suite shift_alarms` (400 trajectories). All are planned ledgers, not empirical results; some controls overlap across suites. See [Research expansion](docs/RESEARCH_EXPANSION.md).

## Class-IL and Domain-IL campaigns

The repository now includes a separate matched Class-IL and Domain-IL
campaign plan, data generator, metrics, ledgers, and staged runner. See
[`docs/INCREMENTAL_FCL_PROTOCOLS.md`](docs/INCREMENTAL_FCL_PROTOCOLS.md) for
the exact protocols, data allocation, 26,442-row-per-setting candidate matrix,
runtime compatibility gate, and build/preflight/launch commands. The existing
Task-IL setup remains a distinct protocol.
