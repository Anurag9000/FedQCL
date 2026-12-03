#!/usr/bin/env bash
set -uo pipefail
cd /home/rl-group4/Projects/FedQCL_Task-utility-ffba3c80fb9c/system
export CUDA_VISIBLE_DEVICES=GPU-cd9f5077-eca6-1005-ba3f-70c270c88cfa
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
cmd=(/home/rl-group4/.venvs/fedqcl-sync-py312/bin/python /home/rl-group4/Projects/FedQCL_Task-utility-ffba3c80fb9c/scripts/run_campaign.py --ledger /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/2ec0caa9-0116-42ed-8d05-6fa59fc7d872/job_ledger_attempt.jsonl --job-id b515c9dbe1518e5b --resume --device cuda --gpu-id 0 --workers 1)
"${cmd[@]}" >> /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/2ec0caa9-0116-42ed-8d05-6fa59fc7d872/session.log 2>&1 &
pid=$!; printf "%s\n" "$pid" > /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/2ec0caa9-0116-42ed-8d05-6fa59fc7d872/worker.pid
wait "$pid"; rc=$?
printf "%s\n" "$rc" > /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/2ec0caa9-0116-42ed-8d05-6fa59fc7d872/exit_code.tmp
mv /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/2ec0caa9-0116-42ed-8d05-6fa59fc7d872/exit_code.tmp /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/2ec0caa9-0116-42ed-8d05-6fa59fc7d872/exit_code
exit "$rc"
