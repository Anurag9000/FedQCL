# Multi-machine GPU orchestration runbook

## 1. Operating objective

Minimize elapsed time from the first dispatch to the last verified job. Use every authorized, compatible GPU across the fleet. Run multiple distinct jobs on the same GPU whenever measured memory capacity supports them. Apply **no fixed worker caps per GPU, per host, or across the fleet**. Avoid one-job-per-GPU assumptions, fixed free-memory cutoffs, and equal job quotas across machines.

**Live VRAM is the sole GPU admission measure.** Exclude GPU utilization percentages from scheduling and health decisions. Check host RAM, writable storage, dependencies and runtime compatibility as separate launch prerequisites. Measure job progress through the work it completes. Refresh the relevant live evidence before each operational decision.

## 2. Discover capacity and reconcile existing work

- Identify authorized hosts, access routes, persistent execution facilities, supported runtimes, and writable output volumes. Discover each GPU's UUID, index, model, capacity, and current memory. Treat devices on the same host independently unless a job requires multiple GPUs.
- Inspect existing jobs, sessions, exit receipts, output directories, and checkpoints before launching. Reconcile existing attempts to the queue and resolve duplicate or ambiguous claims. Preserve unrelated workloads.
- Verify the launch manifest, dependency graph, eligible devices, runtime and input versions, and expected output contract. Resolve host-specific paths before dispatch. Keep preparation, validation, and dependency work moving alongside GPU execution when practical.
- Check host RAM and filesystem capacity at the intended working and output locations. Use isolated environments where needed and record differences that affect compatibility. Keep credentials out of commands, logs, and execution records.

## 3. Coordinate one queue across the fleet

- Maintain one durable authoritative ledger. Give each required job a stable logical ID and each execution attempt a separate ID. Maintain distinct output and log paths per attempt. Allow at most one live attempt per logical job across all machines.
- Atomically claim the job and reserve capacity before sending the launch. Serialize admission on the same GPU so concurrent dispatches cannot reserve the same free memory. Let independent devices dispatch concurrently against the shared ledger. For a multi-GPU job, reserve all its required devices together.
- Record dependencies, priority, assignment, GPU UUID, memory estimate and reservation, exact command, runtime fingerprint, output and checkpoint paths, session and process identity, launch and progress timestamps, exit receipt, failure evidence, retry history, and verification status.
- Persist state changes through pending, blocked, ready, claimed, starting, running, interrupted or failed, retry ready, awaiting verification, and verified complete. An ambiguous launch stays claimed until reconciled against process identity, session and outputs. A local lock on a single server is insufficient for cross-host claims.

Dispatch corrected retries first once their preceding attempt is confirmed terminal or safely stopped. Then prioritize prerequisites that unblock many jobs, explicit job priorities, and critical-path work. If an earlier job cannot fit on one device, try other compatible GPUs and fill available gaps with smaller ready jobs. Choose placements by observed completion throughput and remaining workload.

## 4. Admit jobs using measured VRAM

Read current device free and used memory and, where available, per-process VRAM. Use bytes for reservations. Estimate the candidate's peak on the intended device from comparable runs. Capture CUDA initialization, training, evaluation, checkpointing, and any other phase that can increase allocation. For unfamiliar workloads, observe a representative job while continuing independent dispatch elsewhere. Update profiles as new peaks appear.

```text
VRAM available for candidate =
    current device-reported free VRAM
    - expected remaining growth of work already visible on that GPU
    - pending reservation amounts not yet visible in device usage
    - margin justified by measured variation and uncovered phases

admit if candidate expected peak VRAM <= VRAM available for candidate
```

Current free VRAM already accounts for visible allocations and unrelated processes. Reconcile reservations as usage becomes visible so the same bytes are accounted for once. For example, if the previous launch uses 2 GiB now and is expected to peak at 6 GiB, account for up to 4 GiB of additional growth before fitting another job. Distinguish device usage, per-process memory, and framework allocator records. A startup snapshot alone cannot establish peak memory.

### Repeat on every eligible GPU

1. Reconcile job claims and read fresh device memory before deciding.
2. Select the highest-priority ready candidate that fits. Confirm its inputs, environment, output space, target device, and absence of another live attempt.
3. Persist the claim and reservation, launch, then confirm the process and its GPU assignment.
4. Read VRAM again for the next decision. Reconcile what the new attempt has allocated and what it may still need.
5. **Launch the next fitting job immediately.** Repeat across all eligible GPUs. Check smaller candidates when the next priority job is too large.
6. End the current admission pass only when no ready candidate fits anywhere, no ready jobs remain, or verified host or dependency blockers prevent otherwise fitting launches. Record the reason. Reopen admission on confirmed capacity, dependency, or retry changes.

An unavailable or stale reading holds only the affected device's admission decision. Keep working on other eligible devices. Host resource constraints merit evidence and a placement or recovery decision. They do not justify an arbitrary worker cap. Preserve run parameters when changing placement, timing, or concurrency.

## 5. Launch persistently and monitor

Use an authorized scheduler, persistent terminal session, or detached supervisor that survives normal SSH disconnection. Record the host and process start identity, session or scheduler ID, device, launch command, output paths, and durable exit receipt. Confirm successful initialization, correct device binding, real work progress, and expected outputs or checkpoints. Hold the reservation until the actual attempt state is known.

| Mode | Operating rule |
|---|---|
| Active admission, profiling, and recovery | Check as often as needed to verify launches, memory growth, progress, failures, and newly available capacity. Refresh live evidence immediately before an action. |
| Health confirmation | Once the last fitting job or corrected retry has started, observe about five minutes of real healthy progress. Confirm allocations and reservations and check that no further job fits. A new admission restarts the window. |
| Healthy steady state | Poll every five minutes across every authorized host and GPU, as the operator specified. Persist the current mode, last launch, last health confirmation, and next poll. |
| Confirmed events and explicit status requests | Act promptly on reported exit, failure, capacity release, or dependency completion. Refresh live status when requested. Return to active admission and health confirmation after admitting work again. |

Use process identity, work counters, evaluation progress, logs, checkpoint and output times, CPU and I/O evidence, and the expected duration of the current phase to investigate stalls. Quiet logs or a disconnected SSH session do not establish that a job has stopped. Confirm its status before replacing it. Between healthy polls, verify outputs, prepare dependencies and corrected retries, and maintain the ledger.

## 6. Debug, relaunch, and monitor again

1. Confirm failure or interruption using process, session, exit and output evidence. Preserve the attempt's logs and record the failing phase and cause. Continue independent work.
2. For CUDA OOM, inspect the requested allocation, phase, visible device usage and outstanding reservations. Revise the peak estimate and measured margin. Retry at a placement or time that fits. Preserve the specified job configuration.
3. For host OOM, full storage, device binding, runtime mismatch, corrupt inputs, or output errors, verify the specific cause and correct it before retry. Move to compatible resources when helpful. Preserve required results and recovery state before reclaiming space.
4. Resume only from a verified compatible checkpoint. Check job configuration, source and runtime compatibility, input identity, recorded progress, and any prior outputs needed for consistent resumption. Preserve its provenance. If recovery is incompatible or incomplete, launch a fresh attempt in a separate directory.
5. Move the corrected job to the front of the eligible queue. Poll again, verify there is no live duplicate, reserve capacity, relaunch, and confirm startup and healthy progress. A recurring identical failure calls for a new diagnosis before another retry.

If the coordinator restarts, reconstruct live attempts and reservations from durable records and the hosts before dispatching replacements. Preserve running sessions, logs, checkpoints, retry evidence, polling state and next actions.

## 7. Verify every result before returning

- Each job requires a terminal state, matching configuration and provenance, expected work and output coverage, and verified required artifacts. Check readability, completeness, checksums, and validity under the job's declared acceptance criteria. A successful exit alone leaves the job awaiting verification.
- Verify transfers at both ends when collecting artifacts. Reconcile outputs from all machines against the authoritative queue. Keep failed and interrupted attempts traceable.
- On status requests, report a timestamped breakdown of total, verified done, running, awaiting verification, queued or ready, blocked, and pending retry. Keep counts mutually exclusive. State how many remain outstanding and how many still need a launch or retry. Include per-GPU free VRAM when requested.
- **Keep coordinating, launching, monitoring, diagnosing, retrying and verifying across all participating machines until every required job has a verified terminal result. Only then send the final completion report or mark the assignment complete.** If an infrastructure blocker or platform interruption prevents further execution, preserve live state and identify the exact unresolved jobs as incomplete.
