#!/usr/bin/env bash
set -uo pipefail
cd /home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c/system
export CUDA_VISIBLE_DEVICES=GPU-4a3a716d-814a-aa0c-a7ae-9d05bc707ac9
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
cmd=(/home/anurag24092/.venvs/fedqcl-sync-py312/bin/python /home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c/scripts/run_campaign.py --ledger /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/def416fb-5617-4d51-a6c2-a5144d22436b/job_ledger_attempt.jsonl --job-id 2b3e4f76cc1ba181 --resume --device cuda --gpu-id 0 --workers 1)
"${cmd[@]}" >> /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/def416fb-5617-4d51-a6c2-a5144d22436b/session.log 2>&1 &
pid=$!; printf "%s\n" "$pid" > /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/def416fb-5617-4d51-a6c2-a5144d22436b/worker.pid
wait "$pid"; rc=$?
printf "%s\n" "$rc" > /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/def416fb-5617-4d51-a6c2-a5144d22436b/exit_code.tmp
mv /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/def416fb-5617-4d51-a6c2-a5144d22436b/exit_code.tmp /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/def416fb-5617-4d51-a6c2-a5144d22436b/exit_code
exit "$rc"
