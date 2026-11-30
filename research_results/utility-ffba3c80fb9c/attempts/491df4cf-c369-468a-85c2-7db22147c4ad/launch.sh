#!/usr/bin/env bash
set -uo pipefail
cd /home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c/system
export CUDA_VISIBLE_DEVICES=GPU-3140fe39-ae53-5b09-cf69-c14d95dc252a
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
cmd=(/home/anurag/.venvs/fedqcl-taskil-py312/bin/python /home/anurag/Projects/FedQCL_Task-utility-ffba3c80fb9c/scripts/run_campaign.py --ledger /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/491df4cf-c369-468a-85c2-7db22147c4ad/job_ledger_attempt.jsonl --job-id a052eeaed301d834 --resume --device cuda --gpu-id 0 --workers 1)
"${cmd[@]}" >> /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/491df4cf-c369-468a-85c2-7db22147c4ad/session.log 2>&1 &
pid=$!; printf "%s\n" "$pid" > /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/491df4cf-c369-468a-85c2-7db22147c4ad/worker.pid
wait "$pid"; rc=$?
printf "%s\n" "$rc" > /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/491df4cf-c369-468a-85c2-7db22147c4ad/exit_code.tmp
mv /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/491df4cf-c369-468a-85c2-7db22147c4ad/exit_code.tmp /home/anurag/Projects/FedQCL_Utility_ffba3c80fb9c/attempts/491df4cf-c369-468a-85c2-7db22147c4ad/exit_code
exit "$rc"
