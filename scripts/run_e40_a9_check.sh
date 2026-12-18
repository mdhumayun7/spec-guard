#!/bin/bash
#SBATCH --job-name=e40_a9c
#SBATCH --gres=shard:56
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=768G
#SBATCH --time=UNLIMITED

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate /home/mazaveri/.conda/envs/sam3v || true
export PATH="/home/mazaveri/.conda/envs/sam3v/bin:$PATH"
export PYTHONNOUSERSITE=1
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
source scripts/gpumem_logger.sh; gpumem_start 10
# E40/E41 amendment 5 control: the first three records of each run again with eviction, then the longest E41 clip
python scripts/e40_video.py --task e41 --model sam3.1 --index 70 --evict --out-suffix _repro70
for i in 0 1 2; do python scripts/e40_video.py --task link2 --model sam3.1 --index $i --evict --tracker-state-cpu --out-suffix _a9ctl; done
for i in 0 1 2; do python scripts/e40_video.py --task link2 --model sam3 --index $i --evict --tracker-state-cpu --out-suffix _a9ctl; done
for i in 0 1 2; do python scripts/e40_video.py --task e41 --model sam3.1 --index $i --evict --tracker-state-cpu --out-suffix _a9ctl; done
L=$(python -c "import csv;fr={r['clip_id']:int(r['frames']) for r in csv.DictReader(open('eval/sample_ids/svqa_meva_test_clips_v2.csv'))};ids=[r['clip_id'] for r in csv.DictReader(open('eval/sample_ids/e41_meva_person_labels.csv'))];print(max(range(len(ids)),key=lambda i:fr[ids[i]]))")
echo "longest E41 clip index: $L"
python scripts/e40_video.py --task e41 --model sam3.1 --index $L --evict --tracker-state-cpu --out-suffix _a9long
python scripts/e40_identity_control.py _a9ctl _a9long results/e40/a9_control.json "amendment 9 tracker state on CPU with device-aware helpers"
echo "E40_EVICT_CHECK_DONE"
