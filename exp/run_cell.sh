#!/bin/bash
#================================================================
#  One runner for every experiment cell.
#
#      sbatch --gres=shard:20 exp/run_cell.sh <programs.jsonl> <dataset> <tag> [--oracle]
#
#  Examples
#      sbatch --gres=shard:20 exp/run_cell.sh exp/programs/b0_refcoco.jsonl refcoco b0_refcoco
#      sbatch --gres=shard:20 exp/run_cell.sh exp/programs/b0clip_refcoco.jsonl refcoco b0clip_refcoco
#      sbatch --gres=shard:20 exp/run_cell.sh outputs/runs/<gen>/programs.jsonl refcoco c5_qwen --oracle
#
#  --oracle LEAKS GROUND TRUTH. Diagnostic bound only, never a reported accuracy.
#  The tag is prefixed with "oracle_" automatically so an oracle run can never be
#  mistaken for a scored one in results/m2_summaries/.
#================================================================
#SBATCH --job-name=cell
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00

set -uo pipefail

PROGRAMS="${1:?usage: run_cell.sh <programs.jsonl> <dataset> <tag> [--oracle]}"
DATASET="${2:?dataset must be refcoco or refcoco+}"
TAG="${3:?tag required}"
ORACLE_FLAG=""
if [[ "${4:-}" == "--oracle" ]]; then
  ORACLE_FLAG="--oracle"
  TAG="oracle_${TAG}"
fi

echo "=== job ${SLURM_JOB_ID:-local} on $(hostname) at $(date) ==="
echo "  programs : $PROGRAMS"
echo "  dataset  : $DATASET"
echo "  tag      : $TAG"
echo "  oracle   : ${ORACLE_FLAG:-no}"

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate glip_env || true
export PATH="/home/mazaveri/.conda/envs/glip_env/bin:$PATH"
export PYTHONNOUSERSITE=1
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
cd /home/mazaveri/hpc-prog/humayun/vipergpt
export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src
mkdir -p outputs/slurm

echo "python: $(which python)"

[ -f diag_gpu.py ] || { echo "[FATAL] diag_gpu.py missing"; exit 1; }
python diag_gpu.py || { echo "[FATAL] torch.cuda.is_available() is False"; exit 1; }
[ -f "$PROGRAMS" ] || { echo "[FATAL] programs file not found: $PROGRAMS"; exit 1; }

python -m vipergpt_repro.eval.execute_refcoco \
    --programs "$PROGRAMS" \
    --version "$DATASET" \
    --split testA \
    --max-samples 500 \
    --timeout 300 \
    $ORACLE_FLAG \
    --tag "$TAG" \
  || { echo "[FATAL] execution failed for $TAG"; exit 1; }

echo "=== finished at $(date) ==="
