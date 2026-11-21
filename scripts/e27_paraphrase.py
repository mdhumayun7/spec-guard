#!/usr/bin/env python
"""E27: deterministic paraphrases of OpenRef ordinal expressions, and control C-E27 (a).

Every OpenRef ordinal expression that the E17 template parser reads (scripts/ordinal_template.py)
is rewritten by a fixed grammar into four paraphrases that keep its meaning exactly; no language
model is involved, so the ground truth cannot drift. Variants:
  P0  the original template, e.g. "from left {fifth} column from top {first} peach"
  P1  natural word order, member first:  "the first peach from the top in the fifth column from the left"
  P2  line first, with a comma:          "in the fifth column from the left, the first peach from the top"
  P3  digits and "counting from":        "the 1st peach counting from the top, in the 5th column counting from the left"
  P4  superlatives where the index is 1: "the topmost peach of the fifth column from the left"
One-clause expressions ("from left {second} bottle") have the matching one-clause forms.
Excluded, as registered: expressions the E17 parser does not read (3 on test) and expressions whose
second clause names a row or column (1 on dev, 0 on test).

Control C-E27 (a): an inverse parser, written independently for each variant, recovers the noun
and the (side, index, unit) clauses of the template from every paraphrase; any mismatch aborts.
No paraphrase contains the template's braces, so none can be read by the E17 parser.

Outputs: eval/sample_ids/openref_e27_test.jsonl (every eligible test sample x P0 to P4) and
eval/sample_ids/openref_e27_dev.jsonl (the first 30 two-clause and first 10 one-clause eligible dev
samples x P0 to P4, for the dev control only). The check runs on every eligible dev and test sample.
Usage: python scripts/e27_paraphrase.py
"""
import hashlib
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from ordinal_template import parse  # noqa: E402

WORDS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth",
         "eleventh", "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth",
         "eighteenth", "nineteenth", "twentieth"]
W2N = {w: i + 1 for i, w in enumerate(WORDS)}
SUP = {"left": "leftmost", "right": "rightmost", "top": "topmost", "bottom": "bottommost"}
SUP_LINE = {("row", "top"): "top", ("row", "bottom"): "bottom",
            ("column", "left"): "leftmost", ("column", "right"): "rightmost"}
SIDES = "left|right|top|bottom"
VARIANTS = ["P0", "P1", "P2", "P3", "P4"]


def word(k):
    return WORDS[k - 1]


def digit(k):
    suf = "th" if 10 <= k % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(k % 10, "th")
    return f"{k}{suf}"


def render(t, v, original):
    noun, cl = t["noun"], t["clauses"]
    if v == "P0":
        return original
    if len(cl) == 1:
        (s, k, _), = cl
        return {"P1": f"the {word(k)} {noun} from the {s}",
                "P2": f"counting from the {s}, the {word(k)} {noun}",
                "P3": f"the {digit(k)} {noun} counting from the {s}",
                "P4": (f"the {SUP[s]} {noun}" if k == 1 else f"the {noun} that is {word(k)} from the {s}")}[v]
    (s1, k1, u1), (s2, k2, _) = cl
    if v == "P1":
        return f"the {word(k2)} {noun} from the {s2} in the {word(k1)} {u1} from the {s1}"
    if v == "P2":
        return f"in the {word(k1)} {u1} from the {s1}, the {word(k2)} {noun} from the {s2}"
    if v == "P3":
        return f"the {digit(k2)} {noun} counting from the {s2}, in the {digit(k1)} {u1} counting from the {s1}"
    member = f"the {SUP[s2]} {noun}" if k2 == 1 else f"the {word(k2)} {noun} from the {s2}"
    line = f"the {SUP_LINE[(u1, s1)]} {u1}" if k1 == 1 else f"the {word(k1)} {u1} from the {s1}"
    return f"{member} of {line}"


# ---- inverse parsers, one per variant, written against the surface forms above ----
WD = "|".join(WORDS)
NUMD = r"\d+(?:st|nd|rd|th)"
INV_SUP = {v: k for k, v in SUP.items()}
INV_SUP_LINE = {(u, v): s for (u, s), v in SUP_LINE.items()}


def dnum(x):
    return int(re.match(r"\d+", x).group())


def inverse(text, v):
    """Returns {"noun", "clauses"} recovered from a paraphrase, or None."""
    one = {
        "P1": (rf"^the ({WD}) (.+) from the ({SIDES})$", lambda m: (m[2], [(m[3], W2N[m[1]], None)])),
        "P2": (rf"^counting from the ({SIDES}), the ({WD}) (.+)$", lambda m: (m[3], [(m[1], W2N[m[2]], None)])),
        "P3": (rf"^the ({NUMD}) (.+) counting from the ({SIDES})$", lambda m: (m[2], [(m[3], dnum(m[1]), None)])),
    }
    two = {
        "P1": (rf"^the ({WD}) (.+) from the ({SIDES}) in the ({WD}) (row|column) from the ({SIDES})$",
               lambda m: (m[2], [(m[6], W2N[m[4]], m[5]), (m[3], W2N[m[1]], None)])),
        "P2": (rf"^in the ({WD}) (row|column) from the ({SIDES}), the ({WD}) (.+) from the ({SIDES})$",
               lambda m: (m[5], [(m[3], W2N[m[1]], m[2]), (m[6], W2N[m[4]], None)])),
        "P3": (rf"^the ({NUMD}) (.+) counting from the ({SIDES}), in the ({NUMD}) (row|column) counting from the ({SIDES})$",
               lambda m: (m[2], [(m[6], dnum(m[4]), m[5]), (m[3], dnum(m[1]), None)])),
    }
    if v in ("P1", "P2", "P3"):
        for table in (two, one):
            pat, f = table[v]
            m = re.match(pat, text)
            if m:
                noun, cl = f(m)
                return {"noun": noun, "clauses": cl}
        return None
    if v == "P4":
        m = re.match(r"^(.+) of the (.+)$", text)
        if m:                                     # two-clause
            mem, line = m[1], m[2]
            ml = re.match(rf"^(top|bottom|leftmost|rightmost) (row|column)$", line)
            if ml:
                line_cl = (INV_SUP_LINE[(ml[2], ml[1])], 1, ml[2])
            else:
                ml = re.match(rf"^({WD}) (row|column) from the ({SIDES})$", line)
                if not ml:
                    return None
                line_cl = (ml[3], W2N[ml[1]], ml[2])
            mm = re.match(rf"^the (leftmost|rightmost|topmost|bottommost) (.+)$", mem)
            if mm:
                return {"noun": mm[2], "clauses": [line_cl, (INV_SUP[mm[1]], 1, None)]}
            mm = re.match(rf"^the ({WD}) (.+) from the ({SIDES})$", mem)
            if mm:
                return {"noun": mm[2], "clauses": [line_cl, (mm[3], W2N[mm[1]], None)]}
            return None
        mm = re.match(rf"^the (leftmost|rightmost|topmost|bottommost) (.+)$", text)
        if mm:
            return {"noun": mm[2], "clauses": [(INV_SUP[mm[1]], 1, None)]}
        mm = re.match(rf"^the (.+) that is ({WD}) from the ({SIDES})$", text)
        if mm:
            return {"noun": mm[1], "clauses": [(mm[3], W2N[mm[2]], None)]}
        return None
    return None


def eligible(t):
    return t is not None and all(k <= len(WORDS) for _, k, _ in t["clauses"]) and \
        (len(t["clauses"]) == 1 and t["clauses"][0][2] is None or
         len(t["clauses"]) == 2 and t["clauses"][0][2] in ("row", "column") and t["clauses"][1][2] is None)


def build(set_):
    rows = [json.loads(l) for l in open(REPO / f"eval/sample_ids/openref_e17_{set_}.jsonl")]
    out, n_ord, n_excl, n_checked = [], 0, 0, 0
    for r in rows:
        if r["category"] != "ordinal":
            continue
        n_ord += 1
        t = parse(r["expression"])
        if not eligible(t):
            n_excl += 1
            continue
        tmpl = {"noun": t["noun"], "clauses": [tuple(c) for c in t["clauses"]]}
        for v in VARIANTS:
            text = render(t, v, r["expression"])
            if v != "P0":
                back = inverse(text, v)
                assert back is not None and back["noun"] == tmpl["noun"] and \
                    [tuple(c) for c in back["clauses"]] == tmpl["clauses"], (r["id"], v, text, back, tmpl)
                assert "{" not in text and parse(text) is None, (r["id"], v, text)
                n_checked += 1
            out.append({**r, "id": f"{r['id']}#{v}", "orig_id": r["id"], "variant": v, "expression": text,
                        "template": {"noun": tmpl["noun"], "clauses": [list(c) for c in tmpl["clauses"]]}})
    return out, n_ord, n_excl, n_checked


def main():
    for set_ in ("dev", "test"):
        rows, n_ord, n_excl, n_checked = build(set_)
        n_orig = len(rows) // len(VARIANTS)
        if set_ == "dev":
            two = [r["orig_id"] for r in rows if r["variant"] == "P0" and len(r["template"]["clauses"]) == 2][:30]
            one = [r["orig_id"] for r in rows if r["variant"] == "P0" and len(r["template"]["clauses"]) == 1][:10]
            keep = set(two + one)
            rows = [r for r in rows if r["orig_id"] in keep]
        dest = REPO / f"eval/sample_ids/openref_e27_{set_}.jsonl"
        dest.write_text("".join(json.dumps(r) + "\n" for r in rows))
        sha = hashlib.sha256(dest.read_bytes()).hexdigest()
        print(f"{set_}: ordinal {n_ord}, excluded {n_excl}, eligible {n_orig}, paraphrases checked {n_checked}, "
              f"manifest rows {len(rows)} -> {dest.relative_to(REPO)} sha256 {sha[:12]}")
    ex = [json.loads(l) for l in open(REPO / "eval/sample_ids/openref_e27_test.jsonl")][:5]
    for r in ex:
        print(f"  {r['variant']}: {r['expression']}")
    print("C-E27(a) passed")


if __name__ == "__main__":
    main()
