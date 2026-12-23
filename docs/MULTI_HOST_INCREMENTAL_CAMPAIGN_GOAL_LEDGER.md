# Multi-Host Incremental FCL Campaign Goal Ledger

**Status:** User activated execution on 2026-12-21. The campaign source is pinned to `d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0`. At the 2026-12-22 04:30 IST check, 20 jobs were verified complete, 14 were recorded running, 794 were pending, and 84,168 were held on evidence gates. Five H100 runs that had failed the stale validator now have verified replacement attempts that reused their complete outputs without retraining. Nine H100 jobs remain active and show round progress; Mtech's 3 and V100's 2 recorded running attempts cannot currently be reconciled because SSH through B550 requires Tailscale authorization. Four older V100 attempt-1 audit flags also have verified attempt-2 replacements. The persistent coordinator is active. See the live SQLite ledger for current counts.
**Execution boundary:** No experiment, data-generation, smoke, training, or analysis jobs may run on Kakarot or B550; those hosts are control/coordination only.
**Runtime revision observed:** repository `main`, runtime `08213d1809152fc14bd67fe325e74e2834c32793` loaded by the active Kakarot coordinator since 04:21 IST. Progress-counter, stalled-reservation, live-attempt uniqueness, audit-state, start-to-start polling, and persistent H100 SSH alias changes are pushed to GitHub and synced to L40 and H100. They pass the focused coordinator (16 tests) and ledger (16 tests) suites. B550, Mtech, and V100 remain inaccessible pending Tailscale authorization. The campaign source revision remains `d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0`.
**Live inventory snapshot:** 2026-12-22 04:30 Asia/Kolkata. Nine H100 attempts had round counters at 39–40/50, with five additional H100 outputs strictly verified by replacement attempts. Mtech/V100 progress is unverified due to the SSH authorization blocker; do not treat their ledger `RUNNING` state as current host progress. L40 was below its 15 GB free-VRAM floor. Refresh every host and GPU before each admission decision.

## Current execution evidence — 2026-12-24 02:22 IST

- The local coordinator process (PID 566567) was live and writing the ledger at 02:22 IST. At its latest recorded cycle, the 84,996 jobs were: 299 `VERIFIED_COMPLETE`, 85 `RUNNING`, 439 `PENDING`, 5 `RETRY_READY`, and 84,168 `BLOCKED_DEPENDENCY`.
- Fresh H100 GPU 1 telemetry reported 2,196 MiB free, below the user's 10 GB floor. Do not launch there until a fresh reading meets the floor. Thirty-six GPU 1 compute PIDs exactly matched the 36 ledger-running attempts assigned to that device. H100 GPU 0 was not queried or managed.
- A read-only H100 GPU 1 CPU process check found 36 workers with 131 threads each (4,716 threads across 64 logical CPU cores). Sampled current round records took 10,802–26,478 seconds; the workers were alive and CPU-active. This is severe oversubscription and a credible throughput cause, not proof that every long round is a hang. A worker-only thread cap was added locally and its 18 focused worker tests pass; it has not yet been deployed, and it cannot affect already-running processes.
- Mtech and V100 still fail SSH with Tailscale's additional-auth check. Their 9 and 6 `RUNNING` ledger attempts remain unverified against live hosts; do not duplicate them. L40 remains excluded from launches; a read-only connection timed out. No launch was made on Kakarot or B550.
- The H100 GPU 1 artifact transfer was active at 39,016,185,329 bytes (58%). Of 1,316 manifest artifacts, 945 local files totaling 38,772,787,910 bytes matched their SHA-256 entries, with zero mismatches; 371 paths were still absent. Progress and verification are recorded in the state sidecar under `/home/anurag-basistha/.local/state/fedqcl/incremental-fcl/`.

This is the campaign goal ledger and operating plan for the four-suite signal/operator/mechanism campaign. Its purpose is to keep the scientific run set fixed while coordinating work safely across the authorized fleet. It records goals, dependencies, host placement rules, stop conditions, evidence, and current pre-launch blockers. The global JSONL campaign ledger remains the source of exact job IDs and priority order; this document is the source of the operational plan and completion criteria.

## 1. Mission and completion condition

Execute every eligible job in the checked-in campaign, using the same settings, seeds, data, schedules, algorithms, and output contract. Coordinate unique jobs across all authorized machines; fill each eligible device only while its measured free-VRAM floor and other hard host constraints remain satisfied. Monitor progress and failures, repair real defects without changing scientific meaning, prioritize corrected retries, verify every terminal artifact, and produce reconciled analysis.

The campaign is complete only when:

1. The exact intended job set and dependency graph have been regenerated or verified at the pinned source revision.
2. Every released job and every conditionally released job whose gate passes has a durable attempt record and strict validation receipt.
3. Every held job whose gate does not pass is recorded as gate-rejected or not eligible, with its supporting evidence. It is not silently counted as completed.
4. No intended eligible job remains pending, running, failed, interrupted, retry-ready, or awaiting audit.
5. Run-level outputs, checksums, stage totals, and final analysis reconcile to the authoritative ledger.

This is a **84,996-row candidate ledger**, not a promise that all 84,996 rows will execute. Held rows are conditional on their declared evidence gates. No missing jobs may be invented to fill capacity, and no eligible unique jobs may be omitted for convenience.

## 2. Scientific invariants

Do not change these while scheduling or repairing infrastructure:

- Four matched suites: Task-IL, Class-IL, Permuted-CIFAR-100 Domain-IL, and Rotated-CIFAR-100 Domain-IL.
- CIFAR-100 and ResNet-18; ten clients; five sequential tasks; 50 communication rounds; seed 42; SGD at 0.005; five local epochs; batch size 13; 500-example private replay memory per client; uniform replay; sample-weighted complete-state FedAvg.
- Task-IL retains the documented task heads. Class-IL uses one growing shared 20-to-100 classifier with no task ID at inference. Both Domain-IL streams use one 100-class classifier with no domain ID; the specified task-fixed spatial permutations or rotations remain unchanged.
- Each suite retains the specified client heterogeneity and data construction, its generated manifest and shard hashes, and the configured k values 3, 5, and 7.
- Matched controls remain random and oldest-first at each partial k and full participation at k=10. M1, M2, and M3 are separate mechanisms and keep their ledger-defined signals and comparison operators.
- Do not use test results to select or release methods. Use the declared validation evidence and holdout protocol.

The full protocol description and gate definitions are in [INCREMENTAL_FCL_PROTOCOLS.md](INCREMENTAL_FCL_PROTOCOLS.md). The fleet operating guidance is in [FEDQCL_GPU_CAMPAIGN_RUNBOOK.md](FEDQCL_GPU_CAMPAIGN_RUNBOOK.md).

## 3. Exact campaign inventory

There are four suites with 21,249 rows each. The current global priority ledger contains 84,996 rows in total.

| Stage | Rows total | Per suite | Kind | Release meaning |
|---|---:|---:|---|---|
| Data | 8 | 2 | 4 generate + 4 validate | Mandatory input preparation; each validation depends on its matching generation job |
| Controls | 28 | 7 | Training | Mandatory: random and oldest-first at k=3, 5, and 7; full participation at k=10, per suite |
| Pilot | 360 | 90 | Training | Mandatory; each depends on same-context random, oldest-first, and full controls |
| Diagnostic | 144 | 36 | Training | Mandatory measurement jobs; each suite’s diagnostic cohort depends on that suite’s 90 pilots |
| Offline-only | 288 | 72 | Analysis | Mandatory offline replay; depends on diagnostic evidence and the matching random control |
| Follow-up | 360 | 90 | Training | Conditional on the same-signal pilot and all matched controls |
| Defer-operator | 4,680 | 1,170 | Training | Conditional on the same-signal pilot or diagnostic and all matched controls |
| Defer-signal | 79,128 | 19,782 | Training | Conditional on both specified evidence pilots and all matched controls |
| **Total** | **84,996** | **21,249** | **84,700 training, 288 analysis, 8 data** | **828 mandatory rows; 84,168 conditional rows** |

### Required execution order

1. **Data:** generate and strictly validate the four immutable suite bundles. Do not overwrite a pre-existing manifest or shard.
2. **Controls:** run the 28 matched controls.
3. **Pilots:** run the 360 mandatory pilots after their exact controls validate.
4. **Diagnostics:** run all 144 diagnostics after their suite’s pilot dependencies validate. Diagnostic success means valid completed evidence; it does not require an efficacy win.
5. **Offline replay:** run 288 analysis jobs when their declared inputs validate. These analyses replay reports and do not establish the training performance of a newly proposed selector.
6. **Gate review:** evaluate every held job against the exact dependency IDs, artifact receipts, configuration/context matches, finite validation metrics, byte accounting, and prescribed endpoint threshold.
7. **Conditional execution:** execute only jobs whose full gate passes. For a deferred signal, both evidence pilots must pass. A rejected or unsupported gate remains recorded as not eligible, not as a failed training run.
8. **Final analysis:** aggregate only verified outputs and reconcile every result to the immutable job and attempt records.

### Gate thresholds

- Pilot results must be completed, artifact-valid, dependency-digest matched, and contain finite validation metrics and positive measured communication bytes.
- Against **each** matched random and oldest-first control, the designated endpoint must gain at least **0.50 percentage points**, while the other accuracy/forgetting metric may lose at most **0.25 percentage points**.
- For an “either” gate, one common endpoint must clear the gain threshold against both partial controls.
- Pilot logical bytes must be strictly lower than matched full participation.
- The pilot must have a recorded post-bootstrap comparison: a positive score for M1/M2 or a recorded omitted-client distance for M3.
- Diagnostic alternatives use completion and observable evidence, including a legitimate zero. They do not need to beat a control on efficacy.
- Each dependency’s own verified receipt and artifact digest must match. A passing job with a stale, missing, mismatched, or invalid dependency does not release its child.

## 4. Authoritative ledger and coordination requirements

### Current state

- `experiments/incremental_campaign_global_priority.jsonl` is the exact 84,996-row priority/dependency plan. It is not a live fleet execution ledger.
- `experiments/incremental_campaign_released.jsonl` lists the 828 currently mandatory full job specifications. It is not a live status ledger.
- The per-checkout `run_campaign.py` status JSON and file lock are local to that checkout. Separate local locks on multiple hosts do **not** prevent duplicate cross-host claims.
- Historical note: older checked-in campaign rows carried `f687c9d`, while an earlier checkout was `b3d78da`. The current local suite and global ledgers identify campaign source `d0f55b6`; final database-to-ledger and host-normalized digest checks remain required before dispatch.
- The four source ledgers and their expected paths contain Kakarot absolute roots. Server home directories differ. The expected campaign data manifests and current campaign result roots were absent in the inspected checkouts. A direct remote invocation cannot be assumed to resolve Kakarot’s absolute paths.

### Required coordination implementation before any dispatch

1. Create one durable, atomic fleet ledger or claim service with unique logical run IDs and unique attempt IDs. A coordinator must be selected only after its persistence, route, storage, and restart behavior are verified. B550 is a candidate control-plane host, not yet a verified durable scheduler.
2. Make host path mapping explicit. Keep logical IDs and configuration hashes independent of host-local absolute paths. Map data, output, checkpoint, and log roots per host; keep each attempt’s output unique and never overwrite an earlier attempt.
3. Ensure one live attempt maximum per logical job across all hosts. Atomically claim the job and reserve device memory before launching. Reconcile an ambiguous start against PID/session, device, logs, and outputs before retrying.
4. Record enough evidence for recovery: source/config/data hashes, dependency receipts, host/account/route, GPU UUID, command and environment fingerprint, run/attempt IDs, paths, PID/session, claim/start/progress/finish/verification times, expected and observed counters, VRAM reservation/peak, exit and failure details, retry lineage, artifact hashes, and validator result.
5. Use a persistent host supervisor or scheduler so SSH loss does not kill work or lose state. The supervisor must resume reconciliation after coordinator restart without duplicating live work.
6. Preserve the user’s existing uncommitted files and unrelated artifacts on every checkout. Do not clean or overwrite them as a preparation shortcut.

### Verified cross-host dataset reuse

Suite placement records the original dependency and dataset host; it does not
by itself reserve every job in that suite to that machine. A second execution
host may claim a unique, ready job only after the complete generated dataset
bundle has been copied from the primary host, its manifest and validation
receipt match, and the full source and destination file trees have matching
relative paths, sizes, and SHA-256 hashes. The authoritative fleet ledger stores
an immutable per-suite/per-host attestation, and each launch records that
attestation in its attempt environment. Missing or changed attestations reject
claims. This permits safe capacity sharing while keeping the scientific job,
seed, dependencies, data identity, and global one-live-attempt rule unchanged.
Because device models may differ, retain host and GPU identity in every result
and call out hardware differences in analyses that compare runs across hosts.

**Dispatch gate:** no production run may start until cross-host claims are demonstrably exclusive, current source/data paths resolve, the ledger provenance matches, and per-attempt outputs are isolated.

## 5. Host and free-VRAM policy

GPU admission uses **free VRAM and pending reservations**, not GPU utilization. Before every launch, calculate whether the candidate’s measured or justified peak plus remaining growth of active campaign jobs can fit while retaining the applicable floor. Do not double-count memory already reflected in the device’s current free-VRAM reading. Refresh after launches and reconcile reservations as device allocation appears.

| Device/host | User-specified admission rule | Latest observed free VRAM (2026-12-21 21:24 Asia/Kolkata) | Current interpretation/action |
|---|---|---:|---|
| MtechDEServer V100 | Keep at least **0 GB** free | 32,497 MiB | A candidate may use capacity only if projected free remains nonnegative and no OOM is expected from its peak/reservation |
| V100-server V100 | “Half CPU cores being used” | 21,178 MiB | Separate CPU ceiling: at most 20 busy logical-core equivalents on its 40 logical CPUs, measured by `/proc/stat` deltas over 60 seconds. No V100 free-VRAM floor was specified |
| L40 | Keep at least **15 GB** free | 7,404 MiB | Below floor; no new job can be admitted until a fresh reading and reservation calculation meet the floor |
| H100 NVL GPU 0 | Keep at least **15 GB** free (latest user instruction, 2026-12-21) | 94,739 MiB | Candidate capacity is bounded by measured free VRAM less 15,000,000,000 bytes (14,306 MiB) and active/reserved growth; preserve the unrelated process |
| H100 NVL GPU 1 | Keep at least **15 GB** free (latest user instruction, 2026-12-21) | 95,312 MiB | Same floor, independently applied to GPU 1 |
| Kakarot RTX 3050 | Experiment work prohibited by user | 5,721 MiB | Never admit campaign GPU, data, training, or analysis jobs |
| B550 | Experiment work prohibited by user; no NVIDIA GPU detected | N/A | Control/coordination only; never admit campaign jobs |

### Authorized fleet routes

Use the existing SSH aliases/routes; keep authentication material only in the approved local credential mechanism. Kakarot is local. B550 is reached from Kakarot and is the gateway for the remote GPU machines. Mtech, V100-server, and L40 use their existing aliases through B550. H100 is reached through B550 using its configured host route. Do not place passwords or private keys in this document, a command log, a ledger, or a shared artifact. Server checkouts were found at `$HOME/Projects/FedQCL_Task`, branch `main`; Kakarot is the repository/source checkout.

The latest user instruction sets **15 GB free on each H100 GPU**, superseding the earlier 20 GB value in the attached objective. Interpret GB as decimal for the conservative 15,000,000,000-byte threshold. The current 1-second V100 sample is provisional; record a 60-second CPU measurement before a launch decision. Do not use GPU utilization. Floors are hard admission limits, not targets that authorize oversubscription. A 0 GB floor still requires peak-memory accounting to avoid OOM.

The master directive also requires host RAM, disk, process-limit, and authorized-storage safety checks as independent hard prerequisites. This does not introduce GPU-utilization scheduling. Preserve all unrelated workloads and do not terminate them to create capacity.

**Current-only admission and launch spacing (user instruction, 2026-12-22):** GPU admission is based strictly on a fresh current free-VRAM reading compared with the device floor. Do not include candidate peak, active reservations, estimated growth, or a safety margin in that admission decision. Stop dispatching when current free VRAM is at or below the floor; dispatch is allowed only when it is above. Host RAM/disk and the V100 CPU ceiling remain separate host constraints. Leave at least 60 seconds between every fleet launch attempt, including CPU-only campaign jobs; persist the latest accepted launch time across supervisor restarts and refresh GPU memory after the wait. Rotate the device scan after each successful launch so eligible GPUs, including both H100 GPUs, receive dispatch opportunities before one GPU is drained to its floor. The coordinator records `current_free_floor` in the attempt evidence and sets projected peak/reservation fields to zero for these new attempts. Historical attempts keep their original evidence.

## 6. Preliminary placement strategy

Do not allocate equal job quotas or bind a complete suite to a host. After the dispatch gate clears:

1. Keep one shared priority queue. A worker on any eligible device claims the highest-priority dependency-ready job that fits that device’s current free VRAM floor and host constraints.
2. Preserve the stage and global priority ordering. Within a stage, distribute across suites and methods by the checked-in global order. Completion order may differ; claims may not.
3. For GPU inventory and dispatch, query only each device's current free-VRAM value; do not query total/used memory, GPU utilization, or per-process GPU memory. Use the fresh free-VRAM value and device floor for GPU admission; historical profiles and active VRAM reservations must not gate launches. Keep admitting distinct ready jobs while current free VRAM is strictly above the device floor; there is no fixed worker cap.
4. Re-evaluate all devices after a verified completion or changed capacity. Put corrected retries ahead of new work, then refill freed capacity with the next eligible unique job.
5. Kakarot and B550 are coordinator/control-only. Do not run campaign data generation, validation, smoke, training, or analysis jobs on either host.
6. Do not promise a runtime or throughput estimate before representative full jobs provide actual duration, peak-memory, and artifact-size measurements.

The previous snapshot suggests H100 GPU 0 is the first GPU candidate after the coordination/path gate; H100 GPU 1 and other GPUs must be judged independently against their current floors. L40 was below its floor at the recorded snapshot. These are planning observations, not launch assignments; all readings must be refreshed at dispatch time.

## 7. Monitoring, progress, and recovery rules

### Polling cadence

- While actively dispatching, profiling, debugging, recovering, or reconciling a completion, poll or inspect as often as needed for that action. Refresh a device immediately before making an admission decision.
- Once the whole eligible fleet is filled to its memory floors, runs are healthy, no failures or active fixes exist, and monitoring is the only work, poll every **five minutes** across **all** authorized hosts and GPUs, not only currently busy devices.
- Every poll records a timestamp, per-host job counts/states, expected-versus-observed progress, GPU UUID and free VRAM, pending reservation totals, host RAM/disk safety, process/session state, new failures/completions, and next action. Do not use GPU utilization.
- On a completion, reconcile and validate its artifacts before marking it complete; release its reservation and promptly dispatch the next ready unique job that fits. If no job fits or all remaining jobs are dependency-blocked, record why and keep monitoring.

### Job states

Use explicit states: `PENDING`, `BLOCKED_DEPENDENCY`, `READY`, `CLAIMED`, `STARTING`, `RUNNING`, `STALLED_SUSPECTED`, `INTERRUPTED`, `FAILED`, `RETRY_READY`, `NEEDS_AUDIT`, `VERIFIED_COMPLETE`, and a distinct gate result such as `GATE_REJECTED` or `NOT_ELIGIBLE`. Do not use `completed` as a synonym for a zero process exit code.

### Failure/retry sequence

1. Confirm the attempt actually stopped or reached terminal state. A lost SSH session or quiet log is not enough.
2. Preserve the attempt’s logs, partial artifacts, progress, and checkpoint. Do not overwrite it.
3. Reproduce/classify the failure and locate the root cause. Check dependencies, path/data hashes, device binding, run command/environment, output capacity, progress counters, and stage-specific failure.
4. Make the smallest valid correction that preserves the scientific configuration. Add/adjust a focused regression check where appropriate and run required project checks before resuming production.
5. Decide which results are invalidated and record evidence. Do not weaken validators or fabricate receipts.
6. Create a new attempt ID and output directory; use resume only from a verified compatible checkpoint.
7. Prioritize the corrected retry, remeasure/reserve memory, confirm no duplicate live attempt, then verify startup and forward progress.

“Immediately” means act promptly after evidence and diagnosis; it never means blindly relaunching while an attempt may still be live or repeating an identical failure without a correction.

## 8. Artifact validation and analysis goals

For each accepted run, validate the exact logical ID, source/configuration hashes, seed, suite, data manifest and split, dependency receipts, complete expected 50-round coverage where applicable, finite required validation metrics, communication/accounting, logs, terminal status, and every required artifact/checksum. Validate held-out test outputs only as specified by the project and only after the run’s training/evaluation contract completes. Store a durable verification receipt in the authoritative ledger.

After execution, report counts by suite and stage, gate-passed/rejected counts, attempts/retries/failures, and artifact verification coverage. For every requested comparable metric report n, mean, sample standard deviation, minimum, and maximum, retaining individual observations and task/round/class/client coordinates. Reconcile all aggregates from verified run-level artifacts. Keep scientific outcomes separate from implementation/runtime evidence.

## 9. Pre-launch goal checklist

| ID | Goal | Evidence required to mark complete | Current status |
|---|---|---|---|
| G01 | Pin intended source and immutable run set | Current-source ledger hashes, 84,996 unique rows, stable logical IDs, preserved configs/dependencies | **In progress:** rows now identify `d0f55b6`; exact DB-to-ledger and fleet digest verification remains |
| G02 | Establish path-portable execution | Host-resolved data/output/log roots; exact manifest and shard identity on each worker | **Open:** Kakarot absolute paths; expected bundles absent on inspected hosts |
| G03 | Establish single fleet-wide claim authority | Atomic claims, per-attempt IDs, coordinator recovery and duplicate exclusion demonstrated | **Open:** current locks/status files are per checkout |
| G04 | Preserve and inventory every checkout and workload | Dirty paths/outputs/processes recorded; unrelated work retained | **In progress:** inventory exists; Mtech, L40, H100, and Kakarot have dirty paths to preserve |
| G05 | Resolve device policy | Fresh GPU UUID/memory snapshot; V100 CPU rule and all remote floors recorded | **In progress:** H100 floor updated to 15 GB per GPU; V100 needs a fresh 60-second CPU measurement; L40 is below its floor |
| G06 | Verify runtime and storage capacity | Exact package/runtime versions; required tests; safe output-space plan from artifact sizing | **Open:** not established for all hosts; V100 disk was 98% used in snapshot |
| G07 | Generate and verify four datasets | Eight data jobs complete, manifests and all shard checksums validate | **Not started:** no campaign manifests found |
| G08 | Complete controls and pilots | 28 controls and 360 pilots strictly verified | **Not started** |
| G09 | Complete diagnostics and offline analyses | 144 diagnostics and 288 offline jobs strictly verified | **Not started** |
| G10 | Apply all held-job gates | 84,168 decisions recorded with dependency/metric/checksum evidence | **Not started** |
| G11 | Execute all eligible held jobs | Each passing gate has a verified run; non-passing gates remain explicitly not eligible | **Not started** |
| G12 | Reconcile final results | Counts, individual records, aggregates, checksums, and analysis all reconcile | **Not started** |

## 10. Initial audit record

Historical read-only inventory at 2026-12-21 17:45 Asia/Kolkata found no matching live FedQCL campaign process/session, no campaign status JSON, and no expected four suite data manifests on Kakarot, B550, Mtech, V100, L40, or H100. Expected campaign output roots were absent on the checked server checkouts. This is superseded for resource and process state by the 21:07 update below; it remains historical evidence only.

| Machine | Repo revision / dirty paths | GPU UUID and free VRAM; observed compute allocations | Available RAM | Available disk |
|---|---|---|---:|---:|
| Kakarot | `b3d78da` / 19 | RTX 3050 `GPU-afd673d9-2d18-0fe5-f8f6-e506b7bae080`: 5,721 MiB; no compute process returned by query; floor not supplied | 8.7 GB | 534.7 GB |
| B550 | `b3d78da` / 0 | No `nvidia-smi` device | 30.1 GB | 174.1 GB |
| Mtech | `b3d78da` / 20 | V100 `GPU-4a3a716d-814a-aa0c-a7ae-9d05bc707ac9`: 32,497 MiB; no compute process returned by query | 41.2 GB | 806.4 GB (93% filesystem used) |
| V100-server | `b3d78da` / 0 | V100 `GPU-caa08ca6-bf93-0643-1e43-236d1b7eaaf9`: 21,178 MiB; unrelated processes at 10,900 MiB and 410 MiB | 80.9 GB | 90.6 GB (98% filesystem used) |
| L40 / `iiitd` | `b3d78da` / 42 | L40 `GPU-3140fe39-ae53-5b09-cf69-c14d95dc252a`: 10,318 MiB, below floor; unrelated processes at 28,742 MiB, 2,614 MiB, and 3,802 MiB | 50.1 GB | 5.1 TB |
| H100 / `gpu2` | `b3d78da` / 1 | GPU 0 `GPU-cd9f5077-eca6-1005-ba3f-70c270c88cfa`: 94,739 MiB, unrelated 564 MiB; GPU 1 `GPU-82a9af1f-2357-f050-8166-0dc1869e3cc9`: 35,555 MiB, unrelated 59,748 MiB | 519.2 GB | 7.2 TB |

Host RAM was also read as a hard host-safety check. Exact environment versions, persistent supervisor behavior, full storage forecast, and V100 CPU-use interpretation remain to be recorded before production. Do not overwrite dirty paths or interrupt unrelated processes during these steps.

## 11. Execution boundary and latest audit update

Execution has been activated, but no experiment run was launched during the read-only re-audit. Kakarot and B550 remain prohibited experiment hosts. The current-source rebuild of all four ledgers was tested in temporary storage: 21,249 rows per suite, 84,996 total; logical IDs, canonical scientific configs, and dependency identities match the checked-in ledger. The checked-in `source_commit` is still stale (`f687c9d`) and must not be used for launch.

Fresh checks at 2026-12-21 21:24 Asia/Kolkata found no matching campaign process on any checked machine. The exact read-only inventory was:

| Machine | Checkout revision / dirty entries | Free GPU memory | Available RAM / disk | Other live state |
|---|---|---:|---|---|
| Kakarot | `c34d1b9` / 27 (preserve all) | RTX 3050: 5,721 MiB | 10 GiB / 498 GiB | No matching campaign process |
| B550 | `c34d1b9` / 0 | No GPU | 28 GiB / 163 GiB | No matching campaign process; unrelated tmux sessions preserved |
| Mtech | `c34d1b9` / 20 (preserve all) | V100: 32,497 MiB | 38 GiB / 752 GiB | No matching campaign process; unrelated tmux session preserved |
| V100-server | `c34d1b9` / 0 | V100: 21,178 MiB | 75 GiB / 85 GiB | No matching campaign process or tmux session |
| L40 / `iiitd` | `a0939e8` / 0 | L40: 7,404 MiB | 44 GiB / 4.7 TiB | Below the 15 GB floor; unrelated GPU processes preserved |
| H100 / `gpu2` | `c34d1b9` / 1 (preserve) | GPU 0: 94,739 MiB; GPU 1: 95,312 MiB | 485 GiB / 6.6 TiB | No matching campaign process; unrelated `gmx` uses 564 MiB on GPU 0 |

The L40 account route is reachable as `agrim`; its checkout is at `/home/agrim/Projects/FedQCL_Task`. The first inventory command used the wrong home path and returned permission errors, then the correct account path was verified. L40 is not dispatchable at this snapshot because it is below its free-memory floor. The H100 and L40 unrelated GPU processes must remain untouched.

Before first dispatch, the fleet-wide claim coordinator, current host-local ledgers, compatible environments, data/output path mapping, and per-attempt artifact checks remain required. When the fleet is fully healthy and no dispatch or repair work is active, poll all authorized hosts and GPUs every five minutes.

## 12. Historical coordinator engineering and host inventory — 2026-12-21

The current local control ledger at `/home/anurag-basistha/.local/state/fedqcl/incremental-fcl/fleet.sqlite3` contains 84,996 logical rows, with 828 released rows in `PENDING`, 84,168 conditional rows in `BLOCKED_DEPENDENCY`, and zero attempts. The released count includes eight data jobs, 28 controls, 360 pilots, 144 diagnostics, and 288 offline analyses. Gate-held jobs are not treated as guaranteed training runs.

At 23:08 Asia/Kolkata, the local and all four remote suite ledgers had exactly 21,249 rows per suite. Their complete normalized row digests matched across hosts, including IDs, semantic configuration, dependencies, commands, and artifacts; only host checkout roots and Python executable paths were normalized. The 84,996-row global-priority signature matched on all four GPU servers. All four server checkouts were at `cc77cab43d6fabbe0e7cfd2ebb8be2e0ff68d010`; no foreign Kakarot absolute paths appeared in server ledgers. Released-ledger signature verification was added afterward and must be rechecked in the next preflight.

At that time, the remote-only coordinator, host worker, and SQLite claim ledger were being added locally. They were later committed at `d0f55b6` and synced to remote GPU checkouts. The current uncommitted safeguard work is recorded below and remains a dispatch blocker until tested and deployed.

The live path inventory found all four intended generated data roots and their result roots absent on the four GPU servers. Each server already has the CIFAR-100 raw source directory and archive under `data/raw`; source inputs are present, but no suite manifest or generated shard has been created. No matching campaign worker or `fcl_` tmux session exists. Existing user work must remain untouched: Mtech has an unrelated `opf_failed56_fresh_20261213` tmux session and untracked campaign/data/dataset paths; L40 has six running TinyImageNet `main.py` processes and extensive untracked/modified prior artifacts; V100 and H100 have modified generated ledgers to preserve; H100 also has one unrelated process using about 573 MiB on GPU 0. These are not campaign attempts.

The latest free-VRAM snapshot was Mtech 32,497 MiB, V100-server 21,178 MiB, L40 4,472 MiB, H100 GPU 0 94,739 MiB, and H100 GPU 1 95,312 MiB. The L40 is below its 15 GB floor and already running unrelated work. Mtech satisfies its 0 GB floor; the V100-server has no free-VRAM floor; both H100 GPUs satisfy the 15 GB floor. V100's 60-second CPU sample measured 0.0245 busy logical-core equivalents out of 40, below the 20-core ceiling. No GPU utilization was queried. At this point the host ledgers, checkouts and runtimes are available, but the worker is not yet deployed.

Data generation and training have not begun. Kakarot and B550 remain control-only. The coordinator handles temporary host unreachability, diagnosed retry priority, and one-time gate review. Remaining pre-launch work is to finish and deploy receipt/dependency safeguards, reconcile generated ledger snapshots to the authoritative SQLite import, run required dependency-bearing tests without starting experiments, and refresh path, artifact, runtime, resource, and per-host evidence.

## 13. Current execution continuation — 2026-12-22 00:05 IST

The fleet database currently contains 84,996 logical rows: 828 `PENDING`, 84,168 `BLOCKED_DEPENDENCY`, and zero attempts. The ledger stage counts are 8 data jobs, 28 controls, 360 pilots, 144 diagnostics, 288 offline analyses, 360 follow-ups, 4,680 deferred-operator jobs, and 79,128 deferred-signal jobs. The four local suite ledgers and global/released ledgers identify campaign source `d0f55b6`.

At 00:05 IST, live L40 free VRAM was 5,978 MiB, below its 15,000,000,000-byte floor. No FedQCL campaign process or matching tmux session was present there; unrelated workloads were left untouched. A pre-dispatch test exposed that dependency verification queried a nonexistent `jobs.artifacts_json` column. The coordinator now reads checksums from the latest verified attempt, and a regression test checks the exact dependency path-to-hash map. Additional safeguards pin each remote worker to the complete claimed job-row hash after host path resolution and check expected artifact paths, command, and working directory. Twenty-nine focused coordinator, ledger, worker, and registry tests pass. These changes remain uncommitted and unsynced, so no campaign run has launched; refresh all fleet facts before dispatch.

## 14. Live execution and control-host inventory — 2026-12-22 07:42 IST

The runtime orchestration commit `ea90c3619d689aa6e870fec8f920b70b7efa38d1` is pushed to `anurag9000/main`, fast-forwarded to the reachable L40 and H100 checkouts, and loaded by the restarted Kakarot coordinator. The scientific campaign source remains pinned at `d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0`. Commit `ea90c361` fixes stale `NEEDS_AUDIT` attempt reconciliation and streams large round logs; it also allows a runtime descendant only when the source-to-runtime diff is entirely on the explicit orchestration allowlist. The focused coordinator, worker, and ledger suites passed 44 tests before this commit.

The subsequent control-inventory change is recorded below.

At the latest durable coordinator cycle, 2026-12-22 02:10:59 UTC (07:40:59 IST), the database had 84,996 logical jobs: 29 `VERIFIED_COMPLETE`, 23 `RUNNING` (H100 18, Mtech 3, V100 2), 776 `PENDING`, and 84,168 `BLOCKED_DEPENDENCY`. All 18 H100 jobs had fresh progress records, at 44–46 of 50 rounds. L40 had 4,630 MiB free, below its 15,000,000,000-byte floor. H100 admission was denied because each GPU had about 80.3 GB free, while active-growth reservations were about 57.7 GB; the projected candidate peak, 15 GB floor, and 1 GiB uncertainty margin did not fit. Mtech and V100 recorded job labels remain unverified until Tailscale access is restored.

## 15. Control inventory deployed and refreshed fleet state — 2026-12-22 07:50 IST

Commit `52aa53c2f910f9693394bc3fcd79a63c19ce0497` adds Kakarot and B550 to read-only inventory. Neither host is in the dispatch map. Inventory records host RAM/disk, matching campaign process/session state, and GPU memory/process allocations where present; the GPU query requests memory fields only and no GPU-utilization field. The B550 SSH attempt is bounded to 15 seconds with public-key-only, noninteractive authentication.

This commit was pushed to `anurag9000/main`, fast-forwarded on L40 and H100, and loaded by restarting only the Kakarot coordinator. The existing experiment workers were not restarted. Python compilation and 46 focused coordinator, worker, and ledger tests passed. Live host-snapshot records confirm Kakarot, L40, and H100 at `52aa53c2`. Kakarot inventory identifies the active coordinator, with 5,785 MiB free on the RTX 3050; this GPU remains unscheduled because no Kakarot floor is authorized and the user prohibited local experiments.

The B550 inventory returned the Tailscale additional-check message within 3.6 seconds; no B550 resource/process snapshot could be recorded. Mtech and V100 remain unreachable under the same Tailscale check; their latest host snapshots are stale and are not evidence of current progress. At 2026-12-22 02:17:16 UTC (07:47:16 IST), the coordinator had 18 fresh H100 progress records, all advancing, with last-round values from 41 to 49. No jobs launched or completed that cycle. L40 had 2,312 MiB free, below its 15,000,000,000-byte floor. H100 admission remained denied after accounting for about 79.7–80.3 GB free memory, about 57.7 GB active-growth reservations, 8 GiB candidate peak, 15 GB floors, and 1 GiB uncertainty. The ledger remained 29 verified, 23 running (18 H100, 3 Mtech, 2 V100), 776 pending, and 84,168 dependency-blocked. Mtech/V100 job status remains unverified pending restored Tailscale access.

## 16. Fingerprint correction and current execution state — 2026-12-22 10:00 IST

The Class-IL and two Domain-IL source ledgers had the stale implementation
fingerprint `209c0def5daf17b881ff6585b07c3288a27851a2f7d21102dd049c4457bc1900`;
the current builder computes
`b0e21b3bbac3ee47dc26272ed49f913447492d51d5710b874c29328212610bfb`. Rebuilding
all four ledgers in temporary storage while seeding each build with its
current rows preserved all 84,996 logical IDs. The 63,747 Class/Domain rows
changed only in `implementation_sha256`; configurations, commands, artifacts,
dependencies, and the global priority order remained unchanged. Their three
summary files and the SQLite job JSON were updated atomically, with a backup at
`~/.local/state/fedqcl/incremental-fcl/implementation-fingerprint-backup-20261222T100005`.
The coordinator now checks every Class/Domain row against the current builder
fingerprint before dispatch. Python compilation and 21 focused coordinator
tests pass; the database/import invariants pass.

For this correction, only the Kakarot supervisor was stopped. Commit
`f66911c2` was pushed to GitHub and fast-forwarded on H100 and L40; both
servers rebuilt the three affected ledgers with host-local paths and the
current fingerprint, each at 21,249 rows. The Kakarot supervisor restarted at
10:09:32 IST as PID 3769957 with `Restart=on-failure`. Its first reconciliation
accepted the corrected ledger/database invariants, adopted existing attempts,
and recorded 18/18 advancing H100 workers. At 10:12:44 IST the durable ledger
remained at 47 `VERIFIED_COMPLETE`, 23 `RUNNING`, 758 `PENDING`, and 84,168
`BLOCKED_DEPENDENCY`; there were no launches, completions, failures, or
suspected stalls. L40 had 3,804 MiB free, below its 15,000,000,000-byte floor.
H100 candidates were denied after active-growth reservations plus an 8 GiB
candidate peak, the 15 GB floor, and 1 GiB uncertainty. Mtech/V100 need
Tailscale authorization before their three and two recorded attempts can be
reconciled; their DB state is not proof of current host health. No run has
been dispatched on Kakarot or B550.
## 17. User-directed L40 withdrawal — 2026-12-23

- User instruction: no job may remain running on L40 under either `anurag` or `agrim`, and no future campaign activity or launch may target L40.
- The coordinator was stopped before L40 workers were terminated. All 11 campaign tmux sessions with the `fcl_` prefix were killed; the account process scan then found no remaining `incremental_fleet_worker.py` or campaign training processes and no `fcl_` sessions. The L40 GPU reported 40,829 MiB free after termination.
- The 11 active attempts were recorded as `INTERRUPTED`, with provenance-preserving retry diagnoses queued on non-L40 hosts. Their partial artifacts remain intact.
- Coordinator policy now excludes L40 from dispatch order, remote inventory, and reconciliation. L40 stays excluded for the rest of this campaign; Mtech, V100, and H100 continue to be coordinated.

## 18. Live campaign continuation and verified artifact transfers — 2026-12-23T21:56+00:00 UTC

This update records current evidence from the local authoritative SQLite ledger, the coordinator's last durable cycle, and terminal artifact checks. The campaign has **not** reached completion.

- The ledger contains 84,996 logical jobs: 299 `VERIFIED_COMPLETE`, 85 `RUNNING`, 439 `PENDING`, 5 `RETRY_READY`, and 84,168 `BLOCKED_DEPENDENCY`. The long-running coordinator is active as PID 981471. Its latest durable cycle recorded zero new launches, zero completions, and zero suspected stalls.
- User execution constraints remain: do not launch or manage jobs on L40; keep at least 10,000,000,000 bytes free on H100 GPU 1 before launching; do not inspect or manage H100 GPU 0 or interrupt its unrelated work. The latest H100 GPU 1 admission observation was 2,174 MiB free, below its floor, so no new H100 GPU 1 job was launched. In a separate 10-second process check at 2026-12-23 21:41 UTC, all 36 GPU 1 compute processes remained alive and advanced CPU time.
- H100 GPU 1's 78-job artifact transfer completed with rsync exit code 0. A full SHA-256 audit verified all 1,316 manifest artifacts (67,220,255,406 bytes): zero missing files, zero mismatches, and zero read errors. The manifest and receipt are in this directory.
- L40's 36 jobs completed on L40 have a verified local transfer receipt: 612 files / 3,533,289,895 bytes; a second local hash pass found zero missing files and zero mismatches. Of 11 L40-interrupted attempts, nine later attempts completed elsewhere (six on V100 and three on Mtech), but their 225 artifacts have not yet been copied to Kakarot. Their host-specific paths and expected SHA-256 digests are listed in `l40-interrupted-rerun-transfer-manifest-20261224.json` and the two NUL-delimited file lists under Kakarot's campaign state directory. The other two attempts are recorded as running on V100 and still require live reconciliation.
- Mtech and V100 reconciliation remains blocked because the B550 SSH route reports a Tailscale additional check. Their ledger attempts must not be marked complete or retried until the remote state can be reconciled.
- H100's worker script was updated atomically and SHA-256 verified at the remote path, without restarting existing workers. The deployment receipt is retained under `/home/anurag-basistha/.local/state/fedqcl/incremental-fcl/h100-worker-deployment-20261224T025940IST.json`.

Large run outputs remain in their authorized result locations; these tracked manifests and receipts preserve their provenance and retrieval/checksum details without adding oversized result files to Git.

## 19. Retry and checkpoint evidence — 2026-12-23T22:01:52+00:00

The five `RETRY_READY` jobs were inspected against their current ledger attempts. Two H100 domain runs were user-paused on GPU 0 and retain nonempty, hash-verified per-round checkpoints. Their retries must target H100 GPU 1 only and wait until its current free VRAM reaches 10,000,000,000 bytes. The worker's guarded resume path checks that a checkpoint exists, then `system/flcore/sync/engine.py` validates the saved configuration signature before restoring training state. The checkpoint evidence and matching local/remote training-code hashes are recorded in `h100-checkpoint-resume-evidence-20261224.json`. No H100 GPU 0 process was inspected, interrupted, or managed during this check.

The remaining retry-ready jobs are two Mtech CUDA OOM retries (7,000,000,000-byte current-free-VRAM floor) and one V100 CUDA OOM retry (5,000,000,000-byte floor). They remain unreconciled because the B550 Tailscale additional check blocks access.

## 20. Remaining verified-run artifact recovery — 2026-12-23T22:08+00:00 UTC

A path-level audit of the 299 currently verified jobs found their latest-attempt artifacts on Kakarot as follows: H100 GPU 1: 1,316/1,316 present and checksum-verified; L40: 612/612 present and checksum-verified; H100 GPU 0: 0/1,325 present; Mtech: 0/637 present; V100: 0/1,289 present; and host-level data/validation outputs: H100 0/4, Mtech 0/5, V100 0/2 present.

- A non-destructive H100 retrieval is active for the 79 verified GPU 0 runs and four H100 host-level data/validation jobs, totaling 1,329 artifacts. It reads only manifest-listed outputs from `VERIFIED_COMPLETE` attempts; it does not query GPU 0 telemetry or process state, launch or stop work, or modify any active run. At the latest observation it had copied 2,359,710,537 bytes (3%). Final SHA-256 verification is required after rsync completes.
- Host-specific manifests for this H100 transfer and for verified Mtech/V100 artifacts are in this directory. The Mtech manifest covers 29 jobs/642 artifacts; the V100 manifest covers 73 jobs/1,291 artifacts. These remote pulls have not started because Mtech/V100/B550 still fail the Tailscale additional check.
- All actual `.pt` model files remain out of GitHub. Only path/checksum manifests and transfer receipts are tracked.
