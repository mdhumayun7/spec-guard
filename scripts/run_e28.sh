#!/bin/bash
#SBATCH --job-name=hum_e28
#SBATCH --partition=gpu
#SBATCH --output=outputs/slurm/%x_%j.out
#SBATCH --error=outputs/slurm/%x_%j.err
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=UNLIMITED
# E28 router on eval/sample_ids/openref_e28_<set>.jsonl, one job:
#   1. normaliser (vipergpt env): scripts/e27_normalise.py, frozen E27 prompt, into results/e28/norm
#   2. routing (specguard env, CPU): scripts/e28_route.py writes routes and template programs
#   3. execution of the template programs with live SAM 3 and the E25 primitives (specguard env)
# Route-P rows reuse the frozen C5-G executions of E25 and E27; nothing is generated for them.
# Usage: sbatch --gres=shard:51 scripts/run_e28.sh <dev|test>
SET=${1:?set: dev or test}
MAN=eval/sample_ids/openref_e28_${SET}.jsonl

module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONNOUSERSITE=1
export HF_HOME=/home/mazaveri/hf_cache
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
mkdir -p outputs/slurm results/e28
echo "key=e28 set=${SET} host=$(hostname) job=${SLURM_JOB_ID}"
[ -f "$MAN" ] || { echo "[FATAL] $MAN missing"; exit 1; }
sha256sum "$MAN" prompts/e27_normalise.prompt src/specguard/api/grouping.py scripts/e28_route.py

conda activate vipergpt || true
export PATH="/home/mazaveri/.conda/envs/vipergpt/bin:$PATH"
export PYTHONPATH=/home/mazaveri/hpc-prog/humayun/vipergpt/src
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python scripts/e27_normalise.py --manifest "$MAN" --outdir results/e28/norm || { echo "[FATAL] normaliser failed"; exit 1; }
unset PYTHONPATH

conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok); sys.exit(0 if ok else 1)" \
  || { echo "[FATAL] no GPU"; exit 1; }
python scripts/e28_route.py --manifest "$MAN" || { echo "[FATAL] routing failed"; exit 1; }
PROGS=results/e28/programs/e28_${SET}_template_programs.jsonl
python scripts/openref_execute.py --programs "$PROGS" --set "$SET" --manifest "$MAN" --timeout 300 --primitives grouping
echo "exit=$?"
