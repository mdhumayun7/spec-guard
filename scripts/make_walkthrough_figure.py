#!/usr/bin/env python
"""Pipeline walkthrough figure (fig_walkthrough) from results/walkthrough/walkthrough.json only.

One row per case (route T, absent referent, Spec-Guard accept, Spec-Guard fallback; rule in
scripts/walkthrough_run.py), titled with its query. Columns: execution (the input image with the patches every
find() on the whole image returned); program (normaliser line for the router, then the program text); checks
(for Spec-Guard also the property test, run on the returned patch, and what it found); answer against the
ground truth and Qwen3-VL-8B. Every number and box is read from the JSON; nothing is typed. Stage times are
not drawn: one run includes warm-up and is not representative (cost: fig_cost_accuracy, medians over every
row). Two figures, each laid out in inches for the ACL text width (6.3 in; text 6.5 pt, code 5.8 to 6 pt):
fig_walkthrough_router (cases T, E) and fig_walkthrough_specguard (cases A, F). The program column holds the
program and, for Spec-Guard, the property test; code lines break only at spaces outside string literals. An
answer panel whose boxes cover a small part of the image is cropped around them and labelled "zoomed".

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
Outputs: results/figures/fig_walkthrough_router.{pdf,png}, fig_walkthrough_specguard.{pdf,png}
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
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.api.grouping import group_lines, order_from  # noqa: E402

sys.path.insert(0, str(REPO / "scripts"))
from e30_e31_analyze import iou  # noqa: E402  (the registered scorer's IoU)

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


WIDTH = 6.3                            # ACL text width (in)
FS, CS, TS, HS = 6.5, 6.0, 7.0, 7.4    # text, code, row-title and header sizes (pt)
IMG_H = 1.6                            # tallest image (in)
GAP = 0.12
MX = 0.06                              # side margin, so no frame touches the edge of the figure
GROUPS = (("router", ("T", "E"), "a"), ("specguard", ("A", "F"), "a"))
LETTER = {"T": "a", "E": "b", "A": "a", "F": "b"}


def lh(size):
    return size / 72 * 1.28


def chars(width_in, size, mono):
    return int(width_in * 72 / (size * (0.602 if mono else 0.55)))


def mark(state):
    return {"pass": ("✓", PASS), "fail": ("✗", RED), "info": ("•", MUTED), "route": ("→", BLUE)}[state]


def safe_breaks(line):
    """split points outside string literals: at a space, or just after an opening bracket"""
    out, q = [], None
    for i, ch in enumerate(line):
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == " ":
            out.append(i)
        elif ch in "([":
            out.append(i + 1)
    return out


def wrap_code(code, width):
    """break long lines at a space outside string literals (preferred) or just after an opening bracket;
    nothing is dropped: the control below compares the result with the original, whitespace aside"""
    out = []
    for ln in code.rstrip().split("\n"):
        ln = ln.replace("    ", "  ")
        lead = ln[:len(ln) - len(ln.lstrip())]
        cont = lead + "    "
        cur = ln
        while len(cur) > width:
            ind = len(cur) - len(cur.lstrip())
            cand = [b for b in safe_breaks(cur) if ind < b <= width and len(cur[b:].strip()) > 3]
            spaces = [b for b in cand if cur[b - 1] != "(" and cur[b - 1] != "[" and b < len(cur) and cur[b] == " "]
            if not cand:
                raise ValueError(f"code line cannot be broken outside a string literal within {width} characters: {cur!r}")
            b = (spaces or cand)[-1]
            out.append(cur[:b].rstrip())
            rest = cur[b:]
            cur = cont + (rest[1:] if rest.startswith(" ") else rest)
        out.append(cur)
    assert "".join(out).replace(" ", "") == code.rstrip().replace(" ", "").replace("\n", ""), "wrapping changed the code"
    return out


def layout(cases):
    """column x ranges for one figure, from the widest image of its cases"""
    aspect = max(c["image_size"][0] / c["image_size"][1] for c in cases)
    iw = min(1.3, IMG_H * aspect)
    rest = WIDTH - 2 * MX - 2 * iw - 3 * GAP
    pw = rest * 0.6
    x = MX
    cols = {}
    for k, w in (("prog", pw), ("img", iw), ("chk", rest - pw), ("ans", iw)):
        cols[k] = (x, x + w)
        x += w + GAP
    return cols


def build(c, cols):
    r = c["response"]
    W, H = c["image_size"]
    exe, test, b0 = split_calls(c)
    width = lambda k: cols[k][1] - cols[k][0]
    left = []
    full = [e for e in exe if e["call"] == "find" and e["image_hw"] == [H, W]]
    colour = ["blue", "orange"]
    for k, e in enumerate(full):
        if c["key"] == "T":
            g, tm = c["_grouping"], r["template"]["clauses"]
            left += [f'find("{e["argument"]}"): {e["n_out"]} (white)',
                     f'group_lines: {len(g["lines"])} rows; row {tm[0][1]} blue',
                     f'order_from(row, "{tm[1][0]}")[{tm[1][1] - 1}]: orange']
        else:
            n = e["n_out"]
            left.append(f'find("{e["argument"]}"): {n}' + (f" ({colour[k % 2]})" if n else ""))
    nd = sum(e["call"] == "compute_depth" for e in exe)
    if nd:
        left.append(f"compute_depth(): {nd} patches")
    if c["mode"] == "refcoco":
        left.append("dotted: returned patch")
    left = [(x, FS - 0.5, INK, None, 0) for ln in left for x in textwrap.wrap(ln, chars(width("img"), FS - 0.5, False))]

    wpm = chars(width("prog") - 0.08, CS, True)
    prog = []
    if c["mode"] == "openref":
        prog += [(x, FS, MUTED, None, 0) for x in textwrap.wrap("Normaliser (Qwen2.5-Coder-7B) writes:", chars(width("prog"), FS, False))]
        prog += [(x, CS, INK, MONO, 0.06) for x in wrap_code(r["normalised"], wpm)]
        src = "Template program, written by code (no model):" if r["route"] == "T" else "C5-G program by Qwen2.5-Coder-7B:"
    else:
        src = "C5 program by DeepSeek-Coder-V2-Lite:"
    prog += [(x, FS, MUTED, None, 0) for x in textwrap.wrap(src, chars(width("prog"), FS, False))]
    code = [(x, CS, INK, MONO, 0.05) for x in wrap_code(r["program"], wpm)]
    tcode, thead = [], []
    pt = r.get("property_test") or {}
    if pt.get("code"):
        thead = [("Property test by DeepSeek-Coder-V2-Lite:", FS, MUTED, None, 0)]
        body = "\n".join(l.strip() for l in pt["code"].rstrip().split("\n")[1:])
        tcode = [(x, CS, INK, MONO, 0.05) for x in wrap_code(body, wpm)]

    wc = chars(width("chk") - 0.23, FS, False)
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
        v = sg["Property test (E22)"]
        finds = [e for e in test if e["call"] == "find"]
        why = "; ".join(f'"{e["argument"]}" searched in the returned patch: {e["n_out"]} found' for e in finds)
        items.append(("fail" if v["fires"] else "pass", "Property test", f"{why} ({v['reason']})" if why else v["reason"]))
    items = [(st, textwrap.wrap(lab, wc), textwrap.wrap(why, wc)) for st, lab, why in items]
    if c["mode"] == "refcoco":
        what = "the program's patch" if r["route"] == "program" else "B0, the detector's top box"
    else:
        what = "the program's patch" if r["answer_boxes"] else "empty (no such object)"
    wa = chars(width("ans"), FS - 0.5, False)
    ans = [(x, FS - 0.5, INK, None, 0) for x in textwrap.wrap("Answer: " + what, wa)]
    vb = (r.get("vlm") or {}).get("boxes") or []
    if c["gt"]:
        best = lambda bs: max((iou(b, g) for b in bs for g in c["gt"]), default=0.0)
        extra = [(f"system (blue): IoU {best(r['answer_boxes']):.2f}", INK),
                 (f"Qwen3-VL-8B (green): IoU {best(vb):.2f}", INK)]
    else:
        extra = [("no target in the image", MUTED),
                 (f"system (blue): {len(r['answer_boxes'])} boxes", INK),
                 (f"Qwen3-VL-8B (green): {len(vb)} box{'es' if len(vb) != 1 else ''}", INK)]
    ans += [(x, FS - 0.5, col, None, 0) for t, col in extra for x in textwrap.wrap(t, wa)]
    return left, prog, code, thead, tcode, items, ans


def outcome(c):
    """the row's outcome tag, from the registered scorer's IoU (or an empty answer on a no-target row)"""
    r = c["response"]
    if not c["gt"]:
        ok = not r["answer_boxes"]
    elif c["mode"] == "openref":
        ok = len(r["answer_boxes"]) == len(c["gt"]) and all(max(iou(b, g) for b in r["answer_boxes"]) >= 0.5 for g in c["gt"])
    else:
        ok = bool(r["answer_boxes"]) and iou(r["answer_boxes"][0], c["gt"][0]) >= 0.5
    path = {"T": "route T", "E": "empty answer", "A": "program accepted", "F": "fallback to B0"}[c["key"]]
    return f"{path}, {'correct' if ok else 'wrong'}", ok


def height_of(lines):
    return sum(lh(s) for _, s, _, _, _ in lines)


def items_height(items):
    return sum(lh(FS) * len(lab) + lh(CS) * len(why) + 0.035 for _, lab, why in items)


def zoom_region(c):
    """crop (x0, y0, x1, y1) of the answer panel: the boxes' union with a margin when they cover a small part"""
    W, H = c["image_size"]
    r = c["response"]
    bs = list(c["gt"]) + list(r["answer_boxes"]) + list((r.get("vlm") or {}).get("boxes") or [])
    if not bs:
        return (0, 0, W, H), False
    x0, y0 = min(b[0] for b in bs), min(b[1] for b in bs)
    x1, y1 = max(b[2] for b in bs), max(b[3] for b in bs)
    if (x1 - x0) > 0.35 * W or (y1 - y0) > 0.35 * H:
        return (0, 0, W, H), False
    cw, chh = max(0.35 * W, 2.2 * (x1 - x0)), max(0.35 * H, 2.2 * (y1 - y0))
    cw = chh * W / H if cw / chh < W / H else cw          # keep the image's aspect
    chh = cw * H / W
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    X0 = min(max(cx - cw / 2, 0), W - cw)
    Y0 = min(max(cy - chh / 2, 0), H - chh)
    return (X0, Y0, X0 + cw, Y0 + chh), True


IMAGES = {}


def resolve_images(d):
    """image paths by the runner's own rule (scripts/walkthrough_run.py cases()); the run JSON does not store them"""
    sys.path.insert(0, str(REPO / "deploy"))
    from pipeline import load_config
    from walkthrough_run import cases
    for c in cases(load_config()):
        IMAGES[c["key"]] = c["image"]
        run = next(x for x in d["cases"] if x["key"] == c["key"])
        assert run["id"] == c["id"] and run["query"] == c["query"], (c["key"], run["id"], c["id"])


def draw_group(d, keys, name, prev):
    from PIL import Image
    from matplotlib.lines import Line2D
    cases = [c for c in d["cases"] if c["key"] in keys]
    cols = layout(cases)
    rows = []
    for c in cases:
        W, H = c["image_size"]
        s = min((cols["img"][1] - cols["img"][0]) / W, IMG_H / H)
        left, prog, code, thead, tcode, items, ans = build(c, cols)
        ph = height_of(prog) + height_of(code) + 0.06 + (height_of(thead) + height_of(tcode) + 0.1 if tcode else 0)
        h = max(H * s + 0.05 + height_of(left), ph, items_height(items), H * s + 0.05 + height_of(ans))
        rows.append((c, s, h, left, prog, code, thead, tcode, items, ans))
    head_h, title_h, gap, legend_h = 0.27, 0.22, 0.14, 0.24
    total = head_h + sum(title_h + r[2] + gap for r in rows) + legend_h
    fig = plt.figure(figsize=(WIDTH, total))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, WIDTH); ax.set_ylim(total, 0); ax.axis("off")

    def T(x, y, s, size, colour=INK, family=None, weight="normal", style="normal"):
        ax.text(x, y, s, fontsize=size, color=colour, family=family, fontweight=weight, style=style, va="top", ha="left")

    def lines_at(x, y, lines):
        for t, size, colour, family, ind in lines:
            T(x + ind, y, t, size, colour, family)
            y += lh(size)
        return y

    def box(x, y, s, b, colour, lw, ls="-", z=3, alpha=1.0, off=(0, 0)):
        ax.add_patch(Rectangle((x + (b[0] - off[0]) * s, y + (b[1] - off[1]) * s), (b[2] - b[0]) * s, (b[3] - b[1]) * s,
                               fill=False, ec=colour, lw=lw, ls=ls, zorder=z, alpha=alpha, clip_on=True))

    steps = (("prog", "Program"), ("img", "Execution"), ("chk", "Checks"), ("ans", "Answer"))
    rend = fig.canvas.get_renderer()
    py0, py1 = 0.02, 0.17                                   # header pill, one per column, exactly its width
    pc = (py0 + py1) / 2
    for n, (k, nm) in enumerate(steps, 1):
        x0, x1 = cols[k]
        ax.add_patch(FancyBboxPatch((x0, py0), x1 - x0, py1 - py0, boxstyle="round,pad=0,rounding_size=0.05",
                                    fc="#eef2f7", ec="#d5deea", lw=0.5, zorder=1))
        t = ax.text((x0 + x1) / 2 + 0.07, pc, nm, fontsize=HS, color=INK, fontweight="bold", ha="center", va="center", zorder=3)
        tb = t.get_window_extent(renderer=rend).transformed(ax.transData.inverted())
        cx = tb.x0 - 0.09
        ax.add_patch(Circle((cx, pc), 0.052, fc=INK, ec="none", zorder=3))
        ax.text(cx, pc, str(n), fontsize=5.8, color="white", fontweight="bold", ha="center", va="center", zorder=4)
        if n < len(steps):
            nx0 = cols[steps[n][0]][0]
            ax.annotate("", xy=(nx0 - 0.015, pc), xytext=(x1 + 0.015, pc),
                        arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=0.8, mutation_scale=7, shrinkA=0, shrinkB=0))

    y = head_h
    for i, (c, s, h, left, prog, code, thead, tcode, items, ans) in enumerate(rows):
        r = c["response"]
        W, H = c["image_size"]
        path = prev.get(c["key"]) or c.get("image") or IMAGES.get(c["key"])
        try:
            img = Image.open(path).convert("RGB")
        except Exception as ex:
            if not prev:          # the figure itself never draws a placeholder
                raise SystemExit(f"[FATAL] image of case {c['key']} not readable: {path!r} ({type(ex).__name__})")
            img = Image.new("RGB", (W, H), "#e9e8e4")
        assert img.size[0] * H == img.size[1] * W or prev, (c["key"], img.size, (W, H))   # same image as the run
        f = img.size[0] / W
        t = ax.text(MX, y, f"({LETTER[c['key']]}) {TITLES[c['key']]}:", fontsize=TS, color=INK, fontweight="bold", va="top")
        bb = t.get_window_extent(renderer=fig.canvas.get_renderer()).transformed(ax.transData.inverted())
        T(bb.x1 + 0.06, y, "\u201c" + c["query"] + "\u201d", TS, style="italic")
        tag, ok = outcome(c)
        ax.text(WIDTH - MX - 0.05, y + 0.005, tag, fontsize=FS - 0.5, color="white", fontweight="bold", va="top", ha="right",
                bbox=dict(boxstyle="round,pad=0.25,rounding_size=0.35", fc=PASS if ok else RED, ec="none"))
        y0 = y + title_h
        exe, test, b0 = split_calls(c)
        # execution
        x = cols["img"][0]
        w, hh = W * s, H * s
        ax.imshow(img, extent=(x, x + w, y0 + hh, y0), zorder=1)
        ax.add_patch(Rectangle((x, y0), w, hh, fill=False, ec=FAINT, lw=0.5, zorder=2))
        full = [e for e in exe if e["call"] == "find" and e["image_hw"] == [H, W]]
        for k, e in enumerate(full):
            if c["key"] == "T":
                for bb in e["boxes_bus"]:
                    box(x, y0, s, xyxy(bb, H), "black", 0.9, z=3)
                    box(x, y0, s, xyxy(bb, H), "white", 0.45, z=3)
                g = c["_grouping"]
                for p in g["line"]:
                    box(x, y0, s, xyxy([p.left, p.lower, p.right, p.upper], H), BLUE, 0.9, z=4)
                p = g["pick"]
                box(x, y0, s, xyxy([p.left, p.lower, p.right, p.upper], H), ORANGE, 1.4, z=5)
            else:
                for bb in e["boxes_bus"]:
                    box(x, y0, s, xyxy(bb, H), [BLUE, ORANGE][k % 2], 1.1, z=3 + k)
        if c["mode"] == "refcoco":
            box(x, y0, s, r["program_box"], INK, 1.3, (0, (1, 1.2)), z=6)
        lines_at(x, y0 + hh + 0.05, left)
        # program and property test
        x = cols["prog"][0]
        yy = lines_at(x, y0, prog) + 0.015
        for blk in ([code] + ([tcode] if tcode else [])):
            ch = height_of(blk) + 0.04
            ax.add_patch(FancyBboxPatch((x, yy), cols["prog"][1] - x, ch, boxstyle="round,pad=0,rounding_size=0.04",
                                        fc="#f4f3f0", ec=FAINT, lw=0.5, zorder=0))
            lines_at(x, yy + 0.02, blk)
            yy += ch + 0.04
            if blk is code and tcode:
                yy = lines_at(x, yy, thead) + 0.015
        # checks
        x = cols["chk"][0]
        ax.add_patch(FancyBboxPatch((x, y0 - 0.03), cols["chk"][1] - x, items_height(items) + 0.03,
                                    boxstyle="round,pad=0,rounding_size=0.04", fc="#f7f9fc", ec="#dfe6ef", lw=0.5, zorder=0))
        x += 0.05
        yy = y0
        for state, lab, why in items:
            m, col = mark(state)
            T(x, yy - 0.01, m, 7.5, col, weight="bold")
            for t in lab:
                T(x + 0.13, yy, t, FS); yy += lh(FS)
            for t in why:
                T(x + 0.13, yy, t, CS, MUTED); yy += lh(CS)
            yy += 0.035
        # answer (cropped around the boxes when they are small)
        x = cols["ans"][0]
        (X0, Y0, X1, Y1), zoomed = zoom_region(c)
        sa = min(w / (X1 - X0), hh / (Y1 - Y0))
        crop = img.crop((int(X0 * f), int(Y0 * f), int(X1 * f), int(Y1 * f)))
        aw, ah = (X1 - X0) * sa, (Y1 - Y0) * sa
        ax.imshow(crop, extent=(x, x + aw, y0 + ah, y0), zorder=1)
        ax.add_patch(Rectangle((x, y0), aw, ah, fill=False, ec=FAINT, lw=0.5, zorder=2))
        clip = Rectangle((x, y0), aw, ah, transform=ax.transData)
        before = len(ax.patches)
        for g in c["gt"]:
            box(x, y0, sa, g, "white", 1.8, z=4, off=(X0, Y0))
            box(x, y0, sa, g, "black", 1.8, (0, (2, 2)), z=5, off=(X0, Y0))
        for b in (r.get("vlm") or {}).get("boxes") or []:
            box(x, y0, sa, b, GREEN, 1.3, z=6, off=(X0, Y0))
        for b in r["answer_boxes"]:
            box(x, y0, sa, b, BLUE, 1.4, z=7, off=(X0, Y0))
        for pa in ax.patches[before:]:
            pa.set_clip_path(clip)
        if zoomed:
            T(x + 0.03, y0 + 0.03, "zoomed", FS - 1, "white", weight="bold")
        lines_at(x, y0 + ah + 0.05, ans)
        y = y0 + h + gap
        if i < len(rows) - 1:
            ax.plot([MX, WIDTH - MX], [y - gap / 2, y - gap / 2], color=FAINT, lw=0.4)
    hs = [Line2D([], [], color="black", ls=(0, (2, 2)), lw=1.4, label="ground truth"),
          Line2D([], [], color=BLUE, lw=1.4, label="system answer"),
          Line2D([], [], color=GREEN, lw=1.4, label="Qwen3-VL-8B (S1)")]
    if any(c["mode"] == "refcoco" for c in cases):
        hs.append(Line2D([], [], color=INK, ls=(0, (1, 1.2)), lw=1.4, label="patch the program returned"))
    ax.legend(handles=hs, loc="lower center", ncol=len(hs), frameon=False, fontsize=FS, bbox_to_anchor=(0.5, 0.0),
              bbox_transform=fig.transFigure)
    out = f"fig_walkthrough_{name}" + ("_preview" if prev else "")
    for ext in ("pdf", "png"):
        fig.savefig(REPO / f"results/figures/{out}.{ext}", dpi=300)
    plt.close(fig)
    return out, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", nargs="*", default=[], help="KEY=path to another copy of a case's image")
    ap.add_argument("--capped-ok", action="store_true", help="preview only: accept a run that logged a capped box list")
    a = ap.parse_args()
    prev = dict(x.split("=", 1) for x in a.preview)
    d = json.load(open(SRC))
    assert not a.capped_ok or prev, "--capped-ok is for previews only"
    status = controls(d, a.capped_ok)
    resolve_images(d)
    for name, keys, _ in GROUPS:
        out, h = draw_group(d, keys, name, prev)
        print(f"controls {status}; written results/figures/{out}.{{pdf,png}} ({WIDTH} x {h:.2f} in)")


if __name__ == "__main__":
    main()
