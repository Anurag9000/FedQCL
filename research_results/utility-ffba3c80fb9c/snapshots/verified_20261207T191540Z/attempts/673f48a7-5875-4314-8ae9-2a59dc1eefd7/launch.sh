#!/usr/bin/env bash
set -uo pipefail
cd /home/rl-group4/Projects/FedQCL_Task-utility-ffba3c80fb9c/system
export CUDA_VISIBLE_DEVICES=GPU-82a9af1f-2357-f050-8166-0dc1869e3cc9
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
cmd=(/home/rl-group4/.venvs/fedqcl-sync-py312/bin/python /home/rl-group4/Projects/FedQCL_Task-utility-ffba3c80fb9c/scripts/run_campaign.py --ledger /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/673f48a7-5875-4314-8ae9-2a59dc1eefd7/job_ledger_attempt.jsonl --job-id 093bdb75794399c6 --resume --device cuda --gpu-id 0 --workers 1)
"${cmd[@]}" >> /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/673f48a7-5875-4314-8ae9-2a59dc1eefd7/session.log 2>&1 &
pid=$!; printf "%s\n" "$pid" > /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/673f48a7-5875-4314-8ae9-2a59dc1eefd7/worker.pid
wait "$pid"; rc=$?
printf "%s\n" "$rc" > /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/673f48a7-5875-4314-8ae9-2a59dc1eefd7/exit_code.tmp
mv /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/673f48a7-5875-4314-8ae9-2a59dc1eefd7/exit_code.tmp /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/673f48a7-5875-4314-8ae9-2a59dc1eefd7/exit_code
exit "$rc"
