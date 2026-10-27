#!/bin/bash
#SBATCH --job-name=sg_d19_ctl
#SBATCH --partition=gpu
#SBATCH --output=logs/slurm/%x_%j.out
#SBATCH --error=logs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# D19 control v2: DeepSeek, first 500 samples, max_new_tokens 512; DSET, SPLIT, PROMPT, PTAG from the environment (defaults refcoco+, testA, api.prompt, base).
set -uo pipefail
DSET="${DSET:-refcoco+}"
SPLIT="${SPLIT:-testA}"
PROMPT="${PROMPT:-api.prompt}"
PTAG="${PTAG:-base}"
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate vipergpt || true
export PATH="/home/mazaveri/.conda/envs/vipergpt/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard || exit 1
export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p logs/slurm outputs/runs
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" || { echo "[FATAL] no GPU"; exit 1; }
MARK=logs/slurm/d19_mark_${SLURM_JOB_ID:-local}; touch "$MARK"
( while true; do
    echo "$(date +%FT%T) pids=$(pgrep -d, -f codegen_analysis)"
    nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
    nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader
    sleep 30
  done ) > "logs/slurm/gpumem_${SLURM_JOB_ID:-local}.log" 2>&1 &
GPUMEM_PID=$!
python -m vipergpt_repro.eval.codegen_analysis --version "$DSET" --split "$SPLIT" \
  --model deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct --prompt "prompts/$PROMPT" \
  --batch-size 2 --temperature 0.0 --max-samples 500 --max-new-tokens 512
RC=$?
kill "$GPUMEM_PID" 2>/dev/null
NEW=$(find outputs/runs -maxdepth 1 -name "*m1_${DSET}_${SPLIT}_DeepSeek-Coder-V2-Lite_${PTAG}_greedy" -newer "$MARK" | head -1)
if [ -n "$NEW" ] && [ -f "$NEW/programs.jsonl" ]; then
  mv "$NEW" "${NEW}_D19_512"
  python - "${NEW}_D19_512/programs.jsonl" <<PY
import json, sys
r = [json.loads(l) for l in open(sys.argv[1])]
print("D19 CONTROL RESULT: n", len(r), "parses", sum(bool(x.get("parses")) for x in r), "of", len(r))
PY
else
  echo "[WARN] new run directory not found, rc=$RC"
fi
exit $RC
