#!/bin/bash
#SBATCH --job-name=e40_mpf
#SBATCH --gres=shard:72
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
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
# Diagnostic (not a result): CUDA allocation history on two videos; separate output files.
python scripts/e40_video.py --task link2 --model sam3.1 --index 2 --evict --state-cpu31 --mem-history results/checks/memprof/sam31_statecpu --out-suffix _memprof_statecpu
python scripts/e40_video.py --task link2 --model sam3 --index 0 --evict --mem-history results/checks/memprof/sam3 --out-suffix _memprof
python scripts/checks/memprof_analyze.py results/checks/memprof/*.pickle
echo E40_MEMPROF_DONE
