#!/bin/bash
#SBATCH --job-name=hum_e38
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# E38: the frozen E28 router on natural ordinal expressions (eval/sample_ids/e38_natural_ordinal.jsonl), one job.
#   1. normaliser (vipergpt env): scripts/e27_normalise.py, frozen E27 prompt, into results/e28/norm
#   2. C5-G Qwen2.5-Coder-7B programs for every row (vipergpt env): the router's route P and comparator
#   3. routing (specguard env, CPU): scripts/e28_route.py, unchanged, writes routes and template programs
#   4. execution with live SAM 3 (tau from results/e17/selection.json, as frozen in E28) and the E25 primitives,
#      COCO images (--image-root): template programs, then C5-G programs
# Nothing in the router, the normaliser prompt, the C5-G prompt or the primitives is changed.
# Usage: sbatch --gres=shard:51 scripts/run_e38.sh
MAN=eval/sample_ids/e38_natural_ordinal.jsonl
STEM=e38_natural_ordinal
STORE=/home/mazaveri/hpc-prog/humayun/vipergpt_store/data
MODEL=Qwen/Qwen2.5-Coder-7B-Instruct
C5G=prompts/api_depth_desc_c5g.prompt
OUTDIR=results/e38/programs

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONNOUSERSITE=1
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm results/e28/norm "$OUTDIR"
echo "key=e38 host=$(hostname) job=${SLURM_JOB_ID}"
[ -f "$MAN" ] || { echo "[FATAL] $MAN missing: run scripts/e38_manifest.py first"; exit 1; }
[ "$(wc -l < "$MAN")" -eq 628 ] || { echo "[FATAL] $MAN does not have 628 rows"; exit 1; }
sha256sum "$MAN" prompts/e27_normalise.prompt "$C5G" src/specguard/api/grouping.py scripts/e28_route.py

# 1-2. normaliser and C5-G generation (vipergpt env)
conda activate vipergpt || true
export PATH="/home/mazaveri/.conda/envs/vipergpt/bin:$PATH"
export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python scripts/e27_normalise.py --manifest "$MAN" --outdir results/e28/norm || { echo "[FATAL] normaliser failed"; exit 1; }
python scripts/openref_codegen.py --model "$MODEL" --prompt "$C5G" --set test --cats natural_ordinal \
    --manifest "$MAN" --batch-size 8 --max-new-tokens 320 --outdir "$OUTDIR" || { echo "[FATAL] generation failed"; exit 1; }
unset PYTHONPATH

# 3-4. routing and execution (specguard env)
conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python scripts/e28_route.py --manifest "$MAN" || { echo "[FATAL] routing failed"; exit 1; }
python scripts/openref_execute.py --programs "results/e28/programs/${STEM}_template_programs.jsonl" --set test \
    --manifest "$MAN" --image-root "$STORE" --timeout 300 --primitives grouping || { echo "[FATAL] template execution failed"; exit 1; }
python scripts/openref_execute.py --programs "$OUTDIR/${STEM}_7B_depth_desc_c5g_greedy_programs.jsonl" --set test \
    --manifest "$MAN" --image-root "$STORE" --timeout 300 --primitives grouping || { echo "[FATAL] C5-G execution failed"; exit 1; }
echo "exit=$?"
