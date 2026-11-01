#!/bin/bash
#SBATCH --job-name=hum_e11_execvar
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate glip_env || true
export PATH="/home/mazaveri/.conda/envs/glip_env/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
export STACK=legacy
mkdir -p outputs/slurm

python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }

PROG=results/phase1_programs/20260927T210649__nogit__m1_refcoco_testA_DeepSeek-Coder-V2-Lite_depth_desc_greedy.jsonl
test -f "$PROG" || { echo "[FATAL] programs not found: $PROG"; exit 1; }

source scripts/gpumem_logger.sh
gpumem_start

for REP in rep1 rep2; do
  echo ">>> e11 $REP"
  python -m specguard.eval.execute_refcoco \
    --programs "$PROG" --version refcoco --split testA \
    --timeout 300 --max-samples 99999 --tag "e11_execvar_${REP}"
done
echo "e11 done"

gpumem_stop
