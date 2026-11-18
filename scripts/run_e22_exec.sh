#!/bin/bash
#SBATCH --job-name=hum_e22x
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# Usage: sbatch --gres=shard:40 scripts/run_e22_exec.sh <refcoco|refcoco+>
DS=${1:?refcoco or refcoco+}
case "$DS" in
  refcoco)  TAG=e21_c5_ds_refcoco_val;  NAME=refcoco_val ;;
  refcoco+) TAG=e21_c5_ds_refcocop_val; NAME=refcocop_val ;;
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
echo "key=e22_exec ${DS} host=$(hostname) job=${SLURM_JOB_ID}"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
REC=results/e21/records/${TAG}_records.jsonl
TST=results/e22/tests_${DS}_val.jsonl
[ -f "$REC" ] && [ -f "$TST" ] || { echo "[FATAL] missing $REC or $TST"; exit 1; }
python scripts/proptest_exec.py --records "$REC" --tests "$TST" --version "$DS" --split val --name "$NAME"
echo "exit=$?"
