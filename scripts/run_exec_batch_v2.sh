#!/bin/bash
# v2: SPLIT env (default testA) passed to execute_refcoco --split.
#SBATCH --job-name=sg_exec_batch
#SBATCH --partition=gpu
#SBATCH --output=logs/slurm/%x_%j.out
#SBATCH --error=logs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED

# Execute (score) generated programs for a list of cells.
#   sbatch --gres=shard:25 scripts/run_exec_batch.sh configs/exec_cells_refcoco.txt
# Dry run (login node, no GPU, nothing is executed):
#   DRYRUN=1 bash scripts/run_exec_batch.sh configs/exec_cells_refcoco.txt
# Cells file, one per line:  tag|dataset|run-directory glob    (a line starting with # is a comment)
# A cell runs only if eval/check_programs.py accepts its programs.jsonl and no scored run with
# that tag exists. Never passes --oracle. Re-submitting the same file skips scored cells.

set -uo pipefail
SPLIT="${SPLIT:-testA}"
CELLS="${1:-}"
if [[ -z "$CELLS" || ! -f "$CELLS" ]]; then echo "usage: run_exec_batch.sh <cells_file>"; exit 2; fi

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate glip_env || true
export PATH="/home/mazaveri/.conda/envs/glip_env/bin:$PATH"
export PYTHONNOUSERSITE=1
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard || exit 1
export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src
mkdir -p logs/slurm outputs/runs

echo "============================================================"
echo "  SPEC-GUARD EXECUTION BATCH   cells: $CELLS   dryrun: ${DRYRUN:-0}"
echo "  node: ${SLURMD_NODENAME:-login}   started: $(date)"
echo "============================================================"

if [[ "${DRYRUN:-0}" != "1" ]]; then
  python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
    || { echo "[FATAL] no GPU"; exit 1; }
fi

# GPU memory log (added 2026-10-01): same as run_eval.sh, pids of execute_refcoco only
( while true; do
    echo "$(date +%FT%T) pids=$(pgrep -d, -f execute_refcoco)"
    nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
    nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader
    sleep 30
  done ) > "logs/slurm/gpumem_${SLURM_JOB_ID:-local}.log" 2>&1 &
GPUMEM_PID=$!
DONE=0; SKIP=0; WAIT=0; FAIL=0
while IFS='|' read -r TAG DS GLOB_PAT; do
  if [[ -z "${TAG:-}" || "$TAG" == \#* ]]; then continue; fi
  if compgen -G "outputs/runs/*m2_${TAG}/summary.json" > /dev/null; then
    echo ">>> SKIP  $TAG  (already scored)"
    SKIP=$((SKIP+1)); continue
  fi
  READY=()
  for d in $GLOB_PAT; do
    [[ -f "$d/programs.jsonl" ]] || continue
    if python eval/check_programs.py "$d/programs.jsonl" "$DS" > /dev/null 2>&1 < /dev/null; then
      READY+=("$d")
    fi
  done
  if [[ ${#READY[@]} -eq 0 ]]; then
    echo ">>> WAIT  $TAG  (no complete, manifest-consistent programs yet)"
    WAIT=$((WAIT+1)); continue
  fi
  if [[ ${#READY[@]} -gt 1 ]]; then
    echo ">>> FAIL  $TAG  (${#READY[@]} complete directories match; ambiguous, not run)"
    FAIL=$((FAIL+1)); continue
  fi
  P="${READY[0]}/programs.jsonl"
  echo ""
  echo ">>> RUN   $TAG | $DS | $P | $(date +%H:%M:%S)"
  python eval/check_programs.py "$P" "$DS" < /dev/null
  if [[ "${DRYRUN:-0}" == "1" ]]; then continue; fi
  python -m vipergpt_repro.eval.execute_refcoco \
      --programs "$P" --version "$DS" --split "$SPLIT" \
      --timeout 300 --max-samples 99999 --tag "$TAG" < /dev/null
  if [[ $? -eq 0 ]]; then DONE=$((DONE+1)); else FAIL=$((FAIL+1)); fi
done < "$CELLS"
kill "$GPUMEM_PID" 2>/dev/null

echo ""
echo "============================================================"
echo "  executed $DONE   skipped $SKIP   waiting $WAIT   failed $FAIL"
echo "  finished: $(date)"
echo "============================================================"
exit $FAIL
