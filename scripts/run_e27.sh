#!/bin/bash
#SBATCH --job-name=hum_e27
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# E27: one system on the paraphrase manifest eval/sample_ids/openref_e27_<set>.jsonl.
#   qwen7b | deepseek  C5-G generation (vipergpt env), DeepSeek strip rule, execution with the E25
#                      primitives (specguard env), as scripts/run_e25.sh but with --manifest
#   s1                 Qwen3-VL-8B direct (specguard env), as scripts/run_e17_s1.sh with --manifest
#   norm               S3-N: LLM normaliser (vipergpt env), then the E17 rule offline (specguard env)
# Usage: sbatch --gres=shard:51 scripts/run_e27.sh <qwen7b|deepseek|s1|norm> <dev|test>
KEY=${1:?system: qwen7b, deepseek, s1 or norm}
SET=${2:?set: dev or test}
MAN=eval/sample_ids/openref_e27_${SET}.jsonl
PROMPT=prompts/api_depth_desc_c5g.prompt
OUTDIR=results/e27/programs

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONNOUSERSITE=1
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm results/e27
echo "key=e27 system=${KEY} set=${SET} host=$(hostname) job=${SLURM_JOB_ID}"
[ -f "$MAN" ] || { echo "[FATAL] $MAN missing"; exit 1; }
sha256sum "$MAN" "$PROMPT" prompts/e27_normalise.prompt src/specguard/api/grouping.py

venv() {   # $1 = vipergpt | specguard
  conda activate "$1" || true
  export PATH="/home/mazaveri/.conda/envs/$1/bin:$PATH"
  if [ "$1" = vipergpt ]; then export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src; else unset PYTHONPATH; fi
  python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
    || { echo "[FATAL] no GPU"; exit 1; }
}
cached() {
  python - "$1" <<'PY' || { echo "[FATAL] weights not cached: $1"; exit 1; }
import sys
from pathlib import Path
from huggingface_hub import snapshot_download
try:
    p = Path(snapshot_download(sys.argv[1], local_files_only=True))
except Exception as e:
    print("not cached:", type(e).__name__); sys.exit(1)
sh = [f for f in p.rglob("*") if f.suffix in {".safetensors", ".bin"} and f.stat().st_size > 1_000_000]
print(f"cached: {len(sh)} shards"); sys.exit(0 if sh else 1)
PY
}

case "$KEY" in
  qwen7b|deepseek)
    if [ "$KEY" = qwen7b ]; then MODEL=Qwen/Qwen2.5-Coder-7B-Instruct; BATCH=8; SHORT=7B
    else MODEL=deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct; BATCH=2; SHORT=DeepSeek-Coder-V2-Lite; fi
    TAG="e27_${SET}_${SHORT}_depth_desc_c5g_greedy"
    venv vipergpt; cached "$MODEL"
    python scripts/openref_codegen.py --model "$MODEL" --prompt "$PROMPT" --set "$SET" --manifest "$MAN" \
        --batch-size "$BATCH" --max-new-tokens 320 --outdir "$OUTDIR" || { echo "[FATAL] generation failed"; exit 1; }
    PROGS="$OUTDIR/${TAG}_programs.jsonl"
    [ -f "$PROGS" ] || { echo "[FATAL] $PROGS missing"; exit 1; }
    if [ "$KEY" = deepseek ]; then
      python scripts/e17_strip_doctest.py --programs "$PROGS" || { echo "[FATAL] strip failed"; exit 1; }
      PROGS="$OUTDIR/${TAG}_dedoctest_programs.jsonl"
    fi
    venv specguard
    python scripts/openref_execute.py --programs "$PROGS" --set "$SET" --manifest "$MAN" --timeout 300 --primitives grouping
    echo "exit=$?" ;;
  s1)
    venv specguard; cached Qwen/Qwen3-VL-8B-Instruct
    python scripts/openref_qwen3vl.py --set "$SET" --manifest "$MAN" --outdir results/e27/s1
    echo "exit=$?" ;;
  norm)
    venv vipergpt; cached Qwen/Qwen2.5-Coder-7B-Instruct
    python scripts/e27_normalise.py --manifest "$MAN" || { echo "[FATAL] normaliser failed"; exit 1; }
    venv specguard
    python scripts/e27_rule.py s3n --manifest "$MAN"
    echo "exit=$?" ;;
  *) echo "unknown system: $KEY"; exit 2 ;;
esac
