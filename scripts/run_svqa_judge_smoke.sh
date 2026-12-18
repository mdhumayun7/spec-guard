#!/bin/bash
#SBATCH --job-name=judge_smk
#SBATCH --gres=shard:16
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=4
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
mkdir -p outputs/slurm results/judge
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
source scripts/gpumem_logger.sh; gpumem_start 10
# D54 smoke test: SVQA judge pipeline check (pass rule registered in docs/deviations.md); no accuracy number
D=/home/mazaveri/hpc-prog/humayun/Dessertation/data
MODEL=/home/mazaveri/hf_cache/hub/models--Qwen--Qwen3.5-4B/snapshots/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a
python scripts/judge/svqa_judge.py --score-dir $D/surveillancevqa/github/10_get_score \
  --test-dir $D/surveillancevqa/github/7_qwen_max_caption_to_qa/split/test_datasets/extracted/test_datasets \
  --model $MODEL --tag smoke_qwen35_4b --thinking-off \
  --full-out $D/surveillancevqa/judge/smoke_qwen35_4b_full.json --summary-out results/judge/svqa_judge_smoke_qwen35_4b.json
gpumem_stop 2>/dev/null || true
