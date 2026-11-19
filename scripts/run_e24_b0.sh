#!/bin/bash
#SBATCH --job-name=hum_e24_b0
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=06:00:00
# E24 (D38): corrected B0 on RefCOCO and RefCOCO+ testB, modern stack (SAM 3), after the E14
# control on the first 300 RefCOCO testA samples. Resumable on the output file.
# Usage: sbatch --gres=shard:20 scripts/run_e24_b0.sh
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
echo "key=e24_b0 host=$(hostname) job=${SLURM_JOB_ID}"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python scripts/e14_detector_pass.py --stack modern --control-n 300 --pass --splits testB
echo "exit=$?"
