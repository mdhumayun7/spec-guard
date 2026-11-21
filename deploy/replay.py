"""Replay of archived E28 test rows for the D1 demo (no GPU, no model).

Every value shown comes from files archived by the registered runs; nothing is recomputed except
the per-sample F1, which uses the E17 scorer (scripts/openref_score.py) exactly as e28_analyze.py
does. The SHA-256 of each file is checked against the list written when it was archived
(results/e25, e27 and e28 test_sha256.txt); a mismatch is shown in the UI, not hidden.
"""
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "src"))
from openref_score import score_sample  # noqa: E402

MAN = REPO / "eval/sample_ids/openref_e28_test.jsonl"
FILES = {
    "routes": REPO / "results/e28/e28_test_routes.jsonl",
    "t_prog": REPO / "results/e28/programs/e28_test_template_programs.jsonl",
    "t_exec": REPO / "results/e28/programs/e28_test_template_exec_tau0.40_grp.jsonl",
    "p_prog_e17": REPO / "results/e25/programs/test_7B_depth_desc_c5g_greedy_programs.jsonl",
    "p_exec_e17": REPO / "results/e25/programs/test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl",
    "p_prog_e27": REPO / "results/e27/programs/e27_test_7B_depth_desc_c5g_greedy_programs.jsonl",
    "p_exec_e27": REPO / "results/e27/programs/e27_test_7B_depth_desc_c5g_greedy_exec_tau0.40_grp.jsonl",
    "s1_e17": REPO / "results/e17/s1_qwen3vl/test_preds.jsonl",
    "s1_e27": REPO / "results/e27/s1/e27_test_preds.jsonl",
}
SHA_LISTS = [REPO / f"results/{e}/test_sha256.txt" for e in ("e25", "e27", "e28")]


def _by_id(path):
    return {x["id"]: x for x in map(json.loads, open(path))} if path.exists() else {}


class Replay:
    def __init__(self, data_root=None):
        self.data_root = Path(data_root) if data_root else None
        self.rows = {x["id"]: x for x in map(json.loads, open(MAN))}
        self.f = {k: _by_id(p) for k, p in FILES.items()}
        self.integrity = self._integrity()
        self.ids = list(self.rows)

    def _integrity(self):
        rec = {}
        for f in SHA_LISTS:
            if f.exists():
                for line in open(f):
                    h, p = line.split(maxsplit=1)
                    rec[p.strip()] = h
        out = {}
        for k, p in FILES.items():
            rel = str(p.relative_to(REPO))
            if not p.exists():
                out[rel] = "missing"
            elif rel not in rec:
                out[rel] = "no archived checksum list (E17 predates the convention)"
            else:
                out[rel] = "verified" if hashlib.sha256(p.read_bytes()).hexdigest() == rec[rel] else "MISMATCH"
        return out

    def choices(self, category="all", variant="all"):
        out = []
        for i, r in self.rows.items():
            if category != "all" and r["category"] != category:
                continue
            v = i.split("#")[1] if "#" in i else "P0"
            if variant != "all" and v != variant:
                continue
            out.append(i)
        return out

    def showcase(self, category="all", variant="all"):
        """Default row of the Explorer, by a fixed rule so the view is reproducible: the first row in
        manifest order where the router is correct (F1 1) and both the generated program alone and
        Qwen3-VL-8B are not; else the first row where the router is correct and Qwen3-VL-8B is not;
        else the first row. The Random row button shows any row, including the router's failures."""
        ch = self.choices(category, variant)
        recs = [self.record(i) for i in ch[:400]]
        for test in (lambda r: r["f1_router"] == 1 and r["f1_c5g"] < 1 and r["f1_s1"] < 1,
                     lambda r: r["f1_router"] == 1 and r["f1_s1"] < 1):
            hit = next((r["id"] for r in recs if test(r)), None)
            if hit:
                return hit
        return ch[0] if ch else None

    def image_path(self, rid):
        if self.data_root is None:
            return None
        p = self.data_root / self.rows[rid]["image"]
        return p if p.exists() else None

    def record(self, rid):
        from specguard.guard.checks import g1_fires, g2_fires
        row = self.rows[rid]
        src = row["source"]
        route = self.f["routes"].get(rid, {})
        p_prog = self.f[f"p_prog_{src}"].get(rid, {})
        p_exec = self.f[f"p_exec_{src}"].get(rid, {})
        s1 = self.f[f"s1_{src}"].get(rid, {})
        is_t = route.get("route") == "T"
        prog = self.f["t_prog"][rid]["program"] if is_t else p_prog.get("program", "")
        ex = self.f["t_exec"][rid] if is_t else p_exec
        router_boxes = ex.get("boxes", []) or []
        g1, g1r = g1_fires(p_prog.get("program", "")) if p_prog else (None, "")
        g2, g2r = g2_fires(p_prog.get("program", ""), row["expression"]) if p_prog else (None, "")
        return {
            "id": rid, "category": row["category"], "variant": rid.split("#")[1] if "#" in rid else "P0",
            "expression": row["expression"], "image": row["image"], "width": row["width"], "height": row["height"],
            "gt": row["gt"],
            "normalised": route.get("normalised"), "read": route.get("read"), "template": route.get("template"),
            "route": route.get("route"), "route_registered": route.get("route_registered"),
            "program": prog, "program_source": "template (no language model)" if is_t else "Qwen2.5-Coder-7B, C5-G",
            "generated_program": p_prog.get("program", ""),
            "spec_guard_on_generated": {"G1": {"fires": g1, "reason": g1r}, "G2": {"fires": g2, "reason": g2r}},
            "execution": {"kind": ex.get("kind"), "error": ex.get("error"), "exec_latency_s": ex.get("exec_latency_s")},
            "router_boxes": router_boxes, "s1_boxes": s1.get("boxes", []) or [],
            "f1_router": score_sample(row, router_boxes)["f1"],
            "f1_c5g": score_sample(row, p_exec.get("boxes", []) or [])["f1"],
            "f1_s1": score_sample(row, s1.get("boxes", []) or [])["f1"],
        }

    # ------------------------------------------------------------------ service API
    def all_records(self):
        """Every row's record, computed once (a few seconds) and cached."""
        if not hasattr(self, "_recs"):
            self._recs = {i: self.record(i) for i in self.ids}
        return self._recs

    OUTCOMES = {
        "all": lambda r: True,
        "router_right_vlm_wrong": lambda r: r["f1_router"] == 1 and r["f1_s1"] < 1,
        "router_wrong": lambda r: r["f1_router"] < 1,
        "both_right": lambda r: r["f1_router"] == 1 and r["f1_s1"] == 1,
        "route_P": lambda r: r["route"] == "P",
    }

    def query(self, category="all", variant="all", outcome="all", text=""):
        recs = self.all_records()
        keep = self.OUTCOMES.get(outcome, self.OUTCOMES["all"])
        text = (text or "").lower().strip()
        out = []
        for i in self.choices(category, variant):
            r = recs[i]
            if keep(r) and (not text or text in r["expression"].lower() or text in i):
                out.append({k: r[k] for k in ("id", "category", "variant", "expression", "route",
                                              "f1_router", "f1_c5g", "f1_s1")})
        return out

    def siblings(self, rid):
        """The same ordinal expression in its five phrasings (P0 template, P1 to P4 paraphrases)."""
        base = rid.split("#")[0]
        recs = self.all_records()
        ids = [base] + [f"{base}#P{k}" for k in range(1, 5)]
        return [{k: recs[i][k] for k in ("id", "variant", "expression", "route", "f1_router", "f1_c5g", "f1_s1")}
                for i in ids if i in recs]
