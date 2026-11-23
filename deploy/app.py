#!/usr/bin/env python
"""Spec-Guard demo service, deployment D1 (roadmap Section 16).

A FastAPI application that serves a single-page interface (deploy/static) and a JSON API:
  GET  /health                     mode, code version, GPU, cold start, archive integrity
  GET  /api/version                models, prompts, detector threshold, limits
  GET  /api/summary                registered results, read from archived JSON only (deploy/results.py)
  GET  /api/rows                   archived E28 test rows, filtered (category, variant, outcome, q)
  GET  /api/rows/{id}              one archived row with its paraphrase siblings (deploy/replay.py)
  GET  /api/image/{id}             the OpenRef image of a manifest row (manifest ids only)
  GET  /api/examples               example rows for the live demo (OpenRef and RefCOCO)
  GET  /api/refcoco/splits         the five RefCOCO-family splits with archived runs
  GET  /api/refcoco/rows           rows of one split, filtered (outcome, q)
  GET  /api/refcoco/rows/{split}/{index}             every archived system's answer on one row
  GET  /api/refcoco/program/{split}/{index}/{system} its program and property test
  GET  /api/refcoco/image/{split}/{index}            the COCO image of that row
  POST /api/run                    live query: mode openref (E28 router) or refcoco (E24 Spec-Guard);
                                   multipart image + query, or an example + query
The live query runs the registered E28 router through deploy/pipeline.py, which imports the
experiment code, so the demo and the reported results cannot disagree (Section 16.3).

Modes:
  python deploy/app.py                    live, on a GPU node (srun with --gres=shard)
  python deploy/app.py --with-vlm         live, also loads Qwen3-VL-8B for the comparison
  python deploy/app.py --offline          no GPU: results, explorer and architecture only
  python deploy/app.py --mock             coder and perception mocked (interface tests only)
  python deploy/app.py --offline --host 127.0.0.1 --data-root <openref>   fallback on a laptop
The server binds to the node's own hostname, never a public interface (Section 16.5), and is reached
through an SSH tunnel (deploy/README.md). Research prototype, not a surveillance product: uploaded
images are processed in memory and not stored.
"""
import argparse
import io
import json
import platform
import socket
import sys
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "deploy/static"
sys.path.insert(0, str(REPO / "deploy"))
import results as RES  # noqa: E402
from pipeline import git_commit, load_config  # noqa: E402
from refcoco import RefcocoReplay  # noqa: E402
from replay import Replay  # noqa: E402

STARTED = time.strftime("%Y-%m-%d %H:%M:%S")
MAX_UPLOAD_BYTES = 25 * 2**20


def make_app(pipe, cfg, mode):
    from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
    from fastapi.responses import FileResponse, JSONResponse
    from fastapi.staticfiles import StaticFiles
    from PIL import Image

    replay = Replay(cfg.get("data_root"))
    replay.all_records()
    rc = RefcocoReplay(cfg.get("store"))
    for k in ("refcoco_testA", "refcocop_testA", "refcocog_test", "refcoco_testB", "refcocop_testB"):
        rc.load(k)
    summary = RES.summary()
    summary["refcoco_controls"] = refcoco_controls(rc)
    rc_examples = refcoco_examples(rc)
    lock = threading.Lock()
    served = {"n": 0}
    api = FastAPI(title="Spec-Guard demo", docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json")

    @api.middleware("http")
    async def headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        if not request.url.path.startswith("/api/docs"):
            resp.headers["Content-Security-Policy"] = ("default-src 'self'; img-src 'self' blob: data:; "
                                                       "style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'")
        return resp

    def gpu_info():
        if pipe is None or pipe.mock:
            return None
        import torch
        return {"name": torch.cuda.get_device_name(0), "allocated_mib": round(torch.cuda.memory_allocated() / 2**20)}

    @api.get("/health")
    def health():
        joins = {k: (v if v is None else {kk: vv for kk, vv in v.items() if kk != "files"} | {"n_files": len(v.get("files", []))})
                 for k, v in rc.joins.items()}
        return {"status": "ok", "mode": mode, "commit": git_commit(), "started": STARTED, "gpu": gpu_info(),
                "vlm": bool(pipe is not None and pipe.vlm is not None), "cold_start_s": getattr(pipe, "cold", None),
                "coders": sorted(pipe.gens) if pipe is not None else [],
                "busy": lock.locked(), "queries_served": served["n"], "archived_files": replay.integrity,
                "archived_files_refcoco": rc.integrity, "refcoco_image_join": joins,
                "refcoco_controls": summary["refcoco_controls"]}

    @api.get("/api/version")
    def version():
        return {"commit": git_commit(), "python": platform.python_version(), "models": cfg["models"],
                "coders": {k: v["label"] for k, v in cfg["coders"].items()},
                "coders_loaded": sorted(pipe.gens) if pipe is not None else [], "refcoco": cfg["refcoco"],
                "prompts": cfg["prompts"], "tau": cfg["tau"], "limits": cfg["limits"],
                "timeout_s": cfg["execution"]["timeout_s"], "mode": mode}

    @api.get("/api/summary")
    def get_summary():
        return summary

    @api.get("/api/rows")
    def rows(category: str = "all", variant: str = "all", outcome: str = "all", q: str = "",
             offset: int = 0, limit: int = 60):
        found = replay.query(category, variant, outcome, q[:100])
        return {"total": len(found), "offset": offset, "rows": found[offset:offset + min(limit, 200)]}

    @api.get("/api/rows/{rid:path}")
    def row(rid: str):
        if rid not in replay.rows:
            raise HTTPException(404, "no such row in the E28 test manifest")
        r = dict(replay.all_records()[rid])
        r["siblings"] = replay.siblings(rid)
        r["has_image"] = replay.image_path(rid) is not None
        return r

    @api.get("/api/image/{rid:path}")
    def image(rid: str):
        if rid not in replay.rows:
            raise HTTPException(404, "no such row")
        p = replay.image_path(rid)
        if p is None:
            raise HTTPException(404, "image not available on this machine")
        return FileResponse(p, headers={"Cache-Control": "max-age=3600"})

    @api.get("/api/examples")
    def examples():
        return {"openref": openref_examples(), "refcoco": [
            {**e, "has_image": rc.image_path(e["split"], e["index"]) is not None} for e in rc_examples]}

    def openref_examples():
        out = []
        for e in cfg.get("examples", []):
            mid = e["manifest_id"]
            if mid in ("first_multi", "first_single"):
                rid = next(i for i, r in replay.rows.items() if r["category"] == mid.split("_")[1])
            else:
                rid = mid if mid in replay.rows else None
            if rid:
                r = replay.rows[rid]
                out.append({"id": rid, "expression": r["expression"], "note": e.get("note", ""),
                            "category": r["category"], "has_image": replay.image_path(rid) is not None,
                            "width": r["width"], "height": r["height"]})
        return out

    @api.get("/api/refcoco/splits")
    def rc_splits():
        return [{**x, "n": len(rc.load(x["key"])["rows"]), "systems": [
            {k: e.get(k) for k in ("id", "label", "kind", "exp", "source", "stack", "cond", "coder")}
            for e in rc.load(x["key"])["systems"]]} for x in rc.splits()]

    @api.get("/api/refcoco/rows")
    def rc_rows(split: str = "refcoco_testB", outcome: str = "all", q: str = "", offset: int = 0, limit: int = 60):
        if split not in {x["key"] for x in rc.splits()}:
            raise HTTPException(404, "unknown split")
        found = rc.query(split, outcome, q[:100])
        return {"total": len(found), "offset": offset, "rows": found[offset:offset + min(limit, 200)]}

    @api.get("/api/refcoco/rows/{split}/{index}")
    def rc_row(split: str, index: int):
        if split not in {x["key"] for x in rc.splits()}:
            raise HTTPException(404, "unknown split")
        r = rc.row(split, index)
        if r is None:
            raise HTTPException(404, "no such row")
        return r

    @api.get("/api/refcoco/program/{split}/{index}/{sid}")
    def rc_program(split: str, index: int, sid: str):
        if split not in {x["key"] for x in rc.splits()}:
            raise HTTPException(404, "unknown split")
        out = rc.program(split, index, sid)
        if out is None:
            raise HTTPException(404, "no such system")
        return out

    @api.get("/api/refcoco/image/{split}/{index}")
    def rc_image(split: str, index: int):
        if split not in {x["key"] for x in rc.splits()}:
            raise HTTPException(404, "unknown split")
        p = rc.image_path(split, index)
        if p is None:
            raise HTTPException(404, "image not available on this machine")
        return FileResponse(p, headers={"Cache-Control": "max-age=3600"})

    @api.get("/api/figure/{name}")
    def figure(name: str):
        # paper figures, from a fixed list (deploy/results.py PUBLIC_FIGURES); nothing else under results/
        if name not in {n for n, _ in RES.PUBLIC_FIGURES}:
            raise HTTPException(404, "not a public figure")
        return FileResponse(RES.REPO / f"results/figures/{name}.png", headers={"Cache-Control": "max-age=3600"})

    @api.post("/api/run")
    async def run(query: str = Form(...), image: UploadFile = File(None), example_id: str = Form(None),
                  example_split: str = Form(None), example_index: int = Form(None),
                  fallback: bool = Form(False), vlm: bool = Form(False), mode: str = Form("openref"),
                  writer: str = Form(None), condition: str = Form("c5"), proptest: bool = Form(True)):
        if pipe is None:
            raise HTTPException(503, "This instance runs without a GPU (offline mode). Use the Explorer.")
        if mode not in ("openref", "refcoco"):
            raise HTTPException(400, "Unknown mode.")
        writer = writer or ("qwen" if mode == "openref" else "deepseek")
        if writer not in pipe.gens:
            raise HTTPException(400, f"{cfg['coders'].get(writer, {}).get('label', writer)} is not loaded in this session. "
                                     "Start the service with --coders to include it.")
        gt = None
        if example_split is not None and example_index is not None:
            p = rc.image_path(example_split, example_index) if example_split in {x["key"] for x in rc.splits()} else None
            if p is None:
                raise HTTPException(404, "The example image is not available on this machine.")
            pil = Image.open(p)
            gt = [rc.load(example_split)["rows"][example_index]["gt"]]
        elif example_id:
            if example_id not in replay.rows or replay.image_path(example_id) is None:
                raise HTTPException(404, "The example image is not available on this machine.")
            pil = Image.open(replay.image_path(example_id))
        elif image is not None:
            data = await image.read()
            if len(data) > MAX_UPLOAD_BYTES:
                raise HTTPException(413, "The image file is larger than 25 MB.")
            try:
                from PIL import ImageOps
                pil = Image.open(io.BytesIO(data))
                pil.load()
                # Phone photos store their rotation in EXIF; browsers apply it when they show the image,
                # PIL does not. Without this the boxes are computed on a rotated image (wrong answers).
                pil = ImageOps.exif_transpose(pil)
            except Exception:
                raise HTTPException(400, "The file is not an image the server can read.")
        else:
            raise HTTPException(400, "Add an image or pick an example.")
        if not lock.acquire(blocking=False):
            raise HTTPException(429, "Another query is running. Try again in a few seconds.")
        try:
            import anyio
            if mode == "openref":
                rec = await anyio.to_thread.run_sync(lambda: pipe.run(pil, query, spec_guard_fallback=fallback, compare_vlm=vlm, writer=writer))
            else:
                rec = await anyio.to_thread.run_sync(lambda: pipe.run_refcoco(pil, query, writer=writer, condition=condition,
                                                                               proptest=proptest, compare_vlm=vlm))
        except ValueError as e:
            raise HTTPException(400, str(e))
        finally:
            lock.release()
        served["n"] += 1
        if example_id:
            rec["example"] = {"id": example_id, "gt": replay.rows[example_id]["gt"]}
        if gt:
            rec["example"] = {"id": f"{example_split}:{example_index}", "gt": gt}
        return JSONResponse(rec)

    api.mount("/static", StaticFiles(directory=STATIC), name="static")

    @api.get("/")
    def index():
        return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})

    return api


def refcoco_controls(rc):
    """Spec-Guard decisions recomputed from the archived rows must reproduce the archived E23 and
    E24 accuracies (to 0.01); the interface reports the outcome instead of assuming it."""
    out = []
    e23 = RES._j("results/e23/e23_results.json") or {}
    e24 = RES._j("results/e24/e24_results.json") or {}
    checks = [("refcoco_testA", "specguard", (e23.get("refcoco") or {}).get("acc", {}).get("both"), "E23 RefCOCO testA"),
              ("refcocop_testA", "specguard", (e23.get("refcoco+") or {}).get("acc", {}).get("both"), "E23 RefCOCO+ testA")]
    for split, ds in (("refcoco_testB", "refcoco"), ("refcocop_testB", "refcoco+")):
        for cell in ("c5_ds", "c1_ds", "c5_q7"):
            v = ((e24.get(ds) or {}).get("cells") or {}).get(cell, {})
            if v.get("evaluable"):
                checks.append((split, f"{cell}_specguard", v["acc"]["both"], f"E24 {split} {cell}"))
                checks.append((split, f"{cell}_program", v["acc"]["program"], f"E24 {split} {cell} program"))
    # E18 re-run records read from outputs/runs: their accuracy must equal acc_post of the archived compare file.
    for split in ("refcoco_testA", "refcocop_testA", "refcocog_test"):
        for e in rc.load(split)["systems"]:
            if e.get("exp") == "E18" and e.get("_compare"):
                ref = round(json.load(open(e["_compare"]))["acc_post"], 2)
                d = rc.load(split)
                got = round(100 * sum(((rc.answer(e, i) or {}).get("iou") or 0) >= 0.5 for i in d["rows"]) / len(d["rows"]), 2)
                out.append({"check": f"E18 {split} {e['id']} (post-D34 record)", "archived": ref, "recomputed": got, "passed": abs(got - ref) <= 0.01})
    for split, sid, ref, name in checks:
        d = rc.load(split)
        e = next((x for x in d["systems"] if x["id"] == sid), None)
        if e is None or ref is None:
            continue
        got = round(100 * sum(((rc.answer(e, i) or {}).get("iou") or 0) >= 0.5 for i in d["rows"]) / len(d["rows"]), 2)
        out.append({"check": name, "archived": ref, "recomputed": got, "passed": abs(got - ref) <= 0.01})
    return out


def refcoco_examples(rc):
    """Two testB rows by a fixed rule: the first where the C5 DeepSeek program is wrong and Spec-Guard's
    fallback is right, and the first where the program is right and every check passes."""
    out = []
    for split, label in (("refcoco_testB", "RefCOCO testB"), ("refcocop_testB", "RefCOCO+ testB")):
        d = rc.load(split)
        sg = next(x for x in d["systems"] if x["id"] == "c5_ds_specguard")
        for want, note in ((lambda a: a["routed"] and a["iou"] >= 0.5 and a["program_iou"] < 0.5, "fallback corrects the program"),
                           (lambda a: not a["routed"] and a["iou"] >= 0.5, "program accepted")):
            for i in sorted(d["rows"]):
                a = rc.answer(sg, i)
                if a and want(a):
                    r = d["rows"][i]
                    out.append({"split": split, "index": i, "expression": r["query"], "note": f"{label}, {note}",
                                "width": r["W"], "height": r["H"]})
                    break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--host", default=socket.gethostname(), help="the node's own hostname (internal network)")
    ap.add_argument("--with-vlm", action="store_true", help="load Qwen3-VL-8B for the comparison")
    ap.add_argument("--data-root", help="OpenRef image folder, overrides configs/deploy.yaml (e.g. on a laptop)")
    ap.add_argument("--store", help="vipergpt_store folder with data/refcoco and data/coco/train2014, overrides configs/deploy.yaml")
    ap.add_argument("--coders", default="qwen,deepseek",
                    help="program writers to load: any of qwen, deepseek, yi (qwen is required; default qwen,deepseek)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--offline", action="store_true", help="no GPU: results, explorer and architecture only")
    g.add_argument("--mock", action="store_true", help="mock coder and perception (interface tests)")
    a = ap.parse_args()
    cfg = load_config()
    if a.data_root:
        cfg["data_root"] = a.data_root
    if a.store:
        cfg["store"] = a.store
    coders = [c.strip() for c in a.coders.split(",") if c.strip()]
    bad = [c for c in coders if c not in cfg["coders"]]
    if bad or "qwen" not in coders:
        ap.error(f"--coders must include qwen and only names from {sorted(cfg['coders'])}")
    if a.offline:
        pipe, mode = None, "offline"
    else:
        from pipeline import Pipeline
        if a.mock:
            line = "from left {fifth} column from top {first} peach"
            n_norm = cfg["decoding"]["normaliser_max_new_tokens"]
            n_test = cfg["refcoco"]["proptest_max_new_tokens"]
            pipe = Pipeline(cfg, mock=True, coders=coders, generate_fn=lambda p, n: line if n == n_norm else
                            "def execute_test(image_patch):\n    assert image_patch.exists('peach')\n" if n == n_test else
                            "def execute_command(image):\n    return ImagePatch(image).find('peach')[0]\n")
        else:
            pipe = Pipeline(cfg, with_vlm=a.with_vlm, coders=coders)
        mode = "mock" if a.mock else "live"
        print("cold start", pipe.cold, flush=True)
    app = make_app(pipe, cfg, mode)
    import uvicorn
    print(f"serving {mode} on http://{a.host}:{a.port}   health /health   API /api/docs", flush=True)
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
