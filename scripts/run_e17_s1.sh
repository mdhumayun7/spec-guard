#!/bin/bash
#SBATCH --job-name=hum_e17s1
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# Usage: sbatch --gres=shard:40 scripts/run_e17_s1.sh <dev|test> [limit_per_cat]

SET=${1:?set required: dev or test}
LIMIT=${2:-0}

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm

echo "key=e17_s1 set=${SET} limit_per_cat=${LIMIT} host=$(hostname) job=${SLURM_JOB_ID}"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python -c "
from huggingface_hub import try_to_load_from_cache as t
import sys
p = t('Qwen/Qwen3-VL-8B-Instruct', 'config.json')
print('cached:', isinstance(p, str)); sys.exit(0 if isinstance(p, str) else 1)" \
  || { echo "[FATAL] Qwen3-VL-8B not in cache"; exit 1; }

python scripts/openref_qwen3vl.py --set "${SET}" --limit-per-cat "${LIMIT}"
echo "exit=$?"
