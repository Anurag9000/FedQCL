# Continuous Multi-Host Campaign Goal

**Mode:** Activated by the user on 2026-12-21; preflight and remote-only coordination are in progress.
**Execution boundary:** Do not run experiments, generate data, smoke-test, train, or analyze results on Kakarot or B550. Those machines are control/coordination only. Experiment work belongs on the authorized GPU servers.
**Campaign plan:** [Multi-Host Incremental Campaign Goal Ledger](MULTI_HOST_INCREMENTAL_CAMPAIGN_GOAL_LEDGER.md)
**Repository:** `/home/anurag-basistha/Projects/Untapped/FedQCL_Task`, branch `main`; freeze the execution revision after the preflight corrections are committed.

## Objective

Once activated, operate the authorized FedQCL campaign continuously until every eligible run has a strictly validated terminal result and the final analysis reconciles with the run ledger, or a genuinely external blocker remains after safe authorized remedies have been attempted.

The continuous supervisor must repeatedly reconcile the complete fleet, dispatch the highest-priority unique ready work that fits, monitor all authorized hosts, recognize completions and failures, refill freed capacity, and preserve one authoritative history. A process exit is not completion. A held job is not eligible until its exact evidence gate passes. Do not stop after merely planning or launching.

This document specifies the future operating loop. **It is not itself a running program**, and creating or synchronizing it does not start the supervisor or campaign.

## Fixed campaign scope

Use the exact four-suite 84,996-row campaign and exact scientific settings in the companion goal ledger and source ledgers. This comprises 828 mandatory jobs and 84,168 conditional jobs. Preserve every job ID/configuration, seed, dependency, schedule, algorithm, input, and output contract. Execute all mandatory jobs and every conditional job whose gate passes. Record each gate rejection or unsupported condition explicitly. Never invent jobs, change the design to fit a machine, or duplicate work to occupy a device.

The required stage progression is:

1. Generate and validate the four suite datasets.
2. Complete 28 matched controls.
3. Complete 360 mandatory pilots.
4. Complete 144 diagnostics after their declared pilot dependencies.
5. Complete 288 offline analyses after their inputs validate.
6. Review all 84,168 held jobs against their exact pilot/diagnostic/control dependencies and specified thresholds.
7. Dispatch only released conditional jobs, then validate them and produce reconciled analysis.

The sequence above is a dependency/priority plan, not permission to bypass dependency checks. A job becomes ready only after every declared dependency is strictly verified.

## Fleet scope and admission policy

Monitor every authorized machine and GPU on every monitoring cycle. Use approved SSH routes through B550. Keep credentials outside logs, ledgers, source, and reports. Leave unrelated processes and users’ workloads untouched.

For GPU scheduling, **do not query or use GPU utilization**. The user’s latest instruction is to use **current free VRAM only** for GPU admission: take a fresh device reading immediately before each launch and compare it with that device’s floor. Do not subtract active reservations, estimated candidate peaks, forecast growth, or uncertainty margins, and do not block on those projected quantities. A launch is allowed only when the fresh current free VRAM is strictly above the floor; at or below the floor, stop dispatching to that GPU. Keep host RAM/disk/process limits and the V100 CPU ceiling as independent host-safety rules. Leave at least **60 seconds between every two launch attempts fleet-wide**, including CPU-only campaign jobs. After waiting, refresh the GPU reading before claiming a GPU job. Persist the last launch timestamp so coordinator restarts preserve the interval.

| Host/device | User-provided rule | Dispatch rule |
|---|---|---|
| MtechDEServer V100 | 0 GB free VRAM floor | Admit only when fresh current free VRAM is greater than zero |
| V100-server V100 | Half of CPU cores in use | Enforce a maximum of half the host’s defined CPU-core capacity in use. No V100 VRAM floor was specified; do not invent one. Resolve how CPU “in use” is counted before activation |
| L40 | 15 GB free VRAM floor | Admit only when fresh current free VRAM is greater than 15,000,000,000 bytes |
| H100 NVL GPU 0 | 15 GB free VRAM floor (user update, 2026-12-21) | Admit only when fresh current free VRAM is greater than 15,000,000,000 bytes |
| H100 NVL GPU 1 | 15 GB free VRAM floor (user update, 2026-12-21) | Apply the same current-reading rule independently to GPU 1 |
| Kakarot RTX 3050 | Experiment work prohibited by user | Never dispatch campaign runs or data/analysis jobs here |
| B550 | Experiment work prohibited by user; no NVIDIA GPU detected | Coordination/control only; never dispatch campaign runs or data/analysis jobs here |

Use the latest user-specified H100 floor of 15 GB on each H100 GPU; it supersedes the earlier 20 GB value in the attached objective. Interpret each “GB” floor as 15,000,000,000 bytes (14,306 MiB) unless the user specifies GiB. Keep thresholds in exact bytes internally and report native MiB as well. The floors are minimum-free-memory constraints, not permission to oversubscribe or induce OOM. The master directive’s host RAM, disk, process-limit, and authorized-storage checks remain hard launch prerequisites. GPU utilization remains excluded.

For V100-server, operationalize “half the CPU cores in use” as a ceiling of 20 busy logical-core equivalents on its 40 logical CPUs, measured from `/proc/stat` deltas over a 60-second window. This is separate from GPU admission; do not query GPU utilization. Refresh the CPU window before dispatch and during health checks.

Do not impose arbitrary job-count or worker caps. As soon as a device has eligible capacity, claim and launch the highest-priority unique ready job that fits. The initial full-configuration production jobs on previously unprofiled devices provide peak VRAM, duration, and artifact-size measurements. Use those measurements to pack additional distinct jobs safely. If no ready job fits a device, record the capacity/dependency reason and continue scheduling on other eligible devices.

## Required authoritative state

Maintain one durable, atomic, fleet-wide ledger. Per-checkout locks and status files are not a substitute. Every logical job has one stable logical ID and may have multiple separately identified attempts, but never more than one live attempt at a time.

For every job/attempt preserve:

- Suite, stage, logical run ID, attempt ID/number, configuration hash, seed, source revision, data manifest and shard hashes, and dependency IDs/receipts.
- State, claim/launch/progress/finish/verification times, host/account/route, GPU UUID/index, PID/session/scheduler identity, exact command, runtime fingerprint, work directory, logs, output/checkpoint locations, and expected/observed progress.
- Free VRAM at admission, peak/reservation and remaining-growth estimate, admission rationale, and host resource checks.
- Exit code, failure category and evidence, code/configuration correction, invalidated results, retry lineage, artifact checksums, strict validator outcome, and gate decision.

Use explicit states: `PENDING`, `BLOCKED_DEPENDENCY`, `READY`, `CLAIMED`, `STARTING`, `RUNNING`, `STALLED_SUSPECTED`, `INTERRUPTED`, `FAILED`, `RETRY_READY`, `NEEDS_AUDIT`, `VERIFIED_COMPLETE`, and `GATE_REJECTED`/`NOT_ELIGIBLE`. Persist state atomically before launch and after every meaningful event. After supervisor recovery, find and adopt matching live attempts before considering replacement attempts.

## Continuous operating loop

The persistent supervisor repeats this loop until the completion gate passes:

1. **Reconcile:** read the authoritative ledger and every host’s live process/session state, outputs, progress, and failure receipts. Resolve ambiguous launches before issuing another claim.
2. **Check dependencies:** mark each job blocked, ready, or conditionally ineligible from validated receipts. Preserve the prescribed global priority order among ready work.
3. **Refresh capacity:** read free VRAM by GPU UUID and host RAM/disk safety. Include pending reservations and remaining growth. Apply the V100 CPU-use rule. Do not read GPU utilization.
4. **Dispatch:** serialize all launch attempts with at least 60 seconds between them. On a GPU, read current free VRAM immediately before the claim and dispatch the next unique ready job only when that reading is strictly above the device floor; projected peak/reservation calculations do not gate this decision. Record the current reading and floor, launch persistently, then verify process identity, device binding, data load, finite state/loss, and forward progress.
5. **Refill:** when a verified terminal attempt releases capacity, release its reservation and immediately dispatch the next eligible job that fits. Give corrected retries priority over new jobs. Do not wait for a whole suite if its declared dependencies permit independent ready work, while preserving the campaign’s global priority policy.
6. **Recover:** on errors, termination, OOM, or suspected stall, confirm the attempt state, preserve evidence, diagnose the cause, make the smallest valid fix, decide affected-result validity, and create a new attempt/output location. Resume only from a verified compatible checkpoint; otherwise restart fresh and preserve the old attempt.
7. **Verify:** a successful process exit moves the job to `NEEDS_AUDIT`, not `VERIFIED_COMPLETE`. Strictly validate run identity, source/config/data, dependencies, expected round/task coverage, finite metrics, accounting, required files, checksums, and receipt. Only then mark complete.
8. **Record and repeat:** atomically persist all new facts, the next action, and the next poll time. Never silently discard failed, interrupted, stale, duplicate, or gate-rejected work.

## Polling and responsiveness

- During launches, profiling, active debugging, recovery, or dispatch decisions, inspect as often as needed. Refresh a device immediately before an admission decision; act promptly when a verified completion, failure, or capacity change occurs.
- When the fleet is healthy, every eligible device is filled to its applicable floor, there is no active corrective/dispatch work, and monitoring is the only task, poll **every five minutes across every authorized host and GPU**.
- At each routine poll record a timestamp, ledger deltas, progress counters, process/session identity, free VRAM by UUID, reservations, host safety, new completions/failures, and the next action. A quiet log or lost SSH connection alone does not prove a stall or termination.
- Persist a `RUN_PROGRESS` ledger event for every active attempt. For training, include expected round/task counts and observed round-record count, last round/task, child log bytes, artifact count/bytes, child RSS, and output timestamps. For data/validation/analysis work, include expected and observed artifact counts/bytes plus log bytes. A live worker heartbeat by itself is not evidence of forward progress.
- If neither run counters, artifacts, nor logs advance for 30 minutes while the worker heartbeat and session remain live, mark `STALLED_SUSPECTED` and investigate the run phase, logs, process state, and outputs. Do not terminate or retry from that suspicion alone. Mark `RUNNING` again when actual progress resumes.
- The healthy five-minute interval is measured start-to-start across fleet polls. Subtract the duration of the previous full-fleet poll from the sleep so each host/device is refreshed every five minutes; if a cycle takes longer than five minutes, begin the next one as soon as it safely completes.
- If no job fits or prerequisites are blocked, do not repeatedly launch a non-fitting job. Record the exact run/device reason, continue work elsewhere, and recheck on the next cycle.

## Failure, retry, and unrelated-work protections

For any failure or suspected termination:

1. Confirm the process/session is terminal and no live duplicate exists.
2. Preserve logs, checkpoints, progress, partial files, command/environment, and failure evidence.
3. Diagnose the root cause rather than repeating the same attempt unchanged.
4. Repair only what is needed to restore specified behavior; do not alter scientific settings or weaken validators.
5. Record affected runs and invalidate scientifically unreliable outputs.
6. Create a new attempt ID and output directory; recalculate memory and host requirements.
7. Give the corrected attempt first priority, then verify its startup and forward progress.

Never stop, migrate, or alter unrelated jobs. Never overwrite outputs or checkpoints. A migration is allowed only if compatible resume, provenance preservation, and a completion-time benefit are verified.

## Completion and final report

Stop the supervisor only when all mandatory jobs and all gate-released jobs have strict `VERIFIED_COMPLETE` receipts; every other conditional job has an evidence-backed gate decision; no eligible job is pending, running, failed, interrupted, retry-ready, or awaiting audit; no duplicate live attempt exists; and final counts, checksums, and analysis reconcile. Close any remaining campaign workers cleanly after their terminal state is recorded.

If an external blocker prevents completion, continue all independent eligible work and report the exact affected IDs, evidence, remedies attempted, and what remains. Do not call a partially complete campaign finished.

The final report must include intended and executed counts by suite/stage, gate outcomes, verified/running/pending/failed/retried/blocked counts, source revision, host/GPU assignments, free-VRAM/reservation evidence, host limits, measured throughput/bottlenecks without GPU-utilization data, analysis and artifact locations, checksum coverage, and unresolved blockers.

## Activation checklist — all remain closed until reviewed

- [ ] User explicitly authorizes starting execution; this document alone does not start it.
- [ ] Current-source immutable ledger and logical IDs verified; the stale `f687c9d` snapshot is rebuilt/reconciled against the current source.
- [ ] Cross-host atomic claim coordinator and persistent supervisor implemented and recovery-checked.
- [ ] Host-local path mapping is safe; all required data manifests/shard hashes and output roots are verified on assigned workers.
- [ ] Confirm Kakarot and B550 remain coordinator-only; V100’s 60-second CPU measurement and exact byte-normalized VRAM floors are recorded.
- [ ] Every environment/runtime, required test, schedule/data check, and representative smoke check required by the project has passed without counting smoke as production.
- [ ] Fresh device inventory and floor/reservation calculations support each first dispatch; host RAM/disk/storage checks pass.
- [ ] Existing dirty files, results, checkpoints, sessions, and unrelated workloads are inventoried and protected.
- [ ] Durable artifact and checkpoint retention/transfer destinations have enough verified capacity.

## Current status

The user explicitly activated execution on 2026-12-21 and clarified that no experiment run may execute on Kakarot or B550. The campaign supervisor is active on Kakarot; training runs execute on the remote GPU hosts. Its durable ledger is `/home/anurag-basistha/.local/state/fedqcl/incremental-fcl/fleet.sqlite3`. The scientific source revision is `d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0`; the currently loaded orchestration runtime is `ece8cdcdf7bbe082a2b0eec4d529484f3544e0c0`.

At the 2026-12-22 04:30 IST check, the database contained 84,996 logical jobs: 20 verified complete, 14 marked running, 794 pending, and 84,168 held on conditional evidence gates. The 14 recorded running jobs were assigned to Mtech (3), V100-server (2), and H100 (9). All nine reachable H100 attempts had current round records at 39–40 of 50 with no-progress ages below 140 seconds. Five H100 attempts that had exited with an invalid receipt were requeued under the corrected strict validator; their complete outputs passed validation and all five replacement attempts are now `VERIFIED_COMPLETE` without retraining. Four earlier V100 attempt-1 audit flags also have verified attempt-2 replacements. L40 had no active campaign attempt and its latest recorded free VRAM was 4,055 MiB, below its 15 GB floor. The latest fleet poll could not reconcile Mtech or V100 because SSH through B550 still requires Tailscale authorization; their recorded running labels are not proof of current progress.

The old coordinator slept five minutes after finishing each fleet cycle, extending the interval between host snapshots. It also recorded worker heartbeats but not actual training-round counters. Runtime commit `08213d1809152fc14bd67fe325e74e2834c32793` adds persistent `RUN_PROGRESS` events for round, task, log, and artifact counters; flags prolonged lack of real progress for investigation without terminating attempts; keeps stalled attempts in VRAM, uniqueness, and dispatch guards; measures routine polling five minutes start-to-start; and routes H100 calls through the approved `h100` alias so the persistent SSH control session is reused. Python compilation and the focused coordinator (16 tests) and ledger (16 tests) suites pass. The commit is pushed to GitHub, synced to L40 and H100, and loaded by the active Kakarot coordinator since 04:21 IST. B550, Mtech, and V100 remain unreachable pending Tailscale authorization. The run-verification correction uses the existing checked-in validator change that reads the evaluation split from the resolved config and final summary, instead of requiring it in each server-metrics row. None of these changes alter scientific configurations.

## 2026-12-22 10:00 IST — implementation fingerprint reconciliation

The current code computes Class-IL and Domain-IL implementation fingerprint
`b0e21b3bbac3ee47dc26272ed49f913447492d51d5710b874c29328212610bfb`, while
the three checked-in ledgers and their summaries recorded
`209c0def5daf17b881ff6585b07c3288a27851a2f7d21102dd049c4457bc1900`. The
individual `run_incremental_campaign.py` preflight would reject those stale
fingerprints. An offline rebuild of all four ledgers, pinned to the existing
campaign source and seeded with the existing ledgers for ID reconciliation,
confirmed 21,249 rows per suite and identical IDs, configurations, commands,
artifacts, and dependencies. Across the three affected suites, the only row
field changed by the rebuild was `implementation_sha256`; the task-only ledger
was equivalent after decompression. The durable SQLite campaign ledger and all
three Class/Domain summary fingerprints were reconciled to the current
implementation hash. A pre-change database backup is preserved under
`~/.local/state/fedqcl/incremental-fcl/implementation-fingerprint-backup-20261222T100005`.

The fleet coordinator now checks every row in each Class/Domain source ledger
against the implementation fingerprint computed from the current source before
any cycle can dispatch. Its focused regression suite passes 21 tests, and the
database/import invariants pass. Commit `f66911c2` was pushed to GitHub and
fast-forwarded on H100 and L40. Both reachable servers rebuilt their three
Class/Domain ledgers using their own checkout roots; each contains 21,249 rows
with the current fingerprint. The Kakarot coordinator restarted at 10:09:32
IST as PID 3769957 with `Restart=on-failure`. Its first full reconciliation
accepted the corrected DB and source ledgers, adopted the existing live
attempts, and recorded 18/18 advancing H100 attempts without launching,
completing, or failing a job. At 10:12:44 IST the ledger remained at 47
`VERIFIED_COMPLETE`, 23 `RUNNING`, 758 `PENDING`, and 84,168
`BLOCKED_DEPENDENCY`. L40 had 3,804 MiB free, below its 15,000,000,000-byte
floor. Both H100 candidates were denied after reserving active growth, an 8 GiB
candidate peak, the 15 GB floor, and 1 GiB uncertainty. Mtech and V100 SSH
remain blocked by the Tailscale additional authorization check; their database
`RUNNING` labels are not current host evidence.
