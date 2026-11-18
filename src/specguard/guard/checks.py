"""Spec-Guard checks (docs/specguard_spec.md, written 2026-11-02 before any check was measured).

G1 and G2 are copied unchanged from scripts/specguard_offline.py, which produced every archived
Spec-Guard number; scripts/test_guard_equivalence.py asserts that both give identical decisions
on every archived program. G4 follows the specification; "a patch covering substantially all of
the image" is operationalised as every coordinate within 1 px of the image box, the definition
E21 uses (specification amendment of 2026-11-18). G3 is specified but not implemented.

Each check returns (fires: bool, reason: str). When G1, G2 or G4 fires, the action in the
specification is to return the perception module's top-scoring detection for the full query.
"""
import ast
import re

FIND = re.compile(r"""\.find\(\s*(['"])(.*?)\1""", re.S)
FENCE = re.compile(r"^\s*```")

STOP = {
    "a", "an", "the", "of", "in", "on", "at", "to", "with", "and", "or", "is",
    "are", "was", "were", "be", "being", "been", "that", "this", "these",
    "those", "it", "its", "as", "by", "for", "from", "has", "have", "had",
    "there", "s", "side",
}


def strip_fence(src):
    lines = src.split("\n")
    if lines and FENCE.match(lines[0]):
        lines = lines[1:]
    while lines and lines[-1].strip() == "":
        lines.pop()
    if lines and FENCE.match(lines[-1]):
        lines = lines[:-1]
    return "\n".join(lines)


def norm(tok):
    t = re.sub(r"[^a-z0-9]", "", tok.lower())
    if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
        t = t[:-1]
    return t


def content_words(text):
    return {w for w in (norm(t) for t in text.split()) if w and w not in STOP}


def g1_fires(program):
    """Contract check, from the spec: does not parse, no entry point, or a
    return that cannot yield an ImagePatch."""
    src = strip_fence(str(program))
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return True, "does not parse"
    fn = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "execute_command":
            fn = node
            break
    if fn is None:
        return True, "no execute_command"
    returns = [n for n in ast.walk(fn) if isinstance(n, ast.Return) and n.value is not None]
    if not returns:
        return True, "no return value"
    bad = 0
    for r in returns:
        v = r.value
        if isinstance(v, ast.Constant) and isinstance(v.value, (str, bool, int, float)):
            bad += 1
        elif isinstance(v, (ast.List, ast.Tuple, ast.Dict, ast.Set)):
            bad += 1
        elif isinstance(v, ast.JoinedStr):
            bad += 1
    if bad == len(returns):
        return True, "every return is a non-patch literal"
    return False, ""


def g2_fires(program, query):
    """Query preservation: content words of the expression absent from every
    find() argument."""
    args = [m.group(2) for m in FIND.finditer(strip_fence(str(program)))]
    if not args:
        return False, ""          # no find call is G1's business, not G2's
    want = content_words(query)
    if not want:
        return False, ""
    got = set()
    for a in args:
        got |= content_words(a)
    missing = want - got
    if missing:
        return True, "missing: " + " ".join(sorted(missing))
    return False, ""


def g4_fires(kind, pred_xyxy, W, H, tol=1.0):
    """Confidence-aware fallback, from the spec: the result is absent, an error, not a patch,
    or a patch covering substantially all of the image (every coordinate of the top-left xyxy
    box within tol px of [0, 0, W, H])."""
    if kind != "patch" or pred_xyxy is None:
        return True, "no patch result" if kind == "patch" else f"result kind {kind}"
    if all(abs(u - v) <= tol for u, v in zip(pred_xyxy, [0, 0, W, H])):
        return True, "whole image"
    return False, ""
