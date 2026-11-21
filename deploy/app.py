#!/usr/bin/env python
"""Spec-Guard demo service, deployment D1 (roadmap Section 16).

A FastAPI application that serves a single-page interface (deploy/static) and a JSON API:
  GET  /health                     mode, code version, GPU, cold start, archive integrity
  GET  /api/version                models, prompts, detector threshold, limits
  GET  /api/summary                registered results, read from archived JSON only (deploy/results.py)
  GET  /api/rows                   archived E28 test rows, filtered (category, variant, outcome, q)
  GET  /api/rows/{id}              one archived row with its paraphrase siblings (deploy/replay.py)
  GET  /api/image/{id}             the OpenRef image of a manifest row (manifest ids only)
  GET  /api/examples               example rows for the live demo
  POST /api/run                    live query: multipart image + query, or example_id + query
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
    summary = RES.summary()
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
        return {"status": "ok", "mode": mode, "commit": git_commit(), "started": STARTED, "gpu": gpu_info(),
                "vlm": bool(pipe is not None and pipe.vlm is not None), "cold_start_s": getattr(pipe, "cold", None),
                "busy": lock.locked(), "queries_served": served["n"], "archived_files": replay.integrity}

    @api.get("/api/version")
    def version():
        return {"commit": git_commit(), "python": platform.python_version(), "models": cfg["models"],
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

    @api.post("/api/run")
    async def run(query: str = Form(...), image: UploadFile = File(None), example_id: str = Form(None),
                  fallback: bool = Form(False), vlm: bool = Form(False)):
        if pipe is None:
            raise HTTPException(503, "This instance runs without a GPU (offline mode). Use the Explorer.")
        if example_id:
            if example_id not in replay.rows or replay.image_path(example_id) is None:
                raise HTTPException(404, "The example image is not available on this machine.")
            pil = Image.open(replay.image_path(example_id))
        elif image is not None:
            data = await image.read()
            if len(data) > MAX_UPLOAD_BYTES:
                raise HTTPException(413, "The image file is larger than 25 MB.")
            try:
                pil = Image.open(io.BytesIO(data))
                pil.load()
            except Exception:
                raise HTTPException(400, "The file is not an image the server can read.")
        else:
            raise HTTPException(400, "Add an image or pick an example.")
        if not lock.acquire(blocking=False):
            raise HTTPException(429, "Another query is running. Try again in a few seconds.")
        try:
            import anyio
            rec = await anyio.to_thread.run_sync(lambda: pipe.run(pil, query, spec_guard_fallback=fallback, compare_vlm=vlm))
        except ValueError as e:
            raise HTTPException(400, str(e))
        finally:
            lock.release()
        served["n"] += 1
        if example_id:
            rec["example"] = {"id": example_id, "gt": replay.rows[example_id]["gt"]}
        return JSONResponse(rec)

    api.mount("/static", StaticFiles(directory=STATIC), name="static")

    @api.get("/")
    def index():
        return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})

    return api


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--host", default=socket.gethostname(), help="the node's own hostname (internal network)")
    ap.add_argument("--with-vlm", action="store_true", help="load Qwen3-VL-8B for the comparison")
    ap.add_argument("--data-root", help="OpenRef image folder, overrides configs/deploy.yaml (e.g. on a laptop)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--offline", action="store_true", help="no GPU: results, explorer and architecture only")
    g.add_argument("--mock", action="store_true", help="mock coder and perception (interface tests)")
    a = ap.parse_args()
    cfg = load_config()
    if a.data_root:
        cfg["data_root"] = a.data_root
    if a.offline:
        pipe, mode = None, "offline"
    else:
        from pipeline import Pipeline
        if a.mock:
            line = "from left {fifth} column from top {first} peach"
            n_norm = cfg["decoding"]["normaliser_max_new_tokens"]
            pipe = Pipeline(cfg, mock=True, generate_fn=lambda p, n: line if n == n_norm else
                            "def execute_command(image):\n    return ImagePatch(image).find('peach')\n")
        else:
            pipe = Pipeline(cfg, with_vlm=a.with_vlm)
        mode = "mock" if a.mock else "live"
        print("cold start", pipe.cold, flush=True)
    app = make_app(pipe, cfg, mode)
    import uvicorn
    print(f"serving {mode} on http://{a.host}:{a.port}   health /health   API /api/docs", flush=True)
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
