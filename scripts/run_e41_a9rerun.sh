#!/bin/bash
#SBATCH --job-name=e41_a9r
#SBATCH --gres=shard:48
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=512G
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
# E41 amendment 9: rerun every guard-stopped clip with tracker state on CPU (control passed, job 35008)
IDX=$(python - <<'PY'
import csv, json
ids=[r["clip_id"] for r in csv.DictReader(open("eval/sample_ids/e41_meva_person_labels.csv"))]
g=[json.loads(l)["video"] for l in open("results/e41/e41_sam31_records.jsonl") if str(json.loads(l).get("error") or "").startswith(("MemGuard","MEM_GUARD"))]
assert len(g)==16, f"expected 16 guard-stopped clips, found {len(g)}"
print(" ".join(str(ids.index(v)) for v in g))
PY
) || { echo "[FATAL] index list"; exit 1; }
echo "A9RERUN_INDICES $IDX"
for i in $IDX; do python scripts/e40_video.py --task e41 --model sam3.1 --index $i --evict --tracker-state-cpu --out-suffix _a9rerun; done
gpumem_stop
echo E41_A9RERUN_DONE
