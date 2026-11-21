#!/usr/bin/env python
"""E28 control C-E28 (a): the template program of the router reproduces the E17 rule S3.

For every OpenRef dev ordinal sample whose template the E17 parser reads, the program text written
by scripts/e28_route.template_program is executed with a stub ImagePatch whose find() returns the
archived SAM 3 noun detections (results/e17/sam3_pass/dev_cands.jsonl, at the frozen tau, detector
order, bottom-left origin) and with the E25 primitives. The selected box must equal S3's box on
every sample, including samples where both select nothing. Dev only.
Usage: python scripts/test_e28_template.py
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))
from specguard.api.grouping import group_lines, order_from  # noqa: E402
from ordinal_template import parse, select  # noqa: E402
from e17_offline import above, nms  # noqa: E402
from e28_route import template_program  # noqa: E402
from test_e25_grouping import P  # noqa: E402


def run(program, patches):
    class Stub:
        def __init__(self, image):
            pass

        def find(self, noun):
            return list(patches)
    ns = {"__builtins__": {"len": len, "min": min}, "ImagePatch": Stub,
          "group_lines": group_lines, "order_from": order_from}
    exec(compile(program, "<template>", "exec"), ns)  # noqa: S102
    return ns["execute_command"](None)


def main():
    sel = json.load(open(REPO / "results/e17/selection.json"))
    tau, alpha, thr = sel["tau"], sel["alpha"], sel["nms"]
    n = agree = both_none = 0
    for line in open(REPO / "results/e17/sam3_pass/dev_cands.jsonl"):
        c = json.loads(line)
        t = parse(c["full"]["text"]) if c["category"] == "ordinal" else None
        if not t:
            continue
        boxes = above(c["noun"], tau)
        s3 = select(t, nms(boxes, thr), alpha)
        res = run(template_program(t), [P(*b, c["H"]) for b in boxes])
        ok = (s3 is None and res is None) or (s3 is not None and res is not None and
                                              all(abs(u - v) < 1e-6 for u, v in zip(s3, res.box())))
        n += 1
        agree += ok
        both_none += s3 is None and res is None
        assert ok, (c["id"], s3, res and res.box(), template_program(t))
    print(f"dev ordinal templates: {n}; template program equals S3 on {agree} (both empty on {both_none})")
    print("C-E28(a) passed")


if __name__ == "__main__":
    main()
