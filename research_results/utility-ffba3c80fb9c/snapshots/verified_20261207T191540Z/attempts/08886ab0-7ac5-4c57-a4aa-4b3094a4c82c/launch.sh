#!/usr/bin/env bash
set -uo pipefail
cd /home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c/system
export CUDA_VISIBLE_DEVICES=GPU-3140fe39-ae53-5b09-cf69-c14d95dc252a
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
cmd=(/home/anurag/.venvs/fedqcl-taskil-py312/bin/python /home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c/scripts/run_campaign.py --ledger /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/08886ab0-7ac5-4c57-a4aa-4b3094a4c82c/job_ledger_attempt.jsonl --job-id ccc77e63b5956382 --resume --device cuda --gpu-id 0 --workers 1)
"${cmd[@]}" >> /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/08886ab0-7ac5-4c57-a4aa-4b3094a4c82c/session.log 2>&1 &
pid=$!; printf "%s\n" "$pid" > /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/08886ab0-7ac5-4c57-a4aa-4b3094a4c82c/worker.pid
wait "$pid"; rc=$?
printf "%s\n" "$rc" > /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/08886ab0-7ac5-4c57-a4aa-4b3094a4c82c/exit_code.tmp
mv /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/08886ab0-7ac5-4c57-a4aa-4b3094a4c82c/exit_code.tmp /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/08886ab0-7ac5-4c57-a4aa-4b3094a4c82c/exit_code
exit "$rc"
