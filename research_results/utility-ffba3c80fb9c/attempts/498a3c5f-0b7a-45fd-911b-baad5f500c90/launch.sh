#!/usr/bin/env bash
set -uo pipefail
cd /home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c/system
export CUDA_VISIBLE_DEVICES=GPU-4a3a716d-814a-aa0c-a7ae-9d05bc707ac9
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
cmd=(/home/anurag24092/.venvs/fedqcl-sync-py312/bin/python /home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c/scripts/run_campaign.py --ledger /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/498a3c5f-0b7a-45fd-911b-baad5f500c90/job_ledger_attempt.jsonl --job-id 5d7fca2614eb9f01 --resume --device cuda --gpu-id 0 --workers 1)
"${cmd[@]}" >> /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/498a3c5f-0b7a-45fd-911b-baad5f500c90/session.log 2>&1 &
pid=$!; printf "%s\n" "$pid" > /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/498a3c5f-0b7a-45fd-911b-baad5f500c90/worker.pid
wait "$pid"; rc=$?
printf "%s\n" "$rc" > /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/498a3c5f-0b7a-45fd-911b-baad5f500c90/exit_code.tmp
mv /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/498a3c5f-0b7a-45fd-911b-baad5f500c90/exit_code.tmp /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/498a3c5f-0b7a-45fd-911b-baad5f500c90/exit_code
exit "$rc"
