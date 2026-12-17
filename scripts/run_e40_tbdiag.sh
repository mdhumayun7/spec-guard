#!/bin/bash
#SBATCH --job-name=e40_tb
#SBATCH --gres=shard:32
#SBATCH --nodelist=node1
#SBATCH --time=01:00:00
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate /home/mazaveri/.conda/envs/sam3v || true
export PATH="/home/mazaveri/.conda/envs/sam3v/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
source scripts/gpumem_logger.sh; gpumem_start 10
# Diagnostic (not a result): SAM 3.1 with tracker state on CPU on one short video; full traceback of the device error goes to the .err file.
python scripts/e40_video_diag.py --task link2 --model sam3.1 --index 1 --evict --tracker-state-cpu --out-suffix _tbdiag
echo E40_TBDIAG_DONE
