#!/bin/bash
#SBATCH --job-name=hum_e24_tx
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# E24: run the PropTest-style tests on the archived testB records of each cell (E22 executor).
# Usage: sbatch --gres=shard:40 scripts/run_e24_testexec.sh <refcoco|refcoco+> [cells]
# Skips a cell whose output already has one line per record.
DS=${1:?refcoco or refcoco+}
CELLS="${2:-c5_ds c1_ds c5_q7}"
case "$DS" in
  refcoco)  SHORT=refcoco ;;
  refcoco+) SHORT=refcocop ;;
  *) echo "unknown $DS"; exit 2 ;;
esac
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm
echo "key=e24_testexec ${DS} cells=${CELLS} host=$(hostname) job=${SLURM_JOB_ID}"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
TST=results/e22/tests_${DS}_testB.jsonl
[ -f "$TST" ] || { echo "[FATAL] missing $TST"; exit 1; }
done_n=0; skip_n=0; fail_n=0
for CELL in $CELLS; do
  TAG=e24_${CELL}_${SHORT}_testB
  REC=results/e24/records/${TAG}_records.jsonl
  OUT=results/e24/test_exec_${TAG}.jsonl
  [ -f "$REC" ] || { echo ">>> MISSING $REC"; fail_n=$((fail_n+1)); continue; }
  if [ -f "$OUT" ] && [ "$(wc -l < "$OUT")" -eq "$(wc -l < "$REC")" ]; then
    echo ">>> SKIP $TAG (complete)"; skip_n=$((skip_n+1)); continue
  fi
  echo ">>> RUN  $TAG"
  if python scripts/proptest_exec.py --records "$REC" --tests "$TST" --version "$DS" --split testB \
       --name "$TAG" --outdir results/e24; then done_n=$((done_n+1)); else fail_n=$((fail_n+1)); fi
done
echo "executed $done_n skipped $skip_n failed $fail_n"
