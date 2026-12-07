#!/usr/bin/env bash
set -uo pipefail
cd /home/rl-group4/Projects/FedQCL_Task-utility-ffba3c80fb9c/system
export CUDA_VISIBLE_DEVICES=GPU-82a9af1f-2357-f050-8166-0dc1869e3cc9
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
cmd=(/home/rl-group4/.venvs/fedqcl-sync-py312/bin/python /home/rl-group4/Projects/FedQCL_Task-utility-ffba3c80fb9c/scripts/run_campaign.py --ledger /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/3f09787d-eb21-4778-a9a8-74d30119da6f/job_ledger_attempt.jsonl --job-id 62b86245229f4692 --resume --device cuda --gpu-id 1 --workers 1)
"${cmd[@]}" >> /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/3f09787d-eb21-4778-a9a8-74d30119da6f/session.log 2>&1 &
pid=$!; printf "%s\n" "$pid" > /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/3f09787d-eb21-4778-a9a8-74d30119da6f/worker.pid
wait "$pid"; rc=$?
printf "%s\n" "$rc" > /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/3f09787d-eb21-4778-a9a8-74d30119da6f/exit_code.tmp
mv /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/3f09787d-eb21-4778-a9a8-74d30119da6f/exit_code.tmp /home/rl-group4/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/3f09787d-eb21-4778-a9a8-74d30119da6f/exit_code
exit "$rc"
