"""Attribute verification for the modern stack: SigLIP 2 So400m.

Backs verify_property, best_text_match and best_image_match, the three calls
the legacy CLIP wrapper serves under D9. Everything except model loading and
tokenizer padding is inherited unchanged, so E7 compares two encoders through
one code path.

Scoring. The legacy _scores softmaxes image-text logits over the candidate
texts. SigLIP is trained with a sigmoid loss and its logits are calibrated per
pair rather than across a set, but all three call sites are monotone
comparisons - verify_property compares a positive against a negation,
best_text_match takes an argmax, best_image_match takes a maximum - and both
softmax and sigmoid are monotone in the logit. The ordering is therefore
unchanged and no rescoring is introduced.

Padding is not cosmetic. Measured on 2026-10-29 (job 32905) on a ground-truth
person crop from RefCOCO testA:

    padding=True        person -13.674  zebra -14.006  fire hydrant -11.587
    padding=max_length  person -10.226  zebra -15.430  fire hydrant -19.376

Under dynamic padding SigLIP ranks "a photo of a fire hydrant" above "a photo
of a person" on a crop of a person, with no error raised. SigLIP's text tower
is trained on fixed 64-token padded sequences. This wrapper therefore sets
text_padding to "max_length"; the legacy wrapper keeps padding=True, which is
what every Phase 1 number was produced under. Recorded as D30.

Checkpoint. google/siglip2-so400m-patch14-384 declares model_type "siglip" and
carries the fixed-resolution vision tower (conv patch embedding, 729 position
embeddings for 384/14) with the SigLIP 2 text vocabulary of 256000. It is
therefore loaded through AutoModel, which dispatches to SiglipModel;
Siglip2Model expects the NaFlex linear patch embedding and raises a shape
mismatch on this checkpoint.

Environment: the specguard environment, not glip_env (D29).
"""
from __future__ import annotations

import logging

from specguard.tools.legacy.clip_vlm import CLIPModel_ as _LegacyVLM

logger = logging.getLogger(__name__)

DEFAULT_CHECKPOINT = "google/siglip2-so400m-patch14-384"


class SigLIP2Model(_LegacyVLM):
    def __init__(self, cfg):
        super().__init__(cfg)
        if not cfg.get("clip_model"):
            self.model_name = DEFAULT_CHECKPOINT
        # Overrides the legacy default; see the module docstring.
        self.text_padding = cfg.get("text_padding", "max_length")

    def _lazy_load(self):
        if self._model is not None:
            return
        import torch
        from transformers import AutoModel, AutoProcessor

        self._proc = AutoProcessor.from_pretrained(self.model_name)
        self._model = AutoModel.from_pretrained(self.model_name).to(self.device).eval()
        self._dtype = torch.float32
        logger.info("SigLIP 2 loaded: %s on %s (text_padding=%s)",
                    self.model_name, self.device, self.text_padding)
