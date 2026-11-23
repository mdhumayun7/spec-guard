#!/usr/bin/env python
"""Export the offline showcase as a static site for GitHub Pages (no server, no GPU).

Every API answer the interface needs in offline mode is written once as a JSON file; the page
detects the static build (data-static on <html>) and reads these files instead of calling the
service, filtering row lists in the browser. Same code, same archived numbers, no new computation
beyond what the service computes at start-up (including the 77 reproduction controls).

Run on the cluster login node from the repository itself: the images, the RefCOCO annotations and
the E18 post-D34 records are found through configs/deploy.yaml, exactly as the service finds them.
OpenRef and COCO images are exported as reduced JPEG copies (longest side
1024 px and 640 px); every archived RefCOCO program and property test is included, in small files
the page loads when a row is opened. Kept under 1 GB; the same folder serves GitHub Pages and a
static Hugging Face Space (both limited to 1 GB).
Usage: python deploy/export_static.py --out ~/hpc-prog/humayun/specguard_site [--no-coco] [--no-programs]
"""
import argparse
import importlib
import json
import re
import shutil
import sys
from pathlib import Path

CHUNK = 250    # rows per detail file
PCHUNK = 50    # rows per program file (every archived program and test of those rows)


def safe(s):
    return re.sub(r"[^A-Za-z0-9_-]", "_", s)


def reduce(src, dst, side, quality=82, exif=False):
    """Reduced JPEG copy; boxes stay in the original pixel coordinates (the page scales the picture).
    exif=True applies the EXIF rotation first, as the service does for an uploaded photograph."""
    from PIL import Image, ImageOps
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src)
    if exif:
        im = ImageOps.exif_transpose(im)
    im = im.convert("RGB")
    im.thumbnail((side, side), Image.LANCZOS)
    im.save(dst, "JPEG", quality=quality, optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=str(Path(__file__).resolve().parents[1]), help="repository root (default: this one)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-images", action="store_true", help="no OpenRef or COCO images")
    ap.add_argument("--no-coco", action="store_true", help="no COCO images (RefCOCO rows show boxes only)")
    ap.add_argument("--no-programs", action="store_true", help="no RefCOCO program and test text")
    ap.add_argument("--coco-side", type=int, default=640, help="longest side of the exported COCO copies (px)")
    ap.add_argument("--recorded", default=str(Path(__file__).resolve().parents[1] / "results/deploy/recorded"),
                    help="runs recorded from the live service by deploy/record_runs.py (replayed by the Run button)")
    ap.add_argument("--no-photos", action="store_true", help="leave the recorded photographs (and their runs) out")
    ap.add_argument("--or-side", type=int, default=1024, help="longest side of the exported OpenRef copies (px)")
    a = ap.parse_args()
    root, out = Path(a.bundle).expanduser().resolve(), Path(a.out).expanduser().resolve()
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty; choose a new folder")
    sys.path.insert(0, str(root / "deploy"))
    app = importlib.import_module("app")
    from pipeline import git_commit, load_config
    from refcoco import RefcocoReplay
    from replay import Replay
    import results as RES

    cfg = load_config()
    data_root = root / "data/openref"
    rp = Replay(str(data_root) if data_root.exists() else cfg.get("data_root"))
    rc = RefcocoReplay(str(root / "store") if (root / "store").exists() else cfg.get("store"))
    d = out / "data"
    (d / "or").mkdir(parents=True)
    w = lambda p, obj: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(obj, separators=(",", ":"))))  # noqa: E731

    summary = RES.summary()
    summary["refcoco_controls"] = app.refcoco_controls(rc)
    w(d / "summary.json", summary)
    commit = git_commit()
    w(d / "version.json", {"commit": commit, "python": "static", "models": cfg["models"],
                           "coders": {k: v["label"] for k, v in cfg["coders"].items()}, "coders_loaded": [],
                           "refcoco": cfg["refcoco"], "prompts": cfg["prompts"], "tau": cfg["tau"],
                           "limits": cfg["limits"], "timeout_s": cfg["execution"]["timeout_s"], "mode": "offline"})

    # OpenRef rows: one list for filtering, one file per row, images copied next to them
    recs = rp.all_records()
    lst = []
    for rid, r in recs.items():
        row = dict(r)
        row["siblings"] = rp.siblings(rid)
        p = rp.image_path(rid)
        row["has_image"] = bool(p) and not a.no_images
        if row["has_image"]:
            rel = f"img/or/{safe(r['image'])}.jpg"
            if not (d / rel).exists():
                reduce(p, d / rel, a.or_side)
            row["static_img"] = f"data/{rel}"
        w(d / "or" / f"{safe(rid)}.json", row)
        lst.append({k: r[k] for k in ("id", "category", "variant", "expression", "route", "f1_router", "f1_c5g", "f1_s1")})
    w(d / "or_rows.json", lst)
    ex = []
    for e in cfg.get("examples", []):
        mid = e["manifest_id"]
        rid = next((i for i, r in rp.rows.items() if r["category"] == mid.split("_")[1]), None) if mid.startswith("first_") else mid
        if rid in recs:
            j = json.loads((d / "or" / f"{safe(rid)}.json").read_text())
            ex.append({"id": rid, "expression": j["expression"], "note": e.get("note", ""), "category": j["category"],
                       "has_image": j["has_image"], "static_img": j.get("static_img"), "width": j["width"], "height": j["height"]})
    ex_or = ex

    # RefCOCO family: split catalogue, per-split filter lists, row details in chunks of CHUNK rows,
    # programs and tests in chunks of PCHUNK rows, COCO images as reduced copies (boxes stay in the
    # original pixel coordinates; the page scales the picture to them)
    splits, n_coco, n_prog = [], 0, 0

    def coco_copy(p):
        nonlocal n_coco
        rel = f"img/rc/{p.stem}.jpg"
        if not (d / rel).exists():
            reduce(p, d / rel, a.coco_side)
            n_coco += 1
        return f"data/{rel}"

    for x in rc.splits():
        key = x["key"]
        dd = rc.load(key)
        splits.append({**x, "n": len(dd["rows"]), "systems": [{k: e.get(k) for k in ("id", "label", "kind", "exp", "source", "stack", "cond", "coder")}
                                                               for e in dd["systems"]]})
        sg = next((e for e in dd["systems"] if e["id"] in ("specguard", "c5_ds_specguard")), None)
        flags = []
        for item in rc.query(key, "all", ""):
            if sg:
                item["routed"] = bool((rc.answer(sg, item["index"]) or {}).get("routed"))
            flags.append(item)
        w(d / f"rc_rows_{key}.json", flags)
        psys = [e["id"] for e in dd["systems"] if e.get("_prog") or e.get("_tests")]
        buckets, pbuckets = {}, {}    # file number -> rows; the page asks for floor(index / chunk)
        for i in sorted(dd["rows"]):
            r = rc.row(key, i)
            p = None if (a.no_images or a.no_coco) else rc.image_path(key, i)
            r["has_image"] = p is not None
            if p is not None:
                r["static_img"] = coco_copy(p)
            buckets.setdefault(i // CHUNK, {})[i] = r
            if not a.no_programs:
                progs = {s: v for s in psys if (v := rc.program(key, i, s))}
                if progs:
                    pbuckets.setdefault(i // PCHUNK, {})[i] = progs
                    n_prog += len(progs)
        for b, rows in buckets.items():
            w(d / "rc" / key / f"{b}.json", rows)
        for b, rows in pbuckets.items():
            w(d / "rcp" / key / f"{b}.json", rows)
        print("exported", key, len(dd["rows"]), flush=True)
    w(d / "rc_splits.json", splits)

    # Examples of the live page, and the runs recorded from the live service (replayed by Run)
    ex_rc = []
    for e in app.refcoco_examples(rc):
        p = None if (a.no_images or a.no_coco) else rc.image_path(e["split"], e["index"])
        ex_rc.append({**e, "has_image": p is not None, **({"static_img": coco_copy(p)} if p else {})})
    rec_dir, recorded = Path(a.recorded), None
    if (rec_dir / "index.json").exists():
        idx = json.load(open(rec_dir / "index.json"))
        recorded = {"service": idx["service"], "recorded_at": idx["recorded_at"], "images": {}, "runs": {}, "queries": {}}
        for ph in idx.get("photos", []):
            if a.no_photos or a.no_images:
                continue
            from PIL import Image, ImageOps
            src = Path(ph["file"])
            W, H = ImageOps.exif_transpose(Image.open(src)).size
            rel = f"img/rec/{safe(ph['key'])}.jpg"
            reduce(src, d / rel, 1280, quality=85, exif=True)
            import hashlib
            recorded["images"][ph["key"]] = {"kind": "photo", "title": ph["title"], "static_img": f"data/{rel}", "width": W, "height": H,
                                             "sha256": hashlib.sha256(src.read_bytes()).hexdigest()}   # lets the page recognise an upload of the same file
        for x in idx["runs"]:
            if x["error"] or (x["image_kind"] == "photo" and x["image"] not in recorded["images"]):
                continue
            j = json.load(open(rec_dir / x["file"]))
            rec = j["response"]
            if x["image_kind"] == "photo":
                assert rec["image_size"] == [recorded["images"][x["image"]]["width"], recorded["images"][x["image"]]["height"]], \
                    f"{x['file']}: image size differs from the photograph on disk"
            rec["_recorded"] = {"at": j["recorded_at"], "gpu": j["gpu"], "commit": j["service_commit"], "request": j["request"]}
            w(d / "rec" / x["file"], rec)
            key = f"{x['image']}|{x['mode']}|{' '.join(x['query'].lower().split())}"
            recorded["runs"][key] = f"data/rec/{x['file']}"
            recorded["queries"].setdefault(x["image"], {}).setdefault(x["mode"], []).append(x["query"])
        w(d / "recorded.json", recorded)
        print("recorded runs:", len(recorded["runs"]), " photographs:", len(recorded["images"]), flush=True)
    w(d / "examples.json", {"openref": ex_or, "refcoco": ex_rc,
                            "recorded": [{"key": k, **v} for k, v in (recorded or {}).get("images", {}).items()]})
    if recorded:   # the writers the recorded runs used count as loaded: the page offers them
        ver = json.loads((d / "version.json").read_text())
        ver["coders_loaded"] = recorded["service"]["coders"]
        w(d / "version.json", ver)
    print("COCO copies:", n_coco, " archived programs and tests:", n_prog, flush=True)

    w(d / "health.json", {"status": "ok", "mode": "offline", "static": True, "programs": not a.no_programs, "commit": commit, "started": "static build",
                          "gpu": None, "vlm": bool(recorded and recorded["service"]["vlm"]),
                          "coders": recorded["service"]["coders"] if recorded else [], "busy": False, "queries_served": 0,
                          "recorded": bool(recorded and recorded["runs"]),
                          "archived_files": rp.integrity, "archived_files_refcoco": rc.integrity,
                          "refcoco_image_join": {}, "refcoco_controls": summary["refcoco_controls"]})

    for f in RES.public_figures():   # paper figures for the Findings page (public list only)
        (d / "fig").mkdir(exist_ok=True)
        shutil.copy2(root / f"results/figures/{f['name']}.png", d / "fig" / f"{f['name']}.png")

    st = root / "deploy/static"
    shutil.copytree(st, out / "static", ignore=shutil.ignore_patterns("index.html"))
    html = (st / "index.html").read_text().replace('<html lang="en">', '<html lang="en" data-static="1">')
    html = html.replace('href="/static/', 'href="static/').replace('src="/static/', 'src="static/')
    (out / "index.html").write_text(html)
    (out / ".nojekyll").write_text("")
    shutil.copy2(root / "deploy/pages/README_SITE.md", out / "README.md")   # Hugging Face Space card (static SDK)
    n = sum(1 for _ in out.rglob("*") if _.is_file())
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) / 2**20
    print(f"static site: {out} ({n} files, {size:.0f} MiB); commit {commit}")


if __name__ == "__main__":
    main()
