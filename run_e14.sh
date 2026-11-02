#!/bin/bash
#SBATCH --job-name=hum_e14
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# sbatch --gres=shard:40 --job-name=hum_e14_legacy run_e14.sh legacy
# sbatch --gres=shard:40 --job-name=hum_e14_modern run_e14.sh modern
set -u
STACK="${1:-legacy}"
SPLITS="${2:-val}"
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
if [ "$STACK" = "modern" ]; then ENV=specguard; else ENV=glip_env; conda activate glip_env || true; fi
export PATH="/home/mazaveri/.conda/envs/${ENV}/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
export STACK
mkdir -p outputs/slurm

python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
echo "stack=$STACK env=$ENV splits=$SPLITS"

source scripts/gpumem_logger.sh; gpumem_start 10
python scripts/e14_detector_pass.py --stack "$STACK" --control-n 300 --pass --splits "$SPLITS"
echo "e14 done"
gpumem_stop
