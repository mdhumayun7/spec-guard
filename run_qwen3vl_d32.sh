#!/bin/bash
#SBATCH --job-name=hum_q3vl_d32
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED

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

python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }

test -d "$HF_HOME/hub/models--Qwen--Qwen3-VL-8B-Instruct" \
  || { echo "[FATAL] Qwen3-VL weights not cached"; exit 1; }

python scripts/qwen3vl_rerun_indices.py --dataset refcocog --indices 1907 2343 2949 4659
echo "d32 rerun done"
