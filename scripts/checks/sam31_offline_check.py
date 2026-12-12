"""Offline load check for SAM 3.1 (facebook/sam3.1) on a compute node.

Builds the SAM 3.1 multiplex video predictor through sam3.model_builder.build_sam3_predictor
with HF_HUB_OFFLINE=1 and use_fa3=False, and reports the checkpoint path, its SHA-256, the
parameter count, the load time and peak GPU memory. No video is processed.
"""
import hashlib
import os
import time

import torch
from sam3.model_builder import build_sam3_predictor, download_ckpt_from_hf


def main():
    assert os.environ.get("HF_HUB_OFFLINE") == "1", "HF_HUB_OFFLINE must be 1"
    t0 = time.time()
    ckpt = download_ckpt_from_hf(version="sam3.1")
    print("checkpoint", ckpt, flush=True)
    h = hashlib.sha256()
    with open(ckpt, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    print("checkpoint_sha256", h.hexdigest(), flush=True)
    torch.cuda.reset_peak_memory_stats()
    pred = build_sam3_predictor(checkpoint_path=ckpt, version="sam3.1", use_fa3=False)
    model = getattr(pred, "model", None)
    n = sum(p.numel() for p in model.parameters()) if model is not None else -1
    print("predictor", type(pred).__name__, "params", n, flush=True)
    print("load_s", round(time.time() - t0, 1), "peak_gb",
          round(torch.cuda.max_memory_allocated() / 1e9, 2), flush=True)
    print("SAM31_OFFLINE_LOAD_OK", flush=True)


if __name__ == "__main__":
    main()
