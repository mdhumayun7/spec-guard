#!/bin/bash
#SBATCH --job-name=hum_e17exe
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# Usage: sbatch --gres=shard:40 scripts/run_e17_exec.sh <programs.jsonl> <dev|test>

PROGRAMS=${1:?programs file required}
SET=${2:?set required: dev or test}
EXTRA=${3:-}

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

echo "key=e17_exec programs=${PROGRAMS} set=${SET} extra=${EXTRA:-none} host=$(hostname) job=${SLURM_JOB_ID}"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
[ -f "$PROGRAMS" ] || { echo "[FATAL] $PROGRAMS missing"; exit 1; }
[ -f results/e17/selection.json ] || { echo "[FATAL] selection.json missing"; exit 1; }

python scripts/openref_execute.py --programs "$PROGRAMS" --set "$SET" --timeout 300 $EXTRA
echo "exit=$?"
