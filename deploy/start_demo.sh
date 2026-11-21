#!/bin/bash
# Start the Spec-Guard demo service (roadmap Section 16.4).
#   Live, on a GPU node:   srun --partition=gpu --gres=shard:51 --cpus-per-task=8 --mem=64G --time=03:00:00 --pty bash
#                          bash deploy/start_demo.sh [--with-vlm]
#   Offline (no GPU):      bash deploy/start_demo.sh --offline
# Then on the laptop (MobaXterm local terminal): ssh -N -L 7860:<node>:7860 <user>@<login-address>
# and open http://localhost:7860 (health check: http://localhost:7860/health).
# Stop with Ctrl+C and exit the srun session to release the GPU.
module load anaconda3-2024.2
module load cuda-12.8
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate specguard || true
export PATH="/home/mazaveri/.conda/envs/specguard/bin:$PATH"
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
export PYTHONNOUSERSITE=1 HF_HOME=/home/mazaveri/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
export GRADIO_ANALYTICS_ENABLED=False
PORT=${PORT:-7860}
if [[ " $* " != *" --offline "* ]]; then
  python -c "import torch,sys; ok=torch.cuda.is_available(); print('CUDA:',ok, torch.cuda.get_device_name(0) if ok else ''); sys.exit(0 if ok else 1)" \
    || { echo "[FATAL] no GPU: run inside srun with --gres=shard, or use --offline"; exit 1; }
fi
echo "node: $(hostname)   laptop tunnel: ssh -N -L ${PORT}:$(hostname):${PORT} <user>@<login-address>"
python deploy/app.py --port "$PORT" "$@"
