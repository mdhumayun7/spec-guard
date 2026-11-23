#!/usr/bin/env python
"""E30 and E31 runs: the registered systems, unchanged, on new benchmarks (docs/experiments.md).

Each row is answered through deploy/pipeline.py, the code of the D1 demo, which imports the
experiment code (src/specguard) and was checked against the archived runs (D1 bench: E28 route 100
of 100, route-T boxes 50 of 50; E24 execution 50 of 50, B0 50 of 50). Nothing is tuned.
  E30 (gRefCOCO): the E28 router (Qwen2.5-Coder-7B normaliser, decidable route, template or C5-G
      program, SAM 3 at 0.40, no fallback), and Qwen3-VL-8B with the frozen E17 S1 prompt.
  E31 (Ref-Adv-s): the E24 Spec-Guard (C5 DeepSeek-Coder-V2-Lite program at SAM 3 0.30, whole-image
      rule, PropTest-style test, fallback to the corrected B0), and Qwen3-VL-8B (S1 prompt).
Rows are split into shards by position (row i goes to shard i mod n). A shard resumes: rows already
in its output file are skipped. A row that raises is recorded with the error and an empty answer.
Usage: python scripts/e30_e31_run.py --exp e30 --split testA --shard 0 --nshards 2
       python scripts/e30_e31_run.py --exp e31 --shard 0 --nshards 1
"""
import argparse
import json
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "deploy"))
from pipeline import Pipeline, git_commit, load_config  # noqa: E402

KEEP = ("route", "route_reason", "normalised", "program_source", "answer_boxes", "fallback_used", "routed", "route_reasons",
        "program_box", "b0_box", "total_ms", "stages_ms", "peak_gpu_mib", "execution", "spec_guard", "property_test", "program")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", choices=["e30", "e31", "e32"], required=True, help="e32: the E30 systems on the E32 confirmation sample")
    ap.add_argument("--split", default="testA", help="E30 only: testA or testB")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--no-vlm", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="first N rows of the shard (smoke test only)")
    a = ap.parse_args()
    man = REPO / ("eval/sample_ids/" + {"e30": f"e30_grefcoco_{a.split}.jsonl", "e31": "e31_refadv_s.jsonl",
                                         "e32": "e32_grefcoco_conf.jsonl"}[a.exp])
    rows = [json.loads(l) for l in open(man)]
    rows = [r for i, r in enumerate(rows) if i % a.nshards == a.shard]
    if a.limit:
        rows = rows[:a.limit]
    tag = {"e30": f"e30_{a.split}", "e31": "e31", "e32": "e32_conf"}[a.exp]
    out = REPO / f"results/{a.exp}/runs/{tag}_shard{a.shard}of{a.nshards}{'_smoke' if a.limit else ''}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():  # a job stopped mid-write can leave a cut last line; keep whole records only
        good, cut = [], 0
        for l in open(out):
            try:
                done.add(json.loads(l)["id"])
                good.append(l if l.endswith("\n") else l + "\n")
            except (json.JSONDecodeError, KeyError):
                cut += 1
        if cut:
            out.write_text("".join(good))
            print(f"removed {cut} incomplete line(s) left by a stopped job; those rows run again", flush=True)
    print(f"{tag} shard {a.shard}/{a.nshards}: {len(rows)} rows, {len(done)} already done -> {out}", flush=True)

    from PIL import Image
    cfg = load_config()
    coders = ("qwen", "deepseek") if a.exp == "e31" else ("qwen",)
    pipe = Pipeline(cfg, with_vlm=not a.no_vlm, coders=coders)
    print("cold start", pipe.cold, "commit", git_commit(), flush=True)
    t0, n = time.time(), 0
    with open(out, "a") as f:
        for r in rows:
            if r["id"] in done:
                continue
            rec, err = {}, None
            try:
                pil = Image.open(r["image"])
                if a.exp in ("e30", "e32"):
                    full = pipe.run(pil, r["expression"], spec_guard_fallback=False, compare_vlm=not a.no_vlm, writer="qwen")
                else:
                    full = pipe.run_refcoco(pil, r["expression"], writer="deepseek", condition="c5", proptest=True, compare_vlm=not a.no_vlm)
                rec = {k: full[k] for k in KEEP if k in full}
                if "vlm" in full:
                    rec["vlm_boxes"], rec["vlm_raw"] = full["vlm"]["boxes"], full["vlm"]["raw"][:300]
                if full.get("image_size") != [r["width"], r["height"]]:
                    err = f"image size {full.get('image_size')} differs from the manifest {[r['width'], r['height']]}"
            except Exception as e:  # recorded, scored as an empty answer
                err = f"{type(e).__name__}: {e}"[:300]
                traceback.print_exc()
                if "out of memory" in str(e).lower() or "CUDA error" in str(e):
                    # an infrastructure failure, not an answer: nothing is written for this row; the job
                    # stops and the watcher resubmits it, so the row is run again (E30 amendment 1)
                    print(f"[FATAL] {err}; row {r['id']} not recorded", flush=True)
                    sys.exit(3)
            f.write(json.dumps({"id": r["id"], "error": err, "commit": git_commit(), **rec}) + "\n")
            f.flush()
            n += 1
            if n % 25 == 0:
                print(f"{n} rows, {(time.time() - t0) / n:.2f} s per row", flush=True)
    print(f"done: {n} rows in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
