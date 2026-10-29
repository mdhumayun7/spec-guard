"""Depth for the modern stack: Depth Anything V2 Large.

Behaviour is inherited unchanged from the legacy wrapper. Only the checkpoint
differs. This is deliberate: the legacy wrapper's sign handling, square-resize
correction, centre statistic and bottom-left box indexing are all load-bearing
and were established against real annotations, not synthetic scenes.

Sign. Depth Anything V2 produces relative INVERSE depth, as MiDaS does: a
larger raw value means NEARER. Verified on 2026-10-29 (job 32875) by comparing
the raw map across the frame on a COCO image through the same code path as
MiDaS: the lower third of the frame, which is floor and therefore nearer, has a
mean of 328.67 against 118.92 for the upper third, the same direction as MiDaS
(1773.56 against 831.99). The inversion in DepthModel.compute_depth and
depth_of_region is therefore correct for this checkpoint unchanged, and no
per-model branch exists here. See docs/experiments.md, "Result of the depth
model verification".

Scale. The two checkpoints occupy different numeric ranges (MiDaS about 434 to
2175, DA-V2 about 3 to 459 on that image). This does not matter: the claim
scope is ordering, not metres, and depth_order, is_behind and is_between_3d
require only monotonicity in true distance.

Licence. DA-V2 Large is CC-BY-NC-4.0; see docs/licences.md. Only the Small
variant of this family is Apache-2.0.

Environment. This wrapper needs transformers >= 4.41 for the depth_anything
architecture and so runs in the specguard environment, not glip_env (D29).
"""
from __future__ import annotations

from specguard.tools.legacy.depth import DepthModel as _LegacyDepthModel

DEFAULT_CHECKPOINT = "depth-anything/Depth-Anything-V2-Large-hf"


class DepthAnythingV2Model(_LegacyDepthModel):
    """Backs compute_depth and the depth primitives on the modern stack."""

    def __init__(self, cfg):
        super().__init__(cfg)
        # cfg wins if it names a checkpoint, so an ablation can sweep variants
        # without editing code; otherwise the modern default applies.
        if not cfg.get("depth_model"):
            self.model_name = DEFAULT_CHECKPOINT
