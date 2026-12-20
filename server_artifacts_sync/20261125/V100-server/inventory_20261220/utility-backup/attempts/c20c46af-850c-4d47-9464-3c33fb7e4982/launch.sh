#!/usr/bin/env bash
set -uo pipefail
cd /home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c/system
export CUDA_VISIBLE_DEVICES=GPU-caa08ca6-bf93-0643-1e43-236d1b7eaaf9
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
cmd=(/home/anurag24092/.venvs/fedqcl-sync-py312/bin/python /home/anurag24092/Projects/FedQCL_Task-utility-ffba3c80fb9c/scripts/run_campaign.py --ledger /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/c20c46af-850c-4d47-9464-3c33fb7e4982/job_ledger_attempt.jsonl --job-id a9c7ed6abc3e9e3c --resume --device cuda --gpu-id 0 --workers 1)
"${cmd[@]}" >> /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/c20c46af-850c-4d47-9464-3c33fb7e4982/session.log 2>&1 &
pid=$!; printf "%s\n" "$pid" > /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/c20c46af-850c-4d47-9464-3c33fb7e4982/worker.pid
wait "$pid"; rc=$?
printf "%s\n" "$rc" > /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/c20c46af-850c-4d47-9464-3c33fb7e4982/exit_code.tmp
mv /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/c20c46af-850c-4d47-9464-3c33fb7e4982/exit_code.tmp /home/anurag24092/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/c20c46af-850c-4d47-9464-3c33fb7e4982/exit_code
exit "$rc"
