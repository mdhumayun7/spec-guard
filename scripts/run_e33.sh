#!/bin/bash
#SBATCH --job-name=hum_e33
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# E33: Qwen3-VL-8B with the S1E prompt (scripts/e33_vlm_prompt.py). Usage: sbatch --gres=shard:30 scripts/run_e33.sh testA 0 1 ["--limit 5"]
SPLIT=$1; SHARD=$2; NSHARDS=$3; EXTRA="${*:4}"
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONNOUSERSITE=1 HF_HOME=/home/mazaveri/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm
echo "key=e33_${SPLIT}_s${SHARD}of${NSHARDS} host=$(hostname) job=${SLURM_JOB_ID}"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok, torch.cuda.get_device_name(0) if ok else ''); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python -c "from huggingface_hub import snapshot_download as s; s('Qwen/Qwen3-VL-8B-Instruct', local_files_only=True); print('cached: Qwen3-VL-8B')" \
  || { echo "[FATAL] weights not cached"; exit 1; }
python scripts/e33_vlm_prompt.py --split "$SPLIT" --shard "$SHARD" --nshards "$NSHARDS" $EXTRA
echo "exit=$?"
