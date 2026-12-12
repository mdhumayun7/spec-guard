"""Offline load check for SAM 3.1 (facebook/sam3.1) on a compute node.

Builds the SAM 3.1 multiplex video predictor with checkpoint_path=None, so the builder
resolves facebook/sam3.1 from the HF cache under HF_HUB_OFFLINE=1, with use_fa3=False.
Then verifies the loaded weights against the checkpoint itself: every checkpoint tensor
must exist in the model under the same name and be equal; model entries absent from the
checkpoint may only be the RoPE buffers freqs_cis_real and freqs_cis_imag, which are
computed at construction. Reports checkpoint SHA-256, load time and peak GPU memory.
"""
import hashlib
import os
import time

import torch
from sam3.model_builder import build_sam3_predictor, download_ckpt_from_hf

ROPE = ("freqs_cis_real", "freqs_cis_imag")


def main():
    assert os.environ.get("HF_HUB_OFFLINE") == "1", "HF_HUB_OFFLINE must be 1"
    t0 = time.time()
    ckpt_path = download_ckpt_from_hf(version="sam3.1")
    print("checkpoint", ckpt_path, flush=True)
    h = hashlib.sha256()
    with open(ckpt_path, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    print("checkpoint_sha256", h.hexdigest(), flush=True)
    torch.cuda.reset_peak_memory_stats()
    pred = build_sam3_predictor(checkpoint_path=None, version="sam3.1", use_fa3=False)
    print("predictor", type(pred).__name__, flush=True)
    print("load_s", round(time.time() - t0, 1), "peak_gb",
          round(torch.cuda.max_memory_allocated() / 1e9, 2), flush=True)
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=True)
    if "model" in ck and isinstance(ck["model"], dict):
        ck = ck["model"]
    sd = pred.model.state_dict()
    absent = [k for k in ck if k not in sd]
    unequal = [k for k in ck if k in sd and not torch.equal(sd[k].detach().cpu().to(ck[k].dtype), ck[k])]
    extra = [k for k in sd if k not in ck]
    extra_bad = [k for k in extra if not k.endswith(ROPE)]
    n_params = sum(p.numel() for p in pred.model.parameters())
    print("ckpt_tensors", len(ck), "model_entries", len(sd), "params", n_params, flush=True)
    print("absent_in_model", len(absent), absent[:5], flush=True)
    print("unequal", len(unequal), unequal[:5], flush=True)
    print("model_only", len(extra), "of_which_not_rope", len(extra_bad), extra_bad[:5], flush=True)
    ok = not absent and not unequal and not extra_bad
    print("SAM31_OFFLINE_LOAD_OK" if ok else "SAM31_OFFLINE_LOAD_FAIL", flush=True)


if __name__ == "__main__":
    main()
