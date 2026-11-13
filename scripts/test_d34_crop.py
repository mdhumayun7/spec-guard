"""D34: ImagePatch must crop the rows of its box. Coordinates are bottom-left origin
(left, lower, right, upper), as in ViperGPT; array rows count from the top, so the box
occupies rows H - upper .. H - lower (cvlab-columbia/viper, image_patch.py).
Fails on the code before D34; passes after. CPU only.
"""
import sys
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from specguard.api.image_patch import ImagePatch  # noqa: E402


class Bus:
    def __init__(self, boxes):
        self.boxes = boxes
        self.last_patch_box = None

    def call(self, name, img, *a):
        if name == "find":
            return self.boxes
        raise AssertionError(name)


H = W = 100
red = lambda p: float(p.cropped_image[0].mean())

# 1. Object in the top part of the picture: array rows 10..30, columns 40..60.
#    Bottom-left box: lower = H - 30 = 70, upper = H - 10 = 90.
img = torch.zeros(3, H, W)
img[0, 10:30, 40:60] = 255.0
root = ImagePatch(img, bus=Bus([(40, 70, 60, 90)]))
assert root.cropped_image is img and (root.left, root.lower, root.right, root.upper) == (0, 0, W, H)
ch = root.find("x")[0]
assert (ch.left, ch.lower, ch.right, ch.upper) == (40, 70, 60, 90)
assert tuple(ch.cropped_image.shape) == (3, 20, 20), tuple(ch.cropped_image.shape)
assert red(ch) == 255.0, f"crop sees the wrong rows: mean red {red(ch)}"

# 2. Nested find: only the top half of the object is red. Inside the 20x20 child, the
#    sub-box covering its top half is, in the child's bottom-left frame, lower 10, upper 20.
img2 = torch.zeros(3, H, W)
img2[0, 10:20, 40:60] = 255.0
ch2 = ImagePatch(img2, bus=Bus([(40, 70, 60, 90)])).find("x")[0]
ch2._bus = Bus([(0, 10, 20, 20)])
g = ch2.find("y")[0]
assert red(g) == 255.0, f"nested crop sees the wrong rows: mean red {red(g)}"
assert (g.left, g.lower, g.right, g.upper) == (40, 80, 60, 90), (g.left, g.lower, g.right, g.upper)

# 3. A box reaching past the image edge is clamped, not wrapped by negative indices.
e = ImagePatch(img, 40, -5, 60, 120)
assert tuple(e.cropped_image.shape) == (3, 100, 20), tuple(e.cropped_image.shape)

# 4. Reported coordinates are unchanged by the fix (B0 and coordinate sorts depend on them).
p = ImagePatch(img, 40, 70, 60, 90)
assert (p.left, p.lower, p.right, p.upper, p.horizontal_center, p.vertical_center) == (40, 70, 60, 90, 50.0, 80.0)
print("D34 CROP TESTS PASSED")
