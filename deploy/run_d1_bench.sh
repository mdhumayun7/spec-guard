#!/bin/bash
#SBATCH --job-name=hum_d1
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# D1 latency table and parity control (deploy/bench.py). Usage: sbatch --gres=shard:51 deploy/run_d1_bench.sh
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONNOUSERSITE=1 HF_HOME=/home/mazaveri/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm results/deploy
echo "key=d1_bench host=$(hostname) job=${SLURM_JOB_ID}"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python - <<'PY' || { echo "[FATAL] weights not cached"; exit 1; }
import sys
from huggingface_hub import snapshot_download
for m in ("Qwen/Qwen2.5-Coder-7B-Instruct", "Qwen/Qwen3-VL-8B-Instruct"):
    try:
        snapshot_download(m, local_files_only=True); print("cached:", m)
    except Exception as e:
        print("not cached:", m, type(e).__name__); sys.exit(1)
PY
python deploy/bench.py
echo "exit=$?"
