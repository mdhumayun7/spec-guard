#!/bin/bash
#SBATCH --job-name=hum_e10_thr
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

test -d "$HF_HOME/hub/models--facebook--sam3" \
  || { echo "[FATAL] SAM 3 weights not cached"; exit 1; }

source scripts/gpumem_logger.sh
gpumem_start

python scripts/sam3_threshold_sweep.py --control-n 300 --sweep
echo "e10 done"

gpumem_stop
