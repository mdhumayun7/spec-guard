#!/bin/bash
#SBATCH --job-name=e40_pv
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
# E40 amendment 4: one video per process, so GPU memory starts from zero for every video
N=$(python scripts/e40_video.py $E40_ARGS --count)
echo "videos: $N"
for i in $(seq 0 $((N-1))); do
  python scripts/e40_video.py $E40_ARGS --index $i || echo "[WARN] video index $i exited with status $?"
done
echo "E40_PERVIDEO_LOOP_DONE"
