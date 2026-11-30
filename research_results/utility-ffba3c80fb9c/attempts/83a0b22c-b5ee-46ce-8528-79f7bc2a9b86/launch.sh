#!/usr/bin/env bash
set -uo pipefail
cd /home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800/system
export CUDA_VISIBLE_DEVICES=GPU-afd673d9-2d18-0fe5-f8f6-e506b7bae080
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
/home/anurag-basistha/venvs/ai-stack/bin/python /home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800/scripts/run_campaign.py --ledger /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/83a0b22c-b5ee-46ce-8528-79f7bc2a9b86/job_ledger_attempt.jsonl --job-id ef9131d6387c767a --resume --device cuda --gpu-id 0 --workers 1 >> /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/83a0b22c-b5ee-46ce-8528-79f7bc2a9b86/session.log 2>&1
rc=$?
printf "%s\n" "$rc" > /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/83a0b22c-b5ee-46ce-8528-79f7bc2a9b86/exit_code.tmp
mv /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/83a0b22c-b5ee-46ce-8528-79f7bc2a9b86/exit_code.tmp /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/83a0b22c-b5ee-46ce-8528-79f7bc2a9b86/exit_code
exit "$rc"
