#!/bin/bash
#SBATCH --job-name=sg_eval
#SBATCH --partition=gpu
#SBATCH --output=logs/slurm/%x_%j.out
#SBATCH --error=logs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED

# Usage: sbatch --gres=shard:20 scripts/run_eval.sh <programs.jsonl> <dataset> <tag>
# dataset: refcoco or refcoco+
# v2: SPLIT env (default testA) passed to execute_refcoco --split; dataset may be refcocog.

PROGRAMS=$1
DATASET=$2
TAG=$3
SPLIT="${SPLIT:-testA}"

echo "=== sg_eval ==="
echo "  programs : $PROGRAMS"
echo "  dataset  : $DATASET"
echo "  tag      : $TAG"
echo "  started  : $(date)"

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate glip_env || true
export PATH="/home/mazaveri/.conda/envs/glip_env/bin:$PATH"
export PYTHONNOUSERSITE=1
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1

cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src
mkdir -p logs/slurm outputs/results

echo "python: $(which python)"

# GPU assertion -- a login-node run once produced a silent 0.00 table
python -c "
import torch, sys
print('torch', torch.__version__, 'cuda', torch.version.cuda)
ok = torch.cuda.is_available()
print('CUDA:', ok)
if not ok:
    sys.exit(1)
a = torch.randn(1000,1000,device='cuda')
print('matmul ok on', torch.cuda.get_device_name(0))
" || { echo "[FATAL] no GPU"; exit 1; }

# GPU memory log (v2, 2026-09-29): every 30 s: this job's python PIDs, GPU total, per-process usage
( while true; do
    echo "$(date +%FT%T) pids=$(pgrep -d, -f execute_refcoco)"
    nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
    nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader
    sleep 30
  done ) > "logs/slurm/gpumem_${SLURM_JOB_ID:-local}.log" 2>&1 &
GPUMEM_PID=$!

[ -f "$PROGRAMS" ] || { echo "[FATAL] programs file not found: $PROGRAMS"; exit 1; }

python -m vipergpt_repro.eval.execute_refcoco \
    --programs "$PROGRAMS" \
    --version  "$DATASET" \
    --split    "$SPLIT" \
    --timeout  300 \
    --tag      "$TAG" \
    --max-samples 99999 \
  || { echo "[FATAL] execution failed for $TAG"; exit 1; }

kill "$GPUMEM_PID" 2>/dev/null
echo "=== finished at $(date) ==="
