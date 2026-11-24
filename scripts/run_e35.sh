#!/bin/bash
#SBATCH --job-name=hum_e35
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=UNLIMITED
# E35: depth sign and ordering on ground-truth boxes, MiDaS against Depth Anything V2 (docs/experiments.md).
# Usage: sbatch --gres=shard:20 scripts/run_e35.sh
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONNOUSERSITE=1 HF_HOME=/home/mazaveri/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm
echo "key=e35 host=$(hostname) job=${SLURM_JOB_ID} commit=$(git rev-parse --short HEAD 2>/dev/null)"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok, torch.cuda.get_device_name(0) if ok else ''); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python - <<'PY' || { echo "[FATAL] weights not cached"; exit 1; }
import sys
from huggingface_hub import snapshot_download
for m in ("Intel/dpt-hybrid-midas", "depth-anything/Depth-Anything-V2-Large-hf"):
    try:
        snapshot_download(m, local_files_only=True); print("cached:", m)
    except Exception as e:
        print("not cached:", m, type(e).__name__); sys.exit(1)
PY
python scripts/e35_depth_gt.py
echo "exit=$?"
