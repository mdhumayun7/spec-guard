#!/bin/bash
#SBATCH --job-name=hum_e7
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# E7: execute archived programs under one perception stack.
#   sbatch --gres=shard:50 --job-name=hum_e7_legacy scripts/run_e7.sh legacy
#   sbatch --gres=shard:50 --job-name=hum_e7_modern scripts/run_e7.sh modern
# Resumable: a cell whose summary already exists is skipped.
set -u
STACK="${1:-legacy}"
CELLS="${2:-configs/e7_cells.txt}"
export SAM3_THR="${3:-0.3}"
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
if [ "$STACK" = "modern" ] || [ "$STACK" = "vlm" ]; then ENV=specguard; else ENV=glip_env; conda activate glip_env || true; fi
export PATH="/home/mazaveri/.conda/envs/${ENV}/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
export STACK
mkdir -p outputs/slurm

python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
echo "stack=$STACK env=$ENV cells=$CELLS sam3_thr=$SAM3_THR"
source scripts/gpumem_logger.sh; gpumem_start 10

done_n=0; skip_n=0; fail_n=0
while read -r DS SPLIT PROG TAG; do
  case "$DS" in \#*|"") continue;; esac
  FULLTAG="e7_${STACK}_${TAG}"
  if ls outputs/runs/*"${FULLTAG}"/summary.json >/dev/null 2>&1; then
    echo ">>> SKIP $FULLTAG (already scored)"; skip_n=$((skip_n+1)); continue
  fi
  # PROG may be a glob; take the newest match so cells can be named by content.
  PROG=$(ls -1 $PROG 2>/dev/null | tail -1)
  [ -n "$PROG" ] && [ -f "$PROG" ] || { echo ">>> MISSING cell $TAG"; fail_n=$((fail_n+1)); continue; }
  # 2026-11-29: refuse an incomplete programs file (E36 Qwen ran on 176 of 5,657 programs before this check).
  case "$DS/$SPLIT" in refcoco/testA) WANT=5657;; refcoco+/testA) WANT=5726;; refcocog/test) WANT=9602;;
    refcoco/val) WANT=10834;; refcoco+/val) WANT=10758;; refcoco/testB) WANT=5095;; refcoco+/testB) WANT=4889;; *) WANT=0;; esac
  HAVE=$(wc -l < "$PROG")
  if [ "$WANT" -gt 0 ] && [ "$HAVE" -ne "$WANT" ]; then
    echo ">>> INCOMPLETE $TAG: $HAVE of $WANT programs in $PROG"; fail_n=$((fail_n+1)); continue
  fi
  echo ""; echo ">>> RUN  $FULLTAG  ds=$DS split=$SPLIT"
  if python -m specguard.eval.execute_refcoco --programs "$PROG" \
       --version "$DS" --split "$SPLIT" --timeout 300 --max-samples 99999 \
       --tag "$FULLTAG" < /dev/null; then
    done_n=$((done_n+1))
  else
    echo ">>> FAIL $FULLTAG"; fail_n=$((fail_n+1))
  fi
done < "$CELLS"

gpumem_stop
echo "executed $done_n skipped $skip_n failed $fail_n"
