"""Unified program emitter for the hand-written baseline family.

Replaces make_b0_programs.py and make_b0clip_programs.py. Every variant shares
one sampler, one spatial lexicon and one output format, so any difference
between two cells is the template alone.

The emitted programs are scored by execute_refcoco.py unmodified, so every cell
shares the executor, the coordinate convention, the invalid-return-scores-zero
rule, the detector threshold and the IoU threshold with C1-C5.

VARIANTS
  b0        find(query)[0]                          -- the no-program baseline
  b0clip    find(query) -> best_image_match(query)  -- CLIP re-ranks
  b0attr    find(query) -> best_image_match(visual) -- CLIP re-ranks on the
                                                       attribute-only text, i.e.
                                                       what a crop can answer
  b0noun    find(query) -> best_image_match(noun)   -- CLIP re-ranks on the head
                                                       noun only
  b0geom    find(query), spatial queries sorted by coordinate, else [0]

GATE: `b0` must reproduce 54.20 (RefCOCO) / 50.40 (RefCOCO+) and the spatial
partition must be 289/211 and 47/453. If it does not, the sampler has drifted
and no other cell is comparable.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, "src")
from vipergpt_repro.eval.execute_refcoco import load_refcoco  # noqa: E402

# Spatial lexicon, whole-word, case-insensitive. Unchanged since Milestone 3.
# Validated: 289/211 on RefCOCO, 47/453 on RefCOCO+.
SPATIAL = {
    "left", "right", "behind", "front", "above", "below", "under", "underneath",
    "top", "beneath", "next", "beside", "near", "nearest", "closest", "farthest",
    "closer", "between", "around", "middle", "center", "corner", "side", "back",
    "far", "facing", "over", "across",
}

HEAD = '''def execute_command(image) -> ImagePatch:
    image_patch = ImagePatch(image)
    matches = image_patch.find({q!r})
    if not matches: return image_patch
'''

TAILS = {
    "b0":     "    return matches[0]",
    "b0clip": "    return best_image_match(matches, [{q!r}])",
    "b0attr": "    return best_image_match(matches, [{v!r}])",
    "b0noun": "    return best_image_match(matches, [{h!r}])",
    "b0geom": ("    if {sp!r}:\n"
               "        matches.sort(key=lambda p: (p.horizontal_center, p.vertical_center))\n"
               "    return matches[0]"),
}

CALLS = {
    "b0":     ["ImagePatch", "find"],
    "b0clip": ["ImagePatch", "find", "best_image_match"],
    "b0attr": ["ImagePatch", "find", "best_image_match"],
    "b0noun": ["ImagePatch", "find", "best_image_match"],
    "b0geom": ["ImagePatch", "find", "sort"],
}


def tokens(q):
    return [t.strip(".!?,").lower() for t in q.replace(",", " ").split()]


def is_spatial(q):
    return any(t in SPATIAL for t in tokens(q))


def head_noun(q):
    """Last alphabetic token -- the same heuristic sweep_threshold.py uses.
    Reproduced here so the comparison against that measurement is exact."""
    w = [t for t in q.replace(",", " ").split() if t.isalpha()]
    return w[-1] if w else q


STOPWORD = {"the", "a", "an", "of", "on", "in", "at", "to", "is", "with", "by",
            "from", "and", "that", "there"}
PRONOUN = {"us", "me", "you", "him", "her", "them", "it"}


def visual_only(q):
    """Query with spatial language removed: what a cropped patch can plausibly
    answer. 'man in red shirt on the left' -> 'man in red shirt'.

    Prepositions and articles adjacent to a removed token are dropped too, on
    both sides, and viewer-frame pronouns left dangling at the end go with them.
    Without that the result reads as a fragment ('bowl to wine glass') and would
    be a worse prompt than the original, which would confound the experiment.
    """
    toks = q.replace(",", " ").split()
    keep = [t.strip(".!?,").lower() not in SPATIAL for t in toks]

    # widen each removal over adjacent stopwords, both directions
    for i, k in enumerate(keep):
        if k:
            continue
        j = i - 1
        while j >= 0 and keep[j] and toks[j].lower() in STOPWORD:
            keep[j] = False
            j -= 1
        j = i + 1
        while j < len(toks) and keep[j] and toks[j].lower() in STOPWORD:
            keep[j] = False
            j += 1

    out = [t for t, k in zip(toks, keep) if k]
    while out and out[-1].strip(".!?,").lower() in STOPWORD | PRONOUN:
        out.pop()
    while out and out[0].lower() in STOPWORD:
        out.pop(0)
    return " ".join(out).strip() or head_noun(q)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variant", required=True, choices=sorted(TAILS))
    ap.add_argument("--version", default="refcoco", choices=["refcoco", "refcoco+", "refcocog"])
    ap.add_argument("--split", default="testA")
    ap.add_argument("--max-samples", type=int, default=500)
    ap.add_argument("--store", default=os.path.expanduser("~/hpc-prog/humayun/vipergpt_store"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    gt = load_refcoco(os.path.join(a.store, "data"), a.version, a.split)
    gt = gt[: a.max_samples]

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    tail = TAILS[a.variant]
    nsp = 0
    with open(a.out, "w") as f:
        for g in gt:
            q = g["query"]
            sp = is_spatial(q)
            nsp += sp
            body = HEAD.format(q=q) + tail.format(
                q=q, v=visual_only(q), h=head_noun(q), sp=sp)
            f.write(json.dumps({
                "query": q,
                "program": body,
                "is_spatial": sp,
                "parses": True,
                "calls": CALLS[a.variant],
                "n_api": 1,
                "collapsed": False,
                "variant": a.variant,
            }) + "\n")

    print(f"variant {a.variant}  ->  {a.out}")
    print(f"  wrote {len(gt)} programs")
    print(f"  spatial {nsp} / non-spatial {len(gt) - nsp}")
    exp = {"refcoco": (289, 211), "refcoco+": (47, 453)}.get(a.version)
    if exp and a.max_samples == 500:
        ok = (nsp, len(gt) - nsp) == exp
        print(f"  partition gate: {'PASS' if ok else 'FAIL — expected %s' % (exp,)}")
        if not ok:
            sys.exit(1)
    if a.variant != "b0":
        s = json.loads(open(a.out).readline())
        print("  sample program:")
        for line in s["program"].splitlines():
            print("    " + line)


if __name__ == "__main__":
    main()
