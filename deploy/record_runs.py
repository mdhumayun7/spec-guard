#!/usr/bin/env python
"""Record runs of the live service for the public static showcase.

Run on the compute node while the live service is up (same srun session, second terminal). Every
image and expression in configs/recorded_runs.yaml is sent to POST /api/run exactly as the page
sends it, once per task mode, and the service's answer is stored unchanged with the request, the
time, the code commit and the GPU. deploy/export_static.py copies the records into the static site,
where the Run button replays them. Photographs are read from the cluster and never enter the
repository; the records hold boxes and text only.

Usage (compute node, service running on port 7860):
  python deploy/record_runs.py --url http://$(hostname):7860 --out results/deploy/recorded
"""
import argparse
import json
import mimetypes
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]


def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def post_run(url, fields, file=None):
    """multipart/form-data POST, as the browser sends it"""
    b = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    if file:
        ctype = mimetypes.guess_type(file.name)[0] or "image/jpeg"
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="image"; filename="{file.name}"\r\n'
                     f"Content-Type: {ctype}\r\n\r\n".encode() + file.read_bytes() + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request(url + "/api/run", data=b"".join(parts), method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    for attempt in range(20):           # 429 = another query running (someone using the page)
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3)
                continue
            raise RuntimeError(f"HTTP {e.code}: {e.read().decode()[:300]}")
    raise RuntimeError("the service stayed busy")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True, help="the live service, e.g. http://$(hostname):7860")
    ap.add_argument("--config", default=str(REPO / "configs/recorded_runs.yaml"))
    ap.add_argument("--out", default=str(REPO / "results/deploy/recorded"))
    ap.add_argument("--allow-mock", action="store_true", help="accept a --mock service (interface tests only; never publish)")
    a = ap.parse_args()
    url = a.url.rstrip("/")
    cfg = yaml.safe_load(open(a.config))
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty; choose a new folder (nothing is overwritten)")
    out.mkdir(parents=True, exist_ok=True)

    health, version = get(url + "/health"), get(url + "/api/version")
    if not a.allow_mock:
        assert health.get("mode") == "live" and health.get("gpu"), f"the service is not live on a GPU: {health.get('mode')}"
    print("service:", health["gpu"], "commit", health["commit"], "vlm", health["vlm"], "coders", health["coders"], flush=True)

    jobs = []   # (image entry, mode, query, form fields, file)
    if cfg.get("examples"):
        ex = get(url + "/api/examples")
        for e in ex["openref"]:
            if e.get("has_image"):
                img = {"kind": "example", "key": e["id"]}
                for m in cfg["modes"]:
                    jobs.append((img, m, e["expression"], {"example_id": e["id"]}, None))
        for e in ex["refcoco"]:
            if e.get("has_image"):
                img = {"kind": "rcexample", "key": f"{e['split']}:{e['index']}"}
                for m in cfg["modes"]:
                    jobs.append((img, m, e["expression"], {"example_split": e["split"], "example_index": str(e["index"])}, None))
    for p in cfg.get("photos", []):
        f = Path(p["file"]).expanduser()
        if not f.exists():
            raise SystemExit(f"photo not found: {f}")
        img = {"kind": "photo", "key": p["key"], "title": p.get("title", p["key"]), "file": str(f)}
        for q in p["queries"]:
            for m in cfg["modes"]:
                jobs.append((img, m, q, {}, f))

    index, t0 = [], time.time()
    for n, (img, m, q, extra, f) in enumerate(jobs):
        opts = {k: v for k, v in cfg["options"][m].items()}
        if opts.get("vlm") == "true" and not health["vlm"]:
            opts["vlm"] = "false"
        if opts.get("writer") not in health["coders"]:
            opts["writer"] = "qwen"
        fields = {"query": q, "mode": m, **opts, **extra}
        try:
            rec = post_run(url, fields, f)
            err = None
        except RuntimeError as e:
            rec, err = None, str(e)
        name = f"{n:03d}.json"
        json.dump({"request": fields, "image": {k: v for k, v in img.items() if k != "file"},
                   "recorded_at": time.strftime("%Y-%m-%d %H:%M:%S %z"), "gpu": health["gpu"] or health.get("mode"),
                   "service_commit": health["commit"], "error": err, "response": rec},
                  open(out / name, "w"), indent=1)
        index.append({"file": name, "image_kind": img["kind"], "image": img["key"], "mode": m, "query": q, "error": err})
        print(f"[{n + 1}/{len(jobs)}] {img['key']} {m} '{q}': {'ERROR ' + err if err else str(round(rec['total_ms'] / 1000, 1)) + ' s'}", flush=True)
    photos = [{"key": p["key"], "title": p.get("title", p["key"]), "file": str(Path(p["file"]).expanduser())} for p in cfg.get("photos", [])]
    json.dump({"service": {"gpu": health["gpu"] or health.get("mode"), "commit": health["commit"], "vlm": health["vlm"], "coders": health["coders"]},
               "recorded_at": time.strftime("%Y-%m-%d %H:%M:%S %z"), "photos": photos, "runs": index},
              open(out / "index.json", "w"), indent=1)
    bad = sum(1 for x in index if x["error"])
    print(f"recorded {len(index) - bad} runs, {bad} errors, {time.time() - t0:.0f} s; {out}/index.json")


if __name__ == "__main__":
    main()
