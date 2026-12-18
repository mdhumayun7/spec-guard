#!/bin/bash
#SBATCH --job-name=msad_cc
#SBATCH --gres=shard:28
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=UNLIMITED

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate /home/mazaveri/.conda/envs/specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm results/msad
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
source scripts/gpumem_logger.sh; gpumem_start 10
# D52 follow-up: content check of the MSAD key-to-file mapping (decision rule registered in docs/deviations.md)
D=/home/mazaveri/hpc-prog/humayun/Dessertation/data
MODEL=/home/mazaveri/hf_cache/hub/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
python scripts/dataprep/msad_content_check.py --map-lex $D/msad/meta/msad_svqa_map.csv --map-num $D/msad/meta/msad_svqa_map_numeric.csv \
  --videos $D/msad/videos --category $D/surveillancevqa/github/6_find_normal_abnormal/output/MSAD_qwen_category.json \
  --model $MODEL --ffmpeg-bin /home/mazaveri/.conda/envs/media/bin --out $D/msad/meta/msad_content_check_full.json
chmod 600 $D/msad/meta/msad_content_check_full.json
python -c "import json; d=json.load(open('$D/msad/meta/msad_content_check_full.json')); d.pop('rows'); json.dump(d, open('results/msad/msad_content_check_summary.json','w'), indent=1); print('summary written; verdict', d['verdict'])"
python -c "import torch; print('torch peak GB', round(torch.cuda.max_memory_allocated()/2**30, 2))"
gpumem_stop 2>/dev/null || true
