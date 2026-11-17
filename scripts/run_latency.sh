#!/bin/bash
#SBATCH --job-name=hum_lat
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# Latency and peak GPU memory, both stacks in sequence, archived C5-DeepSeek RefCOCO testA programs.
#   sbatch --gres=shard:40 scripts/run_latency.sh 105
set -u
N="${1:-105}"
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1 PYTHONNOUSERSITE=1
export SAM3_THR=0.3
mkdir -p outputs/slurm results/latency
PROG=$(ls -1 results/phase1_programs/*m1_refcoco_testA_DeepSeek-Coder-V2-Lite_depth_desc_greedy.jsonl | tail -1)
echo "programs=$PROG n=$N"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
source scripts/gpumem_logger.sh; gpumem_start 5
for ST in legacy modern; do
  if [ "$ST" = modern ]; then ENV=specguard; else ENV=glip_env; fi
  conda activate $ENV || true
  PY=/home/mazaveri/.conda/envs/${ENV}/bin/python
  $PY -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
    || { echo "[FATAL] no GPU"; exit 1; }
  echo ">>> LATENCY stack=$ST env=$ENV"
  STACK=$ST $PY scripts/latency_profile.py --stack $ST --programs "$PROG" --n $N < /dev/null \
    || echo ">>> FAIL $ST"
done
gpumem_stop
echo "latency done"
