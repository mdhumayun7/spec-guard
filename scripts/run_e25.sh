#!/bin/bash
#SBATCH --job-name=hum_e25
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# E25: generate C5-G programs on OpenRef, then execute them with the grouping primitives.
# One job per generator; generation in the vipergpt env, execution in the specguard env, as in
# E17 and E19 (scripts/run_e17_gen.sh, scripts/run_e17_exec.sh). DeepSeek programs pass through
# the E17 strip rule before execution (E19 amendment 1). Resumable on the output files.
# Usage: sbatch --gres=shard:51 scripts/run_e25.sh <qwen7b|deepseek> <dev|test> [limit_per_cat]
KEY=${1:?model key: qwen7b or deepseek}
SET=${2:?set: dev or test}
LIMIT=${3:-0}
PROMPT=prompts/api_depth_desc_c5g.prompt
OUTDIR=results/e25/programs
case "$KEY" in
  qwen7b)   MODEL=Qwen/Qwen2.5-Coder-7B-Instruct              ; BATCH=8 ; SHORT=7B ;;
  deepseek) MODEL=deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct ; BATCH=2 ; SHORT=DeepSeek-Coder-V2-Lite ;;
  *) echo "unknown model key: $KEY"; exit 2 ;;
esac
TAG="${SET}$([ "$LIMIT" != 0 ] && echo "_lim${LIMIT}")_${SHORT}_depth_desc_c5g_greedy"

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONNOUSERSITE=1
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm "$OUTDIR"
echo "key=e25 model=${MODEL} set=${SET} limit_per_cat=${LIMIT} tag=${TAG} host=$(hostname) job=${SLURM_JOB_ID}"
[ -f "$PROMPT" ] || { echo "[FATAL] $PROMPT missing"; exit 1; }
sha256sum "$PROMPT" src/specguard/api/grouping.py

# 1. generation (vipergpt env)
conda activate vipergpt || true
export PATH="/home/mazaveri/.conda/envs/vipergpt/bin:$PATH"
export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src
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
python scripts/openref_codegen.py --model "$MODEL" --prompt "$PROMPT" --set "$SET" \
    --limit-per-cat "$LIMIT" --batch-size "$BATCH" --max-new-tokens 320 --outdir "$OUTDIR" \
  || { echo "[FATAL] generation failed"; exit 1; }
PROGS="$OUTDIR/${TAG}_programs.jsonl"
[ -f "$PROGS" ] || { echo "[FATAL] $PROGS missing"; exit 1; }
if [ "$KEY" = deepseek ]; then
  python scripts/e17_strip_doctest.py --programs "$PROGS" || { echo "[FATAL] strip failed"; exit 1; }
  PROGS="$OUTDIR/${TAG}_dedoctest_programs.jsonl"
fi
unset PYTHONPATH

# 2. execution (specguard env), modern stack, tau from results/e17/selection.json, primitives on
conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python scripts/openref_execute.py --programs "$PROGS" --set "$SET" --timeout 300 --primitives grouping
echo "exit=$?"
