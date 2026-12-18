#!/bin/bash
#SBATCH --job-name=msad_ccr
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
# Repeatability check of the D52 content check (same script and settings, separate outputs)
D=/home/mazaveri/hpc-prog/humayun/Dessertation/data
MODEL=/home/mazaveri/hf_cache/hub/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
python scripts/dataprep/msad_content_check.py --map-lex $D/msad/meta/msad_svqa_map.csv --map-num $D/msad/meta/msad_svqa_map_numeric.csv \
  --videos $D/msad/videos --category $D/surveillancevqa/github/6_find_normal_abnormal/output/MSAD_qwen_category.json \
  --model $MODEL --ffmpeg-bin /home/mazaveri/.conda/envs/media/bin --out $D/msad/meta/msad_content_check_full_repeat.json
chmod 600 $D/msad/meta/msad_content_check_full_repeat.json
python -c "import json; d=json.load(open('$D/msad/meta/msad_content_check_full_repeat.json')); d.pop('rows'); json.dump(d, open('results/msad/msad_content_check_summary_repeat.json','w'), indent=1); print('summary written; verdict', d['verdict'])"
gpumem_stop 2>/dev/null || true
python - <<'PY'
import json
D = "/home/mazaveri/hpc-prog/humayun/Dessertation/data/msad/meta/"
a = json.load(open(D + "msad_content_check_full.json")); b = json.load(open(D + "msad_content_check_full_repeat.json"))
A = {r["key"]: r for r in a["rows"]}; B = {r["key"]: r for r in b["rows"]}
same_files = all(A[k][f] == B[k][f] for k in A for f in ("lex", "num", "rand"))
md = max(abs(A[k][s] - B[k][s]) for k in A for s in ("s_lex", "s_num", "s_rand"))
out = dict(keys_equal=set(A) == set(B), same_files=same_files, max_abs_score_diff=round(md, 6),
           verdict_first=a["verdict"], verdict_repeat=b["verdict"], verdict_equal=a["verdict"] == b["verdict"])
json.dump(out, open("results/msad/msad_content_check_repeat_compare.json", "w"), indent=1); print("REPEAT_COMPARE", out)
PY
