#!/usr/bin/env bash
set -uo pipefail
cd /home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800/system
export CUDA_VISIBLE_DEVICES=GPU-afd673d9-2d18-0fe5-f8f6-e506b7bae080
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
/home/anurag-basistha/venvs/ai-stack/bin/python /home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800/scripts/run_campaign.py --ledger /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/c09d64da-817f-4a98-8d45-dcf7def4208f/job_ledger_attempt.jsonl --job-id 6dc22771a7053c7b --resume --device cuda --gpu-id 0 --workers 1 >> /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/c09d64da-817f-4a98-8d45-dcf7def4208f/session.log 2>&1
rc=$?
printf "%s\n" "$rc" > /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/c09d64da-817f-4a98-8d45-dcf7def4208f/exit_code.tmp
mv /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/c09d64da-817f-4a98-8d45-dcf7def4208f/exit_code.tmp /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/c09d64da-817f-4a98-8d45-dcf7def4208f/exit_code
exit "$rc"
