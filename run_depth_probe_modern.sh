#!/bin/bash
#SBATCH --job-name=hum_depth_probe_mod
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:20:00
module load anaconda3-2024.2
module load cuda-12.8
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" || { echo "[FATAL] no GPU"; exit 1; }
for M in Intel/dpt-hybrid-midas depth-anything/Depth-Anything-V2-Large-hf; do
  echo ""
  echo "######## $M ########"
  DEPTH_MODEL=$M python scripts/depth_probe.py
done
