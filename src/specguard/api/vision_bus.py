"""Module bus: a single dispatch point between generated programs and the models.

`ModuleBus.call(name, *args)` routes an API call (find, simple_query, ...) to the
registered implementation. Two backends:

- **real**: lazily loads GLIP / X-VLM / BLIP-2 / MiDaS / text-LLM (GPU + weights).
- **mock**: deterministic CPU stand-ins so the smoke path and unit tests run with
  no GPU and no downloaded weights. Mocks are clearly marked and never used for
  reported numbers.

The official repo uses a producer-consumer multiprocessing bus; we start
single-process (correctness first) and can add batching later without changing the
program-facing API.
"""
from __future__ import annotations

import logging
from collections.abc import Callable

logger = logging.getLogger(__name__)


class ModuleBus:
    def __init__(self, cfg=None, mock: bool = False):
        self.cfg = cfg
        self.mock = mock
        self._handlers: dict[str, Callable] = {}
        self._loaded: dict[str, object] = {}
        # E1 oracle ablation. These stay None unless enable_oracle() is called,
        # so ground truth cannot reach a scored run by accident.
        self.oracle_gt = None          # (x1, y1, x2, y2), top-left origin
        self.oracle_H = None           # image height, for the patch flip
        self.last_patch_box = None     # set by ImagePatch before each bus call
        self.last_patch_boxes = None   # list form, for best_image_match
        self.oracle_calls = 0
        if mock:
            self._register_mocks()
        else:
            self._register_real()


    # ------------------------------------------------------------------ E1
    def enable_oracle(self):
        """Replace verify_property / best_text_match with ground-truth oracles.

        LEAKS GROUND TRUTH. Diagnostic upper bound only — never a reported
        accuracy. Called only under an explicit --oracle flag.
        """
        def _iou(a, b):
            ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
            ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
            inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
            ua = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
            return inter / ua if ua > 0 else 0.0

        def _hit():
            b, gt, H = self.last_patch_box, self.oracle_gt, self.oracle_H
            if b is None or gt is None or H is None:
                return False
            # ImagePatch is bottom-left origin; undo the flip exactly as
            # execute_refcoco.py does before comparing against gt_xyxy.
            pred = (b[0], H - b[3], b[2], H - b[1])
            return _iou(pred, gt) >= 0.5

        def _oracle_verify(image, obj, prop):
            self.oracle_calls += 1
            return _hit()

        def _oracle_best_text(image, opts, prefix=None):
            self.oracle_calls += 1
            return opts[0] if opts else ""

        def _oracle_best_image(images, content):
            """Index of the candidate whose box best matches ground truth.
            Perfect selection over the candidate set the program produced."""
            self.oracle_calls += 1
            boxes, gt, H = self.last_patch_boxes, self.oracle_gt, self.oracle_H
            if not boxes or gt is None or H is None:
                return 0
            best_i, best_v = 0, -1.0
            for i, b in enumerate(boxes):
                pred = (b[0], H - b[3], b[2], H - b[1])
                v = _iou(pred, gt)
                if v > best_v:
                    best_i, best_v = i, v
            return best_i

        self.register("verify_property", _oracle_verify)
        self.register("best_text_match", _oracle_best_text)
        self.register("best_image_match", _oracle_best_image)
        logger.warning("E1 ORACLE ACTIVE: verify_property returns IoU>=0.5 "
                       "against ground truth. Diagnostic bound, NOT a result.")

    def call(self, name: str, *args):
        if name not in self._handlers:
            raise KeyError(f"No handler registered for module call '{name}'")
        return self._handlers[name](*args)

    def register(self, name: str, fn: Callable) -> None:
        self._handlers[name] = fn

    # ------------------------------------------------------------------ mocks
    def _register_mocks(self):
        """Deterministic CPU mocks. NOT for reported numbers."""
        import numpy as np

        def _center_box(image):
            _, h, w = image.shape
            return [(int(w * 0.25), int(h * 0.25), int(w * 0.75), int(h * 0.75))]

        self.register("find", lambda image, obj: _center_box(image))
        self.register("verify_property", lambda image, obj, prop: True)
        self.register("best_text_match", lambda image, opts, prefix=None: opts[0] if opts else "")
        self.register("best_image_match", lambda images, content: 0)
        self.register("simple_query", lambda image, q=None: "mock-answer")
        self.register("compute_depth", lambda image: float(np.median(np.asarray(image))))
        self.register("llm_query", lambda q, long_answer=True: "mock-llm-answer")
        self.register("select_answer", lambda info, question, options: 0)
        logger.warning("ModuleBus running with MOCK modules — results are NOT valid for reporting.")

    # ------------------------------------------------------------------ real
    def _register_real(self):
        """Dispatch to the legacy or the modern perception stack.

        cfg["stack"] selects it and defaults to "legacy", so every command and
        job script written before the modern stack existed behaves exactly as
        before. The D10 fallbacks are shared by both paths.
        """
        stack = self.cfg.get("stack", "legacy")
        if stack == "modern":
            self._register_modern()
        elif stack == "vlm":
            self._register_vlm()
        else:
            self._register_legacy()
        self._register_d10_fallbacks()

    def _register_d10_fallbacks(self):
        # D10: neutral fallbacks for the text-answering calls we do not load
        # (BLIP-2-XXL and an 8B text LLM are out of scope for the grounding task).
        # Without these, a program calling simple_query/llm_query raises KeyError and
        # its failure is attributable to OUR configuration rather than to the program.
        # Returning "" lets such programs run to completion and fail, if they fail,
        # on the return type alone — which is what we are actually measuring.
        # Grounding cannot be answered by a string, so this concedes nothing.
        for _name in ("simple_query", "llm_query", "select_answer"):
            if _name not in self._handlers:
                self.register(_name, lambda *a, **k: "")
                logger.warning("D10: '%s' unhandled -> neutral empty-string fallback.", _name)

    def _register_modern(self):
        """SAM 3 for find, SigLIP 2 for the attribute calls, Depth Anything V2
        for depth. Needs transformers 5.x, so the specguard environment (D29).
        Imported on first use, like the legacy path."""
        from specguard.tools.modern.depth import DepthAnythingV2Model
        from specguard.tools.modern.sam3 import SAM3Model
        from specguard.tools.modern.siglip2 import SigLIP2Model

        lm = self.cfg.load_models

        if lm.get("glip", False):          # same flag: "load a detector"
            d = SAM3Model(self.cfg)
            self.register("find", d.find)
            self.register("exists", d.exists)
            self._loaded["sam3"] = d
        if lm.get("clip", False):          # same flag: "load an attribute model"
            v = SigLIP2Model(self.cfg)
            self.register("verify_property", v.verify_property)
            self.register("best_text_match", v.best_text_match)
            self.register("best_image_match", v.best_image_match)
            self._loaded["siglip2"] = v
        if lm.get("depth", False):
            z = DepthAnythingV2Model(self.cfg)
            self.register("compute_depth", z.compute_depth)
            self._loaded["depth"] = z
        logger.info("Modern stack registered: %s", sorted(self._loaded))

    def _register_vlm(self):
        """E6 (D35): the modern stack with find() and exists() answered by
        Qwen3-VL-8B-Instruct instead of SAM 3. SigLIP 2 and Depth Anything are
        registered exactly as in the modern stack. SAM 3 is constructed there but
        never called, so it never loads (lazy load)."""
        from specguard.tools.modern.qwen3vl_find import Qwen3VLFind

        self._register_modern()
        if self.cfg.load_models.get("glip", False):
            f = Qwen3VLFind(self.cfg)
            self.register("find", f.find)
            self.register("exists", f.exists)
            self._loaded.pop("sam3", None)
            self._loaded["qwen3vl_find"] = f
        logger.info("VLM stack registered: %s", sorted(self._loaded))

    def _register_legacy(self):
        """Lazily wire the 2021-22 models based on cfg.load_models. Imported on
        first use so that importing this module never requires torch/GPU."""
        from specguard.tools.legacy import (  # noqa: F401
            blip2, clip_vlm, codegen, depth, glip, text_llm, xvlm,
        )

        lm = self.cfg.load_models

        if lm.get("glip", False):
            g = glip.GLIPModel(self.cfg)
            self.register("find", g.find)
            self._loaded["glip"] = g
        if lm.get("xvlm", False):
            x = xvlm.XVLMModel(self.cfg)
            self.register("verify_property", x.verify_property)
            self.register("best_text_match", x.best_text_match)
            self.register("best_image_match", x.best_image_match)
            self._loaded["xvlm"] = x
        elif lm.get("clip", False):
            # DEVIATION D9: CLIP substitutes for X-VLM on verify_property /
            # best_text_match / best_image_match. See models/clip_vlm.py.
            c = clip_vlm.CLIPModel_(self.cfg)
            self.register("verify_property", c.verify_property)
            self.register("best_text_match", c.best_text_match)
            self.register("best_image_match", c.best_image_match)
            self._loaded["clip"] = c
            logger.warning("Using CLIP for verify_property/best_match (D9): X-VLM not built.")
        if lm.get("blip2", False):
            b = blip2.BLIP2Model(self.cfg)
            self.register("simple_query", b.simple_query)
            self._loaded["blip2"] = b
        if lm.get("depth", False):
            d = depth.DepthModel(self.cfg)
            self.register("compute_depth", d.compute_depth)
            self._loaded["depth"] = d
        if lm.get("llm_qa", False):
            t = text_llm.TextLLM(self.cfg)
            self.register("llm_query", t.llm_query)
            self.register("select_answer", t.select_answer)
            self._loaded["llm_qa"] = t

