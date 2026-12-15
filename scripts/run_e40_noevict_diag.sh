#!/bin/bash
#SBATCH --job-name=e40_ned
#SBATCH --partition=gpu
#SBATCH --gres=shard:68
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
#SBATCH --time=UNLIMITED
#SBATCH --output=outputs/slurm/e40_ned_%j.out
# Diagnostic for amendment 5 (not a result): link 2 SAM 3.1 indices 0-2 without
# eviction, for (1) per-record GPU peak and (2) run-to-run agreement with the
# original records. Output kept separate with suffix _noevictdiag.
set -euo pipefail
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
PY=/home/mazaveri/.conda/envs/sam3v/bin/python
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True HF_HUB_OFFLINE=1
$PY -c "import torch; assert torch.cuda.is_available(), 'NO GPU'; print('GPU OK', torch.cuda.get_device_name(0))"
for i in 0 1 2; do
  $PY scripts/e40_video.py --task link2 --model sam3.1 --index $i --out-suffix _noevictdiag
done
echo E40_NOEVICT_DIAG_DONE
