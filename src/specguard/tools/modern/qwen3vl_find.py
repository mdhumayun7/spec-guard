"""find() answered by Qwen3-VL-8B-Instruct: the "vlm" stack (E6, D35).

Contract. Same as SAM3Model.find: takes a CHW float RGB tensor and returns
[(left, lower, right, upper), ...] in the BOTTOM-LEFT origin, in the frame of the
image it was given (a crop, for nested calls). last_scores holds one value per box.

Model call. Checkpoint, prompt, token limit and box parser are imported from the
frozen E17 S1 script (scripts/openref_qwen3vl.py, tag e17-s1-frozen), not copied,
with the find() argument in place of the full expression. Greedy decoding, bfloat16,
as in S1. The model reports boxes in a 0-1000 frame (D31), scaled here by the size
of the image it was given. The image is converted with SAM3Model._to_pil, so the
pixels reach the model exactly as they reach SAM 3.

Rank. Qwen3-VL reports no confidence. Boxes keep the model's output order and the
i-th box gets score 1/(1+i); the post-processing shared with SAM 3 (area filter,
stable sort, optional NMS, optional cap) therefore preserves that order. Whether the
order carries signal is measured in the E6 calibration, not assumed.

Cache. Each (image pixels, argument) pair is generated once. With
cfg["vlm_find_cache"] set, answers are appended to that JSONL file and read back by
later jobs, so every condition sees identical detections. A partial last line is
dropped on load. A lock file refuses a second concurrent user of the same cache.
"""
from __future__ import annotations

import atexit
import hashlib
import importlib.util
import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

_S1_PATH = Path(__file__).resolve().parents[4] / "scripts" / "openref_qwen3vl.py"


def _load_s1():
    spec = importlib.util.spec_from_file_location("openref_qwen3vl_frozen", _S1_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S1 = _load_s1()


def to_bottom_left(boxes_1000, W, H):
    """0-1000 model boxes [x0, y0, x1, y1] (top-left origin) -> bottom-left
    (left, lower, right, upper) integer pixel boxes in a W x H image. Corners are
    ordered, boxes clipped to the image, boxes under one pixel dropped. Input order kept."""
    out = []
    for b in boxes_1000 or []:
        x0, x1 = sorted((b[0] / 1000 * W, b[2] / 1000 * W))
        y0, y1 = sorted((b[1] / 1000 * H, b[3] / 1000 * H))
        x0, x1 = min(max(x0, 0.0), W), min(max(x1, 0.0), W)
        y0, y1 = min(max(y0, 0.0), H), min(max(y1, 0.0), H)
        if x1 - x0 < 1 or y1 - y0 < 1:
            continue
        # top-left origin -> bottom-left origin, as in sam3.py and glip.py
        out.append((int(x0), int(H - y1), int(x1), int(H - y0)))
    return out


class Qwen3VLFind:
    def __init__(self, cfg):
        self.cfg = cfg
        self.device = cfg.get("device", "cuda:0")
        self.model_name = cfg.get("vlm_find_model") or S1.CKPT
        self.min_area_ratio = float(cfg.get("ratio_box_area_to_image_area", 0.0))
        self.max_detections = int(cfg.get("max_detections", 0))
        self.nms_iou = float(cfg.get("find_nms_iou", 0.0))
        self.cache_path = cfg.get("vlm_find_cache")
        self.last_scores, self.last_rec = [], None
        self.n_calls = self.n_cache_hits = self.n_generated = 0
        self.n_unparsed = self.n_hit_max_new = 0
        self._model = self._proc = None
        self._lock = None
        self._acquire_lock()
        self._cache = self._load_cache()

    # ---------------------------------------------------------------- cache
    def _acquire_lock(self):
        if not self.cache_path:
            return
        d = os.path.dirname(self.cache_path)
        if d:
            os.makedirs(d, exist_ok=True)
        lock = self.cache_path + ".lock"
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise RuntimeError(f"vlm_find cache {self.cache_path} is in use ({lock} exists). "
                               "Run one vlm job at a time; if no job is running, remove the lock file.")
        with os.fdopen(fd, "w") as fh:
            fh.write(f"pid={os.getpid()} job={os.environ.get('SLURM_JOB_ID', '-')}\n")
        self._lock = lock
        atexit.register(self.close)

    def close(self):
        if self._lock and os.path.exists(self._lock):
            os.remove(self._lock)
        self._lock = None

    def _load_cache(self):
        cache = {}
        p = self.cache_path
        if not p or not os.path.exists(p):
            return cache
        good, n_bad = [], 0
        with open(p) as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    n_bad += 1      # a line cut by a killed job; the rest is kept
                    continue
                cache[r["key"]] = r
                good.append(line if line.endswith("\n") else line + "\n")
        if n_bad:
            logger.warning("vlm_find cache: dropped %d unreadable line(s)", n_bad)
        with open(p, "w") as fh:
            fh.writelines(good)
        logger.info("vlm_find cache: %d entries from %s", len(cache), p)
        return cache

    @staticmethod
    def _key(pil, object_name):
        import numpy as np
        arr = np.asarray(pil)
        return f"{pil.size[0]}x{pil.size[1]}:{hashlib.sha1(arr.tobytes()).hexdigest()}|{object_name}"

    # ---------------------------------------------------------------- model
    def _lazy_load(self):
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor
        self._proc = AutoProcessor.from_pretrained(self.model_name)
        self._model = AutoModelForImageTextToText.from_pretrained(
            self.model_name, dtype=torch.bfloat16, device_map=self.device).eval()
        logger.info("vlm_find: loaded %s", self.model_name)

    def _generate(self, pil, object_name):
        import torch
        self._lazy_load()
        msgs = [{"role": "user", "content": [
            {"type": "image", "image": pil},
            {"type": "text", "text": S1.PROMPT.format(expr=object_name)}]}]
        inputs = self._proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                                return_dict=True, return_tensors="pt").to(self.device)
        with torch.no_grad():
            out = self._model.generate(**inputs, max_new_tokens=S1.MAX_NEW, do_sample=False)
        gen = out[0][inputs["input_ids"].shape[1]:]
        txt = self._proc.decode(gen, skip_special_tokens=True)
        nb = S1.parse_boxes(txt)
        return {"boxes_1000": nb, "parsed": nb is not None, "n_new_tokens": int(gen.shape[0]),
                "hit_max_new": int(gen.shape[0]) >= S1.MAX_NEW, "raw": txt[:2000]}

    def answer(self, pil, object_name):
        self.n_calls += 1
        key = self._key(pil, object_name)
        rec = self._cache.get(key)
        if rec is not None:
            self.n_cache_hits += 1
        else:
            rec = {"key": key, "arg": object_name, "W": pil.size[0], "H": pil.size[1],
                   **self._generate(pil, object_name)}
            self.n_generated += 1
            self.n_unparsed += int(not rec["parsed"])
            self.n_hit_max_new += int(rec["hit_max_new"])
            self._cache[key] = rec
            if self.cache_path:
                with open(self.cache_path, "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
        self.last_rec = rec
        return rec

    # ---------------------------------------------------------------- API
    def find(self, image, object_name: str):
        """image: CHW float tensor (RGB). Returns [(left, lower, right, upper), ...]."""
        from specguard.tools.legacy.glip import _greedy_nms
        from specguard.tools.modern.sam3 import SAM3Model

        pil = SAM3Model._to_pil(image)
        W, H = pil.size
        rec = self.answer(pil, object_name)
        boxes = to_bottom_left(rec["boxes_1000"], W, H)
        area_img = W * H
        scored = [(b, 1.0 / (1 + i)) for i, b in enumerate(boxes)
                  if (b[2] - b[0]) * (b[3] - b[1]) >= self.min_area_ratio * area_img]
        scored.sort(key=lambda t: t[1], reverse=True)   # stable: output order kept
        if self.nms_iou > 0:
            scored = _greedy_nms(scored, self.nms_iou)
        if self.max_detections > 0:
            scored = scored[: self.max_detections]
        self.last_scores = [sc for _, sc in scored]
        return [b for b, _ in scored]

    def exists(self, image, object_name: str) -> bool:
        return len(self.find(image, object_name)) > 0

    def stats(self):
        return {"model": self.model_name, "calls": self.n_calls, "cache_hits": self.n_cache_hits,
                "generated": self.n_generated, "unparsed": self.n_unparsed,
                "hit_max_new": self.n_hit_max_new, "cache_entries": len(self._cache),
                "cache": self.cache_path}
