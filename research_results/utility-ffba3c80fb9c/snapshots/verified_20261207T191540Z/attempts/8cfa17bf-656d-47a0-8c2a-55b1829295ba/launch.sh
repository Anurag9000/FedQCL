#!/usr/bin/env bash
set -uo pipefail
cd /home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800/system
export CUDA_VISIBLE_DEVICES=GPU-afd673d9-2d18-0fe5-f8f6-e506b7bae080
export PYTHONUNBUFFERED=1
export PYTHONPYCACHEPREFIX=/tmp/fedqcl-pyc-ffba3c80fb9c
/home/anurag-basistha/venvs/ai-stack/bin/python /home/anurag-basistha/Projects/Untapped/FedQCL_Task-utility-7d52800/scripts/run_campaign.py --ledger /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/8cfa17bf-656d-47a0-8c2a-55b1829295ba/job_ledger_attempt.jsonl --job-id 50a318c9015c78cf --resume --device cuda --gpu-id 0 --workers 1 >> /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/8cfa17bf-656d-47a0-8c2a-55b1829295ba/session.log 2>&1
rc=$?
printf "%s\n" "$rc" > /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/8cfa17bf-656d-47a0-8c2a-55b1829295ba/exit_code.tmp
mv /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/8cfa17bf-656d-47a0-8c2a-55b1829295ba/exit_code.tmp /home/anurag-basistha/Trash/FedQCL_Utility_ffba3c80fb9c/attempts/8cfa17bf-656d-47a0-8c2a-55b1829295ba/exit_code
exit "$rc"
