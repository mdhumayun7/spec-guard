#!/bin/bash
#SBATCH --job-name=sg_grid_gen
#SBATCH --partition=gpu
#SBATCH --output=logs/slurm/%x_%j.out
#SBATCH --error=logs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED

# v5: expected counts for testB, refcoco 5095, refcoco+ 4889 (E24, D38).
# v4: SPLIT env (default testA); expected counts refcoco/testA 5657, refcoco+/testA 5726, refcocog/test 9602.
# v3: adds key yicoder, optional 3rd arg (prompt file list), MAXNEW env (default 320), gpumem log.
# v2: a cell is skipped only if programs.jsonl has the full testA count (5657 / 5726).
# Usage: sbatch --gres=shard:N scripts/run_grid_gen_v2.sh <qwen7b|deepseek> [refcoco|refcoco+]
# Full-split generation: C1, C2, C4, C5 conditions, RefCOCO + RefCOCO+ testA.
# Resumable: a cell whose programs.jsonl already exists is skipped.

set -uo pipefail
SPLIT="${SPLIT:-testA}"

KEY="${1:-}"
if [[ -z "$KEY" ]]; then
  echo "usage: sbatch scripts/run_grid_gen.sh <qwen7b|deepseek>"
  exit 2
fi

case "$KEY" in
  qwen7b)    MODEL=Qwen/Qwen2.5-Coder-7B-Instruct              ; BATCH=8  ;;
  deepseek)  MODEL=deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct ; BATCH=2  ;;
  yicoder)   MODEL=01-ai/Yi-Coder-9B-Chat                       ; BATCH=8  ;;
  *) echo "unknown model key: $KEY"; exit 2 ;;
esac

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate vipergpt || true
export PATH="/home/mazaveri/.conda/envs/vipergpt/bin:$PATH"
export PYTHONNOUSERSITE=1

cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard || exit 1
export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p logs/slurm outputs/runs

echo "============================================================"
echo "  SPEC-GUARD GRID GENERATION (full split)"
echo "============================================================"
echo "node   : $SLURMD_NODENAME"
echo "key    : $KEY"
echo "model  : $MODEL"
echo "batch  : $BATCH"
echo "started: $(date)"
echo "============================================================"

python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok, torch.cuda.get_device_name(0) if ok else ''); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU visible"; exit 1; }

python - <<PY || { echo "[FATAL] weights not cached"; exit 1; }
import sys
from pathlib import Path
from huggingface_hub import snapshot_download
try:
    p = Path(snapshot_download("$MODEL", local_files_only=True))
except Exception as e:
    print("not cached:", type(e).__name__); sys.exit(1)
sh = [f for f in p.rglob("*") if f.suffix in {".safetensors", ".bin"} and f.stat().st_size > 1_000_000]
if not sh:
    print("no weight shards found"); sys.exit(1)
print(f"cached: {len(sh)} shards, {sum(f.stat().st_size for f in sh)/1e9:.1f} GB")
PY

SHORT=$(python -c "print('$MODEL'.split('/')[-1].replace('Qwen2.5-Coder-','').replace('-Instruct',''))")

( while true; do
    echo "$(date +%FT%T) pids=$(pgrep -d, -f codegen_analysis)"
    nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
    nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader
    sleep 30
  done ) > "logs/slurm/gpumem_${SLURM_JOB_ID:-local}.log" 2>&1 &
GPUMEM_PID=$!

DONE=0; SKIP=0; FAIL=0
for DS in ${2:-refcoco refcoco+}; do
  for PROMPT in ${3:-api.prompt api_depth_cond.prompt api_grounding.prompt api_depth_desc.prompt}; do
    TAG=$(python -c "
from pathlib import Path
s = Path('prompts/$PROMPT').stem.replace('api_','').replace('api','base')
print(s)")
    EXPECT="outputs/runs/*m1_${DS}_${SPLIT}_${SHORT}_${TAG}_greedy"
    case "$DS/$SPLIT" in refcoco/testA) WANT=5657;; refcoco+/testA) WANT=5726;; refcocog/test) WANT=9602;; refcoco/val) WANT=10834;; refcoco+/val) WANT=10758;; refcoco/testB) WANT=5095;; refcoco+/testB) WANT=4889;; *) echo "no expected count for $DS/$SPLIT"; exit 2;; esac
    COMPLETE=0
    for f in $EXPECT/programs.jsonl; do
      if [ -f "$f" ] && [ "$(wc -l < "$f")" -eq "$WANT" ]; then COMPLETE=1; fi
    done
    if [[ $COMPLETE -eq 1 ]]; then
      echo ""
      echo ">>> SKIP  $DS | $PROMPT  (complete: $WANT programs)"
      SKIP=$((SKIP+1))
      continue
    fi
    echo ""
    echo ">>> GEN   $DS | $PROMPT | $SHORT | greedy | $(date +%H:%M:%S)"
    python -m vipergpt_repro.eval.codegen_analysis \
        --version "$DS" --split "$SPLIT" \
        --model "$MODEL" --prompt "prompts/$PROMPT" \
        --batch-size "$BATCH" --temperature 0.0 --max-samples 99999 --max-new-tokens "${MAXNEW:-320}"
    if [[ $? -eq 0 ]]; then DONE=$((DONE+1)); else FAIL=$((FAIL+1)); fi
  done
done

kill "$GPUMEM_PID" 2>/dev/null
echo ""
echo "============================================================"
echo "  generated $DONE   skipped $SKIP   failed $FAIL"
echo "  finished: $(date)"
echo "============================================================"
exit $FAIL
