"""RefCOCO, RefCOCO+ and RefCOCOg replay for the demo (no GPU, no model).

Every row of the five evaluated splits, with the answer of every archived system on it:
  testA (RefCOCO, RefCOCO+) and test (RefCOCOg), the E7 grid:
    programs on the legacy and the modern stack, prompt conditions C1 to C5, generators
    Qwen2.5-Coder-7B (q7), DeepSeek-Coder-V2-Lite (ds) and Yi-Coder-9B (yi), wherever the cell
    was run; the corrected detector-only baseline B0 of each stack (E14, D33); Qwen3-VL-8B (E9,
    with the D32 re-run rows applied); and, on RefCOCO and RefCOCO+ testA, Spec-Guard (E23:
    modern C5 DeepSeek program, whole-image rule and property test, fallback to corrected B0).
  testB (RefCOCO, RefCOCO+), E24: the cells c5_ds, c1_ds and c5_q7, each with its property test,
    test outcome, whole-image flag and Spec-Guard decision, and the modern corrected B0.

Sources. Program records: the post-D34 re-run of E18 when its file is present on this machine
(the path is named in results/e18_e7/<cell>_compare.json; those are the values in the reported
tables), otherwise the archived E7 record (results/phase2a_e7/records, before the D34 execution
fix); the interface names which one a row comes from. E23 and E24 records are archived copies with
SHA-256 manifests, checked here. The Spec-Guard decision is recomputed with the same rule as
scripts/e24_analyze.py core(): route to B0 when the test outcome is program_fail, no_test,
test_error or assert_fail, or when the program returned the whole image.
Images and the index -> COCO file join use load_refcoco() of the experiments
(src/specguard/eval/execute_refcoco.py), so the order is the one every record was scored in; the
query of every joined row is checked against the record's query.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from specguard.eval.execute_refcoco import iou_xyxy  # noqa: E402

ROUTE = {"program_fail", "no_test", "test_error", "assert_fail"}
CODERS = {"q7": "Qwen2.5-Coder-7B", "ds": "DeepSeek-Coder-V2-Lite", "yi": "Yi-Coder-9B"}
CONDS = {"c1": "C1, API only", "c2": "C2, grounding notes", "c3": "C3, depth API",
         "c4": "C4, conditional depth", "c5": "C5, full specification"}
SPLITS = {
    # key: (dataset label, version for load_refcoco, split, short name, family)
    "refcoco_testA": ("RefCOCO testA", "refcoco", "testA", "refcoco", "grid"),
    "refcocop_testA": ("RefCOCO+ testA", "refcoco+", "testA", "refcocop", "grid"),
    "refcocog_test": ("RefCOCOg test", "refcocog", "test", "refcocog", "grid"),
    "refcoco_testB": ("RefCOCO testB", "refcoco", "testB", "refcoco", "e24"),
    "refcocop_testB": ("RefCOCO+ testB", "refcoco+", "testB", "refcocop", "e24"),
}


def _lines(path):
    return {r["index"]: r for r in map(json.loads, open(path))}


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class ProgramFile:
    """Random access to one program per index in a large JSONL file (offsets built once)."""

    def __init__(self, path):
        self.path, self.off = Path(path), None

    def get(self, i):
        if not self.path.exists():
            return None
        if self.off is None:
            self.off, pos = [], 0
            with open(self.path, "rb") as f:
                for line in f:
                    self.off.append(pos)
                    pos += len(line)
        if not 0 <= i < len(self.off):
            return None
        with open(self.path, "rb") as f:
            f.seek(self.off[i])
            return json.loads(f.readline())


class RefcocoReplay:
    def __init__(self, store=None):
        self.store = Path(store) if store else None
        self.cache, self.integrity, self.joins = {}, {}, {}

    # ------------------------------------------------------------------ catalogue
    def systems(self, key):
        """Every archived system on one split: id, label, kind and the files it reads."""
        label, version, split, short, fam = SPLITS[key]
        out = []
        if fam == "grid":
            for stack in ("modern", "legacy"):
                e14 = REPO / f"results/phase2a_e14/e14_{stack}_{short}_test.jsonl"
                if e14.exists():
                    out.append({"id": f"{stack}_b0", "label": f"Detector only, corrected B0 ({stack} stack)",
                                "kind": "b0", "stack": stack, "file": e14, "exp": "E14"})
                for c in CONDS:
                    for g in CODERS:
                        rec = REPO / f"results/phase2a_e7/records/e7_{stack}_{c}_{g}_{short}_records.jsonl"
                        if not rec.exists():
                            continue
                        summ = REPO / f"results/phase2a_e7/summaries/e7_{stack}_{c}_{g}_{short}_summary.json"
                        prog = None
                        if summ.exists():
                            p = json.load(open(summ)).get("programs", "")
                            base = os.path.basename(os.path.dirname(p)) if p.endswith("/programs.jsonl") else os.path.basename(p)[:-6]
                            prog = REPO / f"results/phase1_programs/{base}.jsonl"
                        cmp_ = REPO / f"results/e18_e7/{'' if stack == 'modern' else 'legacy_'}{c}_{g}_{short}_compare.json"
                        post = None
                        if cmp_.exists():
                            pr = json.load(open(cmp_)).get("post_run")
                            if pr and Path(pr).exists():
                                post = Path(pr)
                        out.append({"id": f"{stack}_{c}_{g}", "label": f"{CODERS[g]}, {c.upper()} ({stack} stack)",
                                    "kind": "program", "stack": stack, "cond": c, "coder": g, "compare": cmp_ if cmp_.exists() else None,
                                    "file": post or rec, "source": "post-D34 re-run (E18)" if post else "E7 record, before the D34 fix",
                                    "programs": prog, "exp": "E18" if post else "E7"})
            q = REPO / f"results/phase2a_qwen3vl/qwen3vl_{short}_records.jsonl"
            if q.exists():
                out.append({"id": "qwen3vl", "label": "Qwen3-VL-8B", "kind": "vlm", "file": q, "exp": "E9"})
            if short in ("refcoco", "refcocop"):
                out.append({"id": "specguard", "label": "Spec-Guard (C5 DeepSeek, rule and property test)", "kind": "specguard",
                            "file": REPO / f"results/e23/records/e23_c5_ds_{short}_testA_records.jsonl",
                            "tests": REPO / f"results/e22/tests_{version}_testA.jsonl",
                            "texec": REPO / f"results/e22/test_exec_{short}_testA.jsonl",
                            "b0": REPO / f"results/phase2a_e14/e14_modern_{short}_test.jsonl",
                            "programs": self._prog_for(short, "ds", "c5"), "exp": "E23"})
        else:
            b0 = REPO / f"results/phase2a_e14/e14_modern_{short}_testB.jsonl"
            out.append({"id": "modern_b0", "label": "Detector only, corrected B0 (modern stack)", "kind": "b0",
                        "stack": "modern", "file": b0, "exp": "E14"})
            for cell in ("c5_ds", "c1_ds", "c5_q7"):
                c, g = cell.split("_")
                tag = f"e24_{cell}_{short}_testB"
                common = {"file": REPO / f"results/e24/records/{tag}_records.jsonl",
                          "programs": REPO / f"results/e24/programs/{tag}_programs.jsonl",
                          "tests": REPO / f"results/e22/tests_{version}_testB.jsonl",
                          "texec": REPO / f"results/e24/test_exec_{tag}.jsonl", "b0": b0, "exp": "E24",
                          "cond": c, "coder": g, "stack": "modern"}
                out.append({"id": f"{cell}_program", "label": f"{CODERS[g]}, {c.upper()} program (modern stack)",
                            "kind": "program", **common})
                out.append({"id": f"{cell}_specguard", "label": f"Spec-Guard on {CODERS[g]} {c.upper()}"
                            + (" (registered system)" if cell == "c5_ds" else ""), "kind": "specguard", **common})
        return out

    def _prog_for(self, short, g, c):
        summ = REPO / f"results/phase2a_e7/summaries/e7_modern_{c}_{g}_{short}_summary.json"
        if not summ.exists():
            return None
        p = json.load(open(summ)).get("programs", "")
        base = os.path.basename(os.path.dirname(p)) if p.endswith("/programs.jsonl") else os.path.basename(p)[:-6]
        return REPO / f"results/phase1_programs/{base}.jsonl"

    # ------------------------------------------------------------------ loading
    def _manifest_sha(self):
        rec = {}
        for m in ("results/e23/records/MANIFEST.json", "results/e24/records/MANIFEST.json"):
            p = REPO / m
            if p.exists():
                for v in json.load(open(p)).values():
                    rec[v["copy"]] = v["sha256"]
                    if "programs_copy" in v:
                        rec[v["programs_copy"]] = v["programs_sha256"]
        return rec

    def load(self, key):
        if key in self.cache:
            return self.cache[key]
        sysl = self.systems(key)
        shas = self._manifest_sha()
        data = {"systems": [], "rows": {}}
        b0 = {}
        for s in sysl:
            if not Path(s["file"]).exists():
                continue
            rows = _lines(s["file"])
            if s["id"] == "qwen3vl":
                rr = REPO / "results/phase2a_qwen3vl/qwen3vl_refcocog_d32_rerun.jsonl"
                if "refcocog" in str(s["file"]) and rr.exists():
                    rows.update(_lines(rr))
            rel = str(Path(s["file"]).relative_to(REPO)) if str(s["file"]).startswith(str(REPO)) else str(s["file"])
            if rel in shas:
                self.integrity[rel] = "verified" if shas.get(rel) == _sha(s["file"]) else "MISMATCH"
            elif "/outputs/runs/" in str(s["file"]):
                self.integrity[rel] = "post-D34 run record (outputs/runs); checked against its E18 compare file"
            else:
                self.integrity[rel] = "no archived checksum list"
            ent = {k: v for k, v in s.items() if k not in ("file", "programs", "tests", "texec", "b0", "compare")}
            ent["_compare"] = s.get("compare")
            ent["rows"] = rows
            if s["kind"] == "b0":
                b0[s.get("stack", "modern")] = rows
            if s["kind"] == "specguard":
                ent["texec"] = _lines(s["texec"]) if Path(s["texec"]).exists() else {}
                ent["b0rows"] = _lines(s["b0"])
            ent["_prog"] = ProgramFile(s["programs"]) if s.get("programs") else None
            ent["_tests"] = ProgramFile(s["tests"]) if s.get("tests") else None
            data["systems"].append(ent)
        base = next((x for x in data["systems"] if x["kind"] == "b0"), data["systems"][0])
        for i, r in sorted(base["rows"].items()):
            data["rows"][i] = {"index": i, "query": r["query"], "gt": r["gt_xyxy"], "W": r.get("W"), "H": r.get("H"),
                               "ref_id": r.get("ref_id")}
        data["b0"] = b0
        self.cache[key] = data
        return data

    def _join(self, key):
        """index -> COCO file name, through the experiments' own loader; None without the data."""
        if key in self.joins:
            return self.joins[key]
        label, version, split, short, fam = SPLITS[key]
        out = None
        if self.store and (self.store / "data/refcoco" / version).exists():
            try:
                from specguard.eval.execute_refcoco import load_refcoco
                gts = load_refcoco(str(self.store / "data"), version, split)
                rows = self.load(key)["rows"]
                bad = [i for i, g in enumerate(gts) if i in rows and g["query"] != rows[i]["query"].strip()
                       and g["query"] != rows[i]["query"]]
                out = {"files": [g["file"] for g in gts], "query_mismatch": len(bad)}
            except Exception as e:  # report, never guess a file
                out = {"files": [], "error": f"{type(e).__name__}: {e}"[:200]}
        self.joins[key] = out
        return out

    def image_path(self, key, i):
        j = self._join(key)
        if not j or not j.get("files") or j.get("query_mismatch") or i >= len(j["files"]):
            return None
        p = self.store / "data/coco/train2014" / j["files"][i]
        return p if p.exists() else None

    # ------------------------------------------------------------------ answers
    def answer(self, ent, i):
        """Box, IoU and decision of one system on one row."""
        r = ent["rows"].get(i)
        if r is None:
            return None
        gt = r.get("gt_xyxy")
        if ent["kind"] == "b0":
            box = r.get("top1_pred")
            return {"box": box, "iou": iou_xyxy(box, gt) if box else 0.0, "ret": "patch" if box else "none"}
        if ent["kind"] in ("program", "vlm"):
            return {"box": r.get("pred_xyxy"), "iou": r.get("iou") or 0.0, "ret": r.get("kind"), "error": r.get("error")}
        t = ent["texec"].get(i, {})
        b = ent["b0rows"].get(i, {})
        routed = t.get("outcome") in ROUTE or bool(t.get("whole_image"))
        box = b.get("top1_pred") if routed else r.get("pred_xyxy")
        why = []
        if t.get("whole_image"):
            why.append("the program returned the whole image")
        if t.get("outcome") in ROUTE:
            why.append({"program_fail": "the program failed or returned no patch", "no_test": "no property test was generated",
                        "test_error": "the property test raised an error", "assert_fail": "the property test failed"}[t["outcome"]])
        return {"box": box, "iou": iou_xyxy(box, gt) if box else 0.0, "ret": "patch" if box else "none",
                "routed": routed, "why": why, "test_outcome": t.get("outcome"), "whole_image": t.get("whole_image"),
                "program_box": r.get("pred_xyxy"), "program_iou": r.get("iou") or 0.0, "b0_box": b.get("top1_pred")}

    def row(self, key, i):
        d = self.load(key)
        if i not in d["rows"]:
            return None
        base = dict(d["rows"][i])
        W, H = base.get("W"), base.get("H")
        if not W:
            xs = [v for e in d["systems"] for v in ((self.answer(e, i) or {}).get("box") or [])[0::2]] + base["gt"][0::2]
            ys = [v for e in d["systems"] for v in ((self.answer(e, i) or {}).get("box") or [])[1::2]] + base["gt"][1::2]
            W, H = max(xs + [1]), max(ys + [1])
        res = []
        for e in d["systems"]:
            a = self.answer(e, i)
            if a is None:
                continue
            item = {"id": e["id"], "label": e["label"], "kind": e["kind"], "exp": e["exp"], "source": e.get("source"),
                    "stack": e.get("stack"), "cond": e.get("cond"), "coder": e.get("coder"), **a,
                    "correct": (a["iou"] or 0) >= 0.5}
            res.append(item)
        img = self.image_path(key, i)
        return {**base, "split": key, "split_label": SPLITS[key][0], "W": W, "H": H, "has_image": img is not None,
                "systems": res}

    def program(self, key, i, sid):
        d = self.load(key)
        e = next((x for x in d["systems"] if x["id"] == sid), None)
        if e is None:
            return None
        out = {}
        if e.get("_prog"):
            p = e["_prog"].get(i)
            if p:
                assert p.get("query", "").strip() == d["rows"][i]["query"].strip(), "program file out of order"
                out["program"] = p.get("program")
        if e.get("_tests"):
            t = e["_tests"].get(i)
            if t:
                assert t.get("query", "").strip() == d["rows"][i]["query"].strip(), "test file out of order"
                out["test"] = t.get("test")
        return out

    def query(self, key, outcome="all", text="", sid=None):
        d = self.load(key)
        text = (text or "").lower().strip()
        ent = {e["id"]: e for e in d["systems"]}
        sg = ent.get("specguard") or ent.get("c5_ds_specguard")
        prog = ent.get("modern_c5_ds") or ent.get("c5_ds_program") or ent.get("modern_c5_q7")
        vlm = ent.get("qwen3vl")
        b0 = ent.get("modern_b0")
        out = []
        for i, r in d["rows"].items():
            if text and text not in r["query"].lower():
                continue
            ok = lambda e: e is not None and ((self.answer(e, i) or {}).get("iou") or 0) >= 0.5  # noqa: E731
            if outcome == "sg_right_program_wrong" and not (sg and ok(sg) and not ok(prog)):
                continue
            if outcome == "sg_routed" and not (sg and (self.answer(sg, i) or {}).get("routed")):
                continue
            if outcome == "program_right_b0_wrong" and not (ok(prog) and not ok(b0)):
                continue
            if outcome == "program_wrong" and ok(prog):
                continue
            if outcome == "vlm_wrong" and not (vlm and not ok(vlm)):
                continue
            item = {"index": i, "query": r["query"]}
            if sg:
                item["sg"] = ok(sg)
            if prog:
                item["program"] = ok(prog)
            if vlm:
                item["vlm"] = ok(vlm)
            if b0:
                item["b0"] = ok(b0)
            out.append(item)
        return out

    def splits(self):
        return [{"key": k, "label": v[0], "family": v[4]} for k, v in SPLITS.items()]
