#!/bin/bash
#SBATCH --job-name=hum_e23x
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# Usage: sbatch --gres=shard:40 scripts/run_e23_exec.sh <refcoco|refcoco+>
# Runs the E22 test executor on the archived E18 testA programs (E23, docs/experiments.md).
DS=${1:?refcoco or refcoco+}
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
echo "key=e23_exec ${DS} host=$(hostname) job=${SLURM_JOB_ID}"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
REC=results/e23/records/e23_c5_ds_${SHORT}_testA_records.jsonl
TST=results/e22/tests_${DS}_testA.jsonl
[ -f "$REC" ] && [ -f "$TST" ] || { echo "[FATAL] missing $REC or $TST"; exit 1; }
python scripts/proptest_exec.py --records "$REC" --tests "$TST" --version "$DS" --split testA --name "${SHORT}_testA"
echo "exit=$?"
