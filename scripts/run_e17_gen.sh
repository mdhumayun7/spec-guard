#!/bin/bash
#SBATCH --job-name=hum_e17gen
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# Usage: sbatch --gres=shard:50 scripts/run_e17_gen.sh <deepseek|qwen7b> <dev|test> [limit_per_cat] [prompt]

KEY=${1:?model key required: deepseek or qwen7b}
SET=${2:?set required: dev or test}
LIMIT=${3:-0}
PROMPT=${4:-prompts/api_depth_desc_c5l.prompt}
case "$KEY" in
  qwen7b)   MODEL=Qwen/Qwen2.5-Coder-7B-Instruct              ; BATCH=8 ;;
  deepseek) MODEL=deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct ; BATCH=2 ;;
  *) echo "unknown model key: $KEY"; exit 2 ;;
esac
BATCH=${5:-$BATCH}                        # optional override (single-request latency)
OUTDIR=${6:-results/e17/s4_programs}      # same as the script default

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate vipergpt || true
export PATH="/home/mazaveri/.conda/envs/vipergpt/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm

echo "key=e17_gen model=${MODEL} batch=${BATCH} set=${SET} limit_per_cat=${LIMIT} prompt=${PROMPT} host=$(hostname) job=${SLURM_JOB_ID}"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python - <<PY || { echo "[FATAL] weights not cached"; exit 1; }
import sys
from pathlib import Path
from huggingface_hub import snapshot_download
try:
    p = Path(snapshot_download("$MODEL", local_files_only=True))
except Exception as e:
    print("not cached:", type(e).__name__); sys.exit(1)
sh = [f for f in p.rglob("*") if f.suffix in {".safetensors", ".bin"} and f.stat().st_size > 1_000_000]
print(f"cached: {len(sh)} shards"); sys.exit(0 if sh else 1)
PY
[ -f "$PROMPT" ] || { echo "[FATAL] $PROMPT missing"; exit 1; }

python scripts/openref_codegen.py --model "$MODEL" --prompt "$PROMPT" --set "$SET" \
    --limit-per-cat "$LIMIT" --batch-size "$BATCH" --max-new-tokens 320 --outdir "$OUTDIR"
echo "exit=$?"
