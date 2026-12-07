#!/usr/bin/env bash
set -uo pipefail
cd /home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c/system
export CUDA_VISIBLE_DEVICES=GPU-3140fe39-ae53-5b09-cf69-c14d95dc252a
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
cmd=(/home/anurag/.venvs/fedqcl-taskil-py312/bin/python /home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c/scripts/run_campaign.py --ledger /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/65428746-96d3-477e-b6bd-b015b5af590e/job_ledger_attempt.jsonl --job-id 961e708344aca394 --resume --device cuda --gpu-id 0 --workers 1)
"${cmd[@]}" >> /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/65428746-96d3-477e-b6bd-b015b5af590e/session.log 2>&1 &
pid=$!; printf "%s\n" "$pid" > /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/65428746-96d3-477e-b6bd-b015b5af590e/worker.pid
wait "$pid"; rc=$?
printf "%s\n" "$rc" > /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/65428746-96d3-477e-b6bd-b015b5af590e/exit_code.tmp
mv /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/65428746-96d3-477e-b6bd-b015b5af590e/exit_code.tmp /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/65428746-96d3-477e-b6bd-b015b5af590e/exit_code
exit "$rc"
