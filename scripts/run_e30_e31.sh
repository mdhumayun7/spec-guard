#!/bin/bash
#SBATCH --job-name=hum_e30e31
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# E30 (gRefCOCO) and E31 (Ref-Adv-s) runs (scripts/e30_e31_run.py; docs/experiments.md).
# Usage: sbatch --gres=shard:60 scripts/run_e30_e31.sh e30 testA 0 2      (E30 loads Qwen coder + VLM)
#        sbatch --gres=shard:72 scripts/run_e30_e31.sh e31 - 0 1          (E31 loads both coders + VLM)
# A shard resumes where it stopped, so a cancelled job is simply submitted again.
EXP=$1; SPLIT=$2; SHARD=$3; NSHARDS=$4; EXTRA="${*:5}"   # "--limit 5" as one or two arguments
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONNOUSERSITE=1 HF_HOME=/home/mazaveri/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm
echo "key=${EXP}_${SPLIT}_s${SHARD}of${NSHARDS} host=$(hostname) job=${SLURM_JOB_ID} commit=$(cat .git/HEAD 2>/dev/null)"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok, torch.cuda.get_device_name(0) if ok else ''); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python - <<'PY' || { echo "[FATAL] weights not cached"; exit 1; }
import sys
from huggingface_hub import snapshot_download
for m in ("Qwen/Qwen2.5-Coder-7B-Instruct", "deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct", "Qwen/Qwen3-VL-8B-Instruct", "facebook/sam3"):
    try:
        snapshot_download(m, local_files_only=True); print("cached:", m)
    except Exception as e:
        print("not cached:", m, type(e).__name__); sys.exit(1)
PY
python scripts/e30_e31_run.py --exp "$EXP" --split "$SPLIT" --shard "$SHARD" --nshards "$NSHARDS" $EXTRA
echo "exit=$?"
