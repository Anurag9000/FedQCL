# Fleet ledger reconciliation — 2026-12-30

Updated the authoritative Kakarot fleet ledger from the 34 terminal H100 GPU 1 receipts. The live scheduler was left stopped; this was a targeted reconciliation only and launched no runs.

## Evidence and state

- Authoritative runtime ledger: `/home/anurag-basistha/.local/state/fedqcl/incremental-fcl/fleet.sqlite3`.
- Pre-change SQLite backup: `/home/anurag-basistha/.local/state/fedqcl/incremental-fcl/backups/fleet-before-h100-gpu1-reconcile-20261230T200715.sqlite3`.
- Campaign source revision: `d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0`.
- Scope reconciled: 34 latest attempts on H100 GPU 1; H100 GPU 0 was not queried or managed.
- Every receipt passed strict checks for run and attempt IDs, source/runtime compatibility, config digest, expected artifact set, dependency digests, and remote artifact rehash. Each had exit code 0, all 50 rounds, and a complete artifact set.
- H100 suite-local `.status.json` mirrors were checked afterward: all 34 entries say `completed` and carry the same attempt IDs as the canonical SQLite ledger.
- Worker runtime revision across the 34 receipts: `3f0619a6b82affaaaaa48224c4f7f9c04b5d7077`.
- The coordinator remains inactive. No scheduler cycle or launch path was invoked.

## Logical job state after reconciliation

| State | Jobs |
|---|---:|
| `BLOCKED_DEPENDENCY` | 84,168 |
| `PENDING` | 324 |
| `VERIFIED_COMPLETE` | 504 |

## Attempt history after reconciliation

| Attempt state | Attempts |
|---|---:|
| `FAILED` | 82 |
| `INTERRUPTED` | 49 |
| `NEEDS_AUDIT` | 15 |
| `VERIFIED_COMPLETE` | 504 |

Attempt-state totals include prior failed, interrupted, and audit attempts; these are historical attempt records. Logical-job state is reported separately above.

## Reconciled H100 GPU 1 attempts

| Suite | Job ID | Attempt ID | Attempt # | State |
|---|---|---|---:|---|
| `domain_permuted` | `3336de461c7ca4cf` | `13848380-5ecc-4283-b83f-81f868b35893` | 2 | `VERIFIED_COMPLETE` |
| `domain_permuted` | `66bdd3e5fdd2686c` | `6c3fb796-6579-4e93-94ae-9f2410ca73db` | 3 | `VERIFIED_COMPLETE` |
| `domain_permuted` | `88b1f05496753e08` | `bc63e4b2-5221-4b25-8771-081cfeeb1c84` | 2 | `VERIFIED_COMPLETE` |
| `domain_permuted` | `93c2fec4fcf7952d` | `82dcbc56-c691-4874-946f-c39188440716` | 2 | `VERIFIED_COMPLETE` |
| `domain_permuted` | `9bb41da02b849c15` | `c8bb1a8c-da79-439b-8f46-60c95ab5bc25` | 2 | `VERIFIED_COMPLETE` |
| `domain_permuted` | `dc33f5722b173418` | `cf09363d-efa4-4103-bc72-856126b7c438` | 3 | `VERIFIED_COMPLETE` |
| `domain_permuted` | `effa6da5368544f2` | `9c82118f-fcc9-4d17-b825-8aeeb28a2f29` | 2 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `3aa0a0bcac585258` | `68be04e8-c256-4c1f-8c1b-f174450e99b4` | 3 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `4d74295ff9cf48d3` | `4c0ef84d-336e-4174-92e2-1bf39c91277f` | 2 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `54e21aacf0d5c50d` | `564e66cd-2ea6-41a3-ba5b-d66edf840b75` | 3 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `59e6715a805bc7ae` | `dfb3e3ec-a94e-4828-a673-3223c15e8535` | 3 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `868922092a175836` | `652acc15-9e58-4515-b5a3-f19d973b1368` | 2 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `9d4e2627f6ee32d6` | `6e1fba28-b073-4ca2-b361-0b316d0a5599` | 2 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `c68a5a80fe1fc135` | `05c23a1a-8200-43b5-a1ff-8a3491b99483` | 3 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `cc8a7457e3b4d871` | `c0c3d627-6e30-4acf-b9fa-6352526fc801` | 2 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `d914c6382fb3756f` | `3914098a-7467-4746-b3c8-961a8a312516` | 2 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `e5aec373b0628d5a` | `f1577769-8824-47f4-80e5-315b4763ae7a` | 2 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `fbf4081a699a4d97` | `66e5781c-53ef-4e67-b531-7729c2f8103d` | 2 | `VERIFIED_COMPLETE` |
| `domain_rotated` | `fec05a3e6c1e8359` | `fe010529-e5df-4f0e-83d5-b7a77e40f37f` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `2ae116867b5b7d5d` | `d151cab5-fd14-418a-b440-09b61aa1c987` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `3222fb16981f61d9` | `28d4aadc-b9b7-4df5-96f9-db8be726dab7` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `4311e306004639c2` | `f4cb4ff0-05d0-42a7-8d02-0b7c85412fed` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `46e852adb209b701` | `529a269e-9189-4607-b0c2-f9b9fa733458` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `477802eb3a32c018` | `799f891d-1df0-4cbd-80e9-1c05c65e76e5` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `510c7ca0f94861d5` | `46fef0af-4547-4fa0-ae6b-aa86846e4466` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `5a94b2afbfae8983` | `7bd221fe-cf1f-4983-8d7a-0f8f07e29a9f` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `68e19ced86824b9a` | `133fc524-1053-47d5-a1c3-0af531af8be9` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `781a1345eb89621c` | `d9762dc6-b465-4e42-9b85-955f17e62480` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `7b20925c1c8ee59e` | `5371b556-0b78-42a8-a173-5eb00236e718` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `8281b454f7975f0b` | `03649e96-6397-418d-b25c-18f4f3cff3eb` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `9e41538e192db5c6` | `e3dd86a4-4f24-4513-909a-f444046171ec` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `a8b6bdeec8741330` | `7ec29c05-5b9c-4b95-a3fd-a04ed735f1a8` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `c6046e9e8424a409` | `f51b9b53-786d-4131-b3b1-8edf7814d187` | 2 | `VERIFIED_COMPLETE` |
| `task_il` | `dd9ce444f0a8c854` | `ac0f36de-5f5a-489e-a194-eef76e88edff` | 2 | `VERIFIED_COMPLETE` |

## Mirror scope

The H100 per-suite status mirrors already agreed with the 34 reconciled attempts, so no remote status file needed modification. The central SQLite ledger is the sole fleet-wide coordination ledger; the run-suite JSONL files are immutable job specifications, not live status ledgers. This report is a compact tracked record; the SQLite database and result artifacts remain in their designated runtime/result locations.
