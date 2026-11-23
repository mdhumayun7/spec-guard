#!/usr/bin/env python
"""Pipeline walkthrough figure (fig_walkthrough) from results/walkthrough/walkthrough.json only.

One row per case (route T, absent referent, Spec-Guard accept, Spec-Guard fallback; rule in
scripts/walkthrough_run.py), titled with its query. Columns: execution (the input image with the patches every
find() on the whole image returned); program (normaliser line for the router, then the program text); checks
(for Spec-Guard also the property test, run on the returned patch, and what it found); answer against the
ground truth and Qwen3-VL-8B. Every number and box is read from the JSON; nothing is typed. Stage times are
not drawn: one run includes warm-up and is not representative (cost: fig_cost_accuracy, medians over every
row). Laid out in inches on one canvas for a printed width of 7.2 in (text 5 to 7 pt).

Controls, run before drawing (the script stops if one fails):
  - the run's own control: route and answer equal the archived run for every case;
  - bus boxes convert to the pipeline's boxes: in Spec-Guard cases the returned patch (program_box) is one of
    the logged find() boxes and B0 is the top box of the detector-only find(); for route T, group_lines and
    order_from (src/specguard/api/grouping.py) recomputed on every logged find() box return the recorded
    answer;
  - the calls split into execution (len(trace)), property test and detector-only B0 as the runner states.
Images are read from the paths in the JSON (cluster). --preview maps a case key to another copy of its image
(for example the reduced copies of the public site); boxes are scaled to that copy, and the output is written
as fig_walkthrough_preview so it is never mistaken for the figure.
Usage: python scripts/make_walkthrough_figure.py [--preview T=path E=path ...]
"""
import argparse
import json
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.api.grouping import group_lines, order_from  # noqa: E402

SRC = REPO / "results/walkthrough/walkthrough.json"
INK, MUTED, FAINT = "#1a1a19", "#5c5b55", "#b9b7b0"
BLUE, ORANGE, GREEN, RED, PASS = "#2a78d6", "#eb6834", "#1baf7a", "#c8312b", "#1e7f4f"
MONO = "DejaVu Sans Mono"
plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "ps.fonttype": 42})
TITLES = {"T": "Router, route T", "E": "Router, absent referent", "A": "Spec-Guard accepts", "F": "Spec-Guard falls back"}


class P:  # a patch in bus coordinates (left, lower, right, upper; y from the bottom), as ImagePatch holds it
    def __init__(self, b):
        self.left, self.lower, self.right, self.upper = b
        self.horizontal_center = (self.left + self.right) / 2
        self.vertical_center = (self.lower + self.upper) / 2


def xyxy(b, H):
    return [b[0], H - b[3], b[2], H - b[1]]


def close(a, b, tol=1.0):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))


def split_calls(c):
    n = len(c["response"].get("trace") or [])
    calls = c["calls"]
    exe = calls[:n]
    test, b0 = [], None
    if c["mode"] == "refcoco":
        b0 = calls[-1]
        test = calls[n:-1]
        assert b0["call"] == "find" and b0["argument"] == c["query"], (c["key"], b0)
    else:
        assert len(calls) == n, (c["key"], len(calls), n)
    return exe, test, b0


def controls(d, capped_ok=False):
    for c in d["cases"]:
        assert c["control"]["same_route"] and c["control"]["same_answer_boxes"], c["key"]
        r = c["response"]
        W, H = c["image_size"]
        exe, test, b0 = split_calls(c)
        if c["key"] == "T":
            f = exe[0]
            assert capped_ok or f["n_out"] == len(f["boxes_bus"]), "every box of find() must be logged"
            tmpl = r["template"]["clauses"]
            (s1, i1, u1), (s2, i2, u2) = tmpl
            lines = group_lines([P(b) for b in f["boxes_bus"]], s1)
            p = order_from(lines[i1 - 1], s2)[i2 - 1]
            got = xyxy([p.left, p.lower, p.right, p.upper], H)
            assert capped_ok or close(got, r["answer_boxes"][0]), (got, r["answer_boxes"])
            c["_grouping"] = {"lines": lines, "line": lines[i1 - 1], "pick": p}
        if c["mode"] == "refcoco":
            assert close(xyxy(b0["boxes_bus"][0], H), r["b0_box"]), "B0 = top detection"
            finds = [xyxy(b, H) for e in exe if e["call"] == "find" and e["image_hw"] == [H, W] for b in e["boxes_bus"]]
            assert any(close(b, r["program_box"]) for b in finds), "returned patch = a logged find() box"
    return "passed"


FS, CS, TS = 6.0, 5.2, 6.8           # text, code and title sizes (pt)
COLX = {"img": (0.0, 1.40), "prog": (1.52, 3.80), "chk": (3.92, 5.70), "ans": (5.80, 7.20)}
IMG_H = 1.55                          # tallest image (in)


def lh(size):
    return size / 72 * 1.3


def chars(width_in, size, mono):
    return int(width_in * 72 / (size * (0.60 if mono else 0.52)))


def mark(state):
    return {"pass": ("✓", PASS), "fail": ("✗", RED), "info": ("•", MUTED), "route": ("→", BLUE)}[state]


def wrap_code(code, width):
    out = []
    for ln in code.rstrip().split("\n"):
        ln = ln.replace("    ", "  ")
        lead = ln[:len(ln) - len(ln.lstrip())]
        out += textwrap.wrap(ln, width, subsequent_indent=lead + "    ") or [""]
    return out


def build(c):
    """Every text block of one row, as lists of (text, size, colour, family, indent) lines, per column."""
    r = c["response"]
    W, H = c["image_size"]
    exe, test, b0 = split_calls(c)
    left = []
    full = [e for e in exe if e["call"] == "find" and e["image_hw"] == [H, W]]
    colour = ["blue", "orange"]
    for k, e in enumerate(full):
        if c["key"] == "T":
            g, tm = c["_grouping"], r["template"]["clauses"]
            left += [f'find("{e["argument"]}"): {e["n_out"]} patches (white)',
                     f'group_lines: {len(g["lines"])} rows; row {tm[0][1]} (blue)',
                     f'order_from(row, "{tm[1][0]}")[{tm[1][1] - 1}] (orange)']
        else:
            n = e["n_out"]
            left.append(f'find("{e["argument"]}"): {n} patch{"es" if n != 1 else ""}' + (f" ({colour[k % 2]})" if n else ""))
    if any(e["call"] == "compute_depth" for e in exe):
        left.append(f'compute_depth() on {sum(e["call"] == "compute_depth" for e in exe)} patches')
    if c["mode"] == "refcoco":
        left.append("dotted: the patch returned")
    wl = chars(COLX["img"][1] - COLX["img"][0], CS, False)
    left = [(x, CS, INK, None, 0) for ln in left for x in textwrap.wrap(ln, wl)]

    wp, wpm = chars(COLX["prog"][1] - COLX["prog"][0], FS, False), chars(COLX["prog"][1] - COLX["prog"][0] - 0.08, CS, True)
    prog = []
    if c["mode"] == "openref":
        prog.append(("Normaliser (Qwen2.5-Coder-7B) writes:", FS, MUTED, None, 0))
        prog += [(x, CS, INK, MONO, 0.06) for x in textwrap.wrap(r["normalised"], wpm)]
        src = "Template program, written by code (no model):" if r["route"] == "T" else "C5-G program by Qwen2.5-Coder-7B:"
    else:
        src = "C5 program by DeepSeek-Coder-V2-Lite:"
    prog.append((src, FS, MUTED, None, 0))
    code = [(x, CS, INK, MONO, 0.05) for x in wrap_code(r["program"], wpm)]

    wc, wcm = chars(COLX["chk"][1] - COLX["chk"][0] - 0.12, FS, False), chars(COLX["chk"][1] - COLX["chk"][0] - 0.05, CS - 0.4, True)
    sg = r["spec_guard"]
    items = []
    if c["mode"] == "openref":
        items.append(("route", f"Route {r['route']}", r["route_reason"]))
        v = sg["G1 output contract"]; items.append(("fail" if v["fires"] else "pass", "G1 output contract", v["reason"]))
        v = sg["G2 query preservation in find()"]; items.append(("info" if v["fires"] else "pass", "G2 query preservation", v["reason"]))
    else:
        v = sg["G1 output contract"]; items.append(("fail" if v["fires"] else "pass", "G1 output contract", v["reason"]))
        v = sg["G2 query preservation in find()"]; items.append(("info", "G2 query preservation (reported only)", v["reason"]))
        v = sg["Whole-image rule (G4, E21)"]; items.append(("fail" if v["fires"] else "pass", "Whole-image rule", v["reason"]))
        v = sg["Property test (E22)"]; items.append(("fail" if v["fires"] else "pass", "Property test", v["reason"]))
    test_lines = []
    pt = r.get("property_test") or {}
    if pt.get("code"):
        test_lines += [(x, CS, MUTED, None, 0) for x in textwrap.wrap("Test written by DeepSeek-Coder-V2-Lite, run on the returned patch:", wc + 4)]
        body = "\n".join(l.strip() for l in pt["code"].rstrip().split("\n")[1:])
        test_lines += [(x, CS - 0.4, INK, MONO, 0.04) for x in wrap_code(body, wcm)]
        for e in test:
            if e["call"] == "find":
                test_lines += [(x, CS, BLUE, None, 0.04) for x in textwrap.wrap(f'"{e["argument"]}" searched in the patch: {e["n_out"]} found', wc)]
    if c["mode"] == "refcoco":
        what = "the program's patch (every check passed)" if r["route"] == "program" else "B0, the detector's top box (the property test failed)"
    else:
        what = "the program's patch" if r["answer_boxes"] else "empty, no such object"
    if not c["gt"]:
        what += "; the image has no target"
    ans = [(x, FS, INK, None, 0) for x in textwrap.wrap("Answer: " + what, chars(COLX["ans"][1] - COLX["ans"][0], FS, False))]
    return left, prog, code, items, test_lines, ans, wc


def height_of(lines):
    return sum(lh(s) for _, s, _, _, _ in lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", nargs="*", default=[], help="KEY=path to another copy of a case's image")
    ap.add_argument("--capped-ok", action="store_true", help="preview only: accept a run that logged a capped box list")
    a = ap.parse_args()
    prev = dict(x.split("=", 1) for x in a.preview)
    from PIL import Image
    d = json.load(open(SRC))
    assert not a.capped_ok or prev, "--capped-ok is for previews only"
    status = controls(d, a.capped_ok)

    rows = []
    for c in d["cases"]:
        W, H = c["image_size"]
        s = min((COLX["img"][1] - COLX["img"][0]) / W, IMG_H / H)
        left, prog, code, items, test_lines, ans, wc = build(c)
        item_h = sum(lh(FS) + sum(lh(CS) for _ in textwrap.wrap(why, wc)[:2]) + 0.03 for _, _, why in items)
        h = max(H * s + 0.06 + height_of(left), height_of(prog) + height_of(code) + 0.08,
                item_h + height_of(test_lines), H * s + 0.06 + height_of(ans))
        rows.append((c, s, h, left, prog, code, items, test_lines, ans, wc))
    head_h, title_h, gap, legend_h = 0.22, 0.2, 0.16, 0.25
    total = head_h + sum(title_h + h + gap for *_, h, _, _, _, _, _, _, _ in [(None,) + r[1:2] + (r[2],) + r[3:] for r in rows]) + legend_h
    fig = plt.figure(figsize=(7.2, total))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 7.2); ax.set_ylim(total, 0); ax.axis("off")

    def T(x, y, s, size, colour=INK, family=None, weight="normal", style="normal"):
        ax.text(x, y, s, fontsize=size, color=colour, family=family, fontweight=weight, style=style, va="top", ha="left")

    def lines_at(x, y, lines):
        for t, size, colour, family, ind in lines:
            T(x + ind, y, t, size, colour, family)
            y += lh(size)
        return y

    def image_at(img, x, y, s, W, H):
        w, h = W * s, H * s
        ax.imshow(img, extent=(x, x + w, y + h, y), zorder=1)
        ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=FAINT, lw=0.5, zorder=2))
        return w, h

    def box(x, y, s, b, colour, lw, ls="-", z=3, alpha=1.0):
        ax.add_patch(Rectangle((x + b[0] * s, y + b[1] * s), (b[2] - b[0]) * s, (b[3] - b[1]) * s, fill=False, ec=colour,
                               lw=lw, ls=ls, zorder=z, alpha=alpha))

    for k, name in (("img", "Execution"), ("prog", "Program"), ("chk", "Checks"), ("ans", "Answer")):
        T(COLX[k][0], 0.02, name, 7.2, weight="bold")
    ax.plot([0, 7.2], [head_h - 0.03, head_h - 0.03], color=FAINT, lw=0.6)
    y = head_h
    for i, (c, s, h, left, prog, code, items, test_lines, ans, wc) in enumerate(rows):
        r = c["response"]
        W, H = c["image_size"]
        path = prev.get(c["key"], c.get("image"))
        try:
            img = Image.open(path).convert("RGB")
        except Exception:
            img = Image.new("RGB", (W, H), "#e9e8e4")
        f = img.size[0] / W                                   # a preview copy may be smaller
        T(0, y, f"({i + 1}) {TITLES[c['key']]}", TS, weight="bold")
        T(1.55, y, "“" + c["query"] + "”", TS, style="italic")
        y0 = y + title_h
        exe, test, b0 = split_calls(c)
        # execution
        x = COLX["img"][0]
        w, hh = image_at(img, x, y0, s / f, img.size[0], img.size[1])
        full = [e for e in exe if e["call"] == "find" and e["image_hw"] == [H, W]]
        for k, e in enumerate(full):
            if c["key"] == "T":
                for bb in e["boxes_bus"]:
                    box(x, y0, s, xyxy(bb, H), "white", 0.35, alpha=0.95)
                g = c["_grouping"]
                for p in g["line"]:
                    box(x, y0, s, xyxy([p.left, p.lower, p.right, p.upper], H), BLUE, 0.7, z=4)
                p = g["pick"]
                box(x, y0, s, xyxy([p.left, p.lower, p.right, p.upper], H), ORANGE, 1.3, z=5)
            else:
                for bb in e["boxes_bus"]:
                    box(x, y0, s, xyxy(bb, H), [BLUE, ORANGE][k % 2], 1.0, z=3 + k)
        if c["mode"] == "refcoco":
            box(x, y0, s, r["program_box"], INK, 1.3, (0, (1, 1.2)), z=6)
        lines_at(x, y0 + hh + 0.05, left)
        # program
        x = COLX["prog"][0]
        yy = lines_at(x, y0, prog) + 0.02
        ch = height_of(code) + 0.05
        ax.add_patch(Rectangle((x, yy), COLX["prog"][1] - x, ch, fc="#f4f3f0", ec=FAINT, lw=0.5, zorder=0))
        lines_at(x, yy + 0.025, code)
        # checks
        x = COLX["chk"][0]
        yy = y0
        for state, lab, why in items:
            m, col = mark(state)
            T(x, yy - 0.01, m, 7, col, weight="bold")
            T(x + 0.12, yy, lab, FS)
            yy += lh(FS)
            for t in textwrap.wrap(why, wc)[:2]:
                T(x + 0.12, yy, t, CS, MUTED)
                yy += lh(CS)
            yy += 0.03
        lines_at(x, yy, test_lines)
        # answer
        x = COLX["ans"][0]
        w, hh = image_at(img, x, y0, s / f, img.size[0], img.size[1])
        for g in c["gt"]:
            box(x, y0, s, g, "white", 1.8, z=4)
            box(x, y0, s, g, "black", 1.8, (0, (2, 2)), z=5)
        for b in (r.get("vlm") or {}).get("boxes") or []:
            box(x, y0, s, b, GREEN, 1.2, z=6)
        for b in r["answer_boxes"]:
            box(x, y0, s, b, BLUE, 1.3, z=7)
        lines_at(x, y0 + hh + 0.05, ans)
        y = y0 + h + gap
        if i < len(rows) - 1:
            ax.plot([0, 7.2], [y - gap / 2, y - gap / 2], color=FAINT, lw=0.4)
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], color="black", ls=(0, (2, 2)), lw=1.4, label="ground truth"),
          Line2D([], [], color=BLUE, lw=1.4, label="system answer"),
          Line2D([], [], color=GREEN, lw=1.4, label="Qwen3-VL-8B (S1)"),
          Line2D([], [], color=INK, ls=(0, (1, 1.2)), lw=1.4, label="patch the program returned")]
    ax.legend(handles=hs, loc="lower center", ncol=4, frameon=False, fontsize=6.2, bbox_to_anchor=(0.5, 0.0),
              bbox_transform=fig.transFigure)
    name = "fig_walkthrough_preview" if prev else "fig_walkthrough"
    for ext in ("pdf", "png"):
        fig.savefig(REPO / f"results/figures/{name}.{ext}", dpi=300)
    print(f"controls {status}; written results/figures/{name}.{{pdf,png}}")


if __name__ == "__main__":
    main()
