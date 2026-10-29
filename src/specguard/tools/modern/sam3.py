"""Detector for the modern stack: SAM 3.1, backing find() and exists().

Contract. Identical to the legacy GLIP wrapper: find(image, object_name) takes
a CHW float RGB tensor and returns [(left, lower, right, upper), ...] in the
BOTTOM-LEFT origin convention used throughout this repo and by the RefCOCO
evaluator, ordered by detector confidence, highest first. last_scores holds the
matching scores. Everything after the model call - minimum-area filter,
coordinate flip, sort, optional NMS, optional cap - is the legacy code path,
reused here rather than reimplemented, so that any difference in E7 comes from
the detector and not from post-processing.

Boxes, not masks. Sam3Processor.post_process_object_detection returns
(top_left_x, top_left_y, bottom_right_x, bottom_right_y) boxes with scores,
the same shape GLIP produces, so no mask-to-box conversion is needed on this
path. post_process_instance_segmentation is available from the same forward
pass and yields masks whose tight bounding boxes are usually tighter than the
COCO-style boxes RefCOCO is annotated with; box_source="mask" selects that path
so the difference can be measured rather than assumed. The default is the
predicted boxes.

Threshold. SAM 3's post-processing defaults to 0.3; GLIP used 0.2, a value
tuned by sweep (D8). The two scores are not on the same scale and the SAM
threshold must be swept on val before any test number is produced.

Environment. Needs the sam3 architecture from transformers >= 5.x, so this runs
in the specguard environment, not glip_env (D29).
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

DEFAULT_CHECKPOINT = "facebook/sam3"


class SAM3Model:
    def __init__(self, cfg):
        self.cfg = cfg
        self.device = cfg.get("device", "cuda:0")
        self.model_name = cfg.get("detector_model") or DEFAULT_CHECKPOINT
        self.threshold = float(cfg.get("detect_thresholds", {}).get("sam3", 0.3))
        self.box_source = cfg.get("sam3_box_source", "box")  # "box" | "mask"
        self.mask_threshold = float(cfg.get("sam3_mask_threshold", 0.5))
        # Same knobs as the legacy wrapper, same defaults (D12: both off).
        self.crop_larger_margin = bool(cfg.get("crop_larger_margin", False))
        self.min_area_ratio = float(cfg.get("ratio_box_area_to_image_area", 0.0))
        self.max_detections = int(cfg.get("max_detections", 0))
        self.nms_iou = float(cfg.get("find_nms_iou", 0.0))
        self.last_scores = []
        self._model = None
        self._proc = None

    def _lazy_load(self):
        if self._model is not None:
            return
        import torch
        from transformers import Sam3Model, Sam3Processor

        self._proc = Sam3Processor.from_pretrained(self.model_name)
        self._model = Sam3Model.from_pretrained(self.model_name).to(self.device).eval()
        self._torch = torch
        logger.info("SAM 3 loaded: %s on %s (threshold %.2f, box_source %s)",
                    self.model_name, self.device, self.threshold, self.box_source)

    @staticmethod
    def _to_pil(image):
        import numpy as np
        from PIL import Image

        arr = image
        if hasattr(arr, "detach"):
            arr = arr.detach().cpu().numpy()
        arr = np.asarray(arr)
        if arr.ndim != 3 or arr.shape[0] != 3:
            raise ValueError(f"find() expects a CHW 3-channel tensor, got {tuple(arr.shape)}")
        arr = arr.transpose(1, 2, 0)
        if arr.dtype != np.uint8:
            if arr.max() <= 1.0:
                arr = arr * 255.0
            arr = arr.clip(0, 255).astype(np.uint8)
        return Image.fromarray(arr)

    def _detect(self, pil, phrase):
        """Returns (boxes_xyxy_top_left, scores) at original image resolution."""
        import numpy as np

        self._lazy_load()
        W, H = pil.size
        inputs = self._proc(images=pil, text=phrase, return_tensors="pt")
        inputs = {k: (v.to(self.device) if hasattr(v, "to") else v) for k, v in inputs.items()}
        with self._torch.no_grad():
            out = self._model(**inputs)

        if self.box_source == "mask":
            res = self._proc.post_process_instance_segmentation(
                out, threshold=self.threshold, mask_threshold=self.mask_threshold,
                target_sizes=[(H, W)])[0]
            masks, scores = res["masks"], res["scores"]
            boxes = []
            for m in masks:
                m = m.detach().cpu().numpy().astype(bool)
                ys, xs = np.nonzero(m)
                if xs.size == 0:
                    boxes.append((0.0, 0.0, 0.0, 0.0))
                    continue
                boxes.append((float(xs.min()), float(ys.min()),
                              float(xs.max() + 1), float(ys.max() + 1)))
            return np.asarray(boxes, dtype=float).reshape(-1, 4), \
                scores.detach().cpu().numpy()

        res = self._proc.post_process_object_detection(
            out, threshold=self.threshold, target_sizes=[(H, W)])[0]
        return res["boxes"].detach().cpu().numpy(), res["scores"].detach().cpu().numpy()

    def find(self, image, object_name: str):
        """image: CHW float tensor (RGB). Returns [(left, lower, right, upper), ...]."""
        from specguard.tools.legacy.glip import _greedy_nms

        pil = self._to_pil(image)
        W, H = pil.size
        area_img = H * W
        boxes, scores = self._detect(pil, object_name)

        scored = []
        for (x1, y1, x2, y2), sc in zip(boxes, scores):
            if self.crop_larger_margin:
                mw, mh = 0.05 * (x2 - x1), 0.05 * (y2 - y1)
                x1, y1, x2, y2 = x1 - mw, y1 - mh, x2 + mw, y2 + mh
                x1, y1 = max(x1, 0), max(y1, 0)
                x2, y2 = min(x2, W), min(y2, H)
            if (x2 - x1) * (y2 - y1) < self.min_area_ratio * area_img:
                continue
            # top-left origin -> bottom-left origin, exactly as in glip.py
            scored.append(((int(x1), int(H - y2), int(x2), int(H - y1)), float(sc)))

        scored.sort(key=lambda t: t[1], reverse=True)
        if self.nms_iou > 0:
            scored = _greedy_nms(scored, self.nms_iou)
        if self.max_detections > 0:
            scored = scored[: self.max_detections]

        self.last_scores = [sc for _, sc in scored]
        return [b for b, _ in scored]

    def exists(self, image, object_name: str) -> bool:
        return len(self.find(image, object_name)) > 0
