"""E40/E41 amendment 6 control: records produced with --evict --offload-outputs (suffix given)
must equal the original records (object ids equal on every frame, boxes and probabilities
within 1e-3, same frame set, no error); the longest E41 clip must complete. Reports exact-zero
agreement, GPU peak and RSS beside the amendment-5 evict-only peaks of the same videos."""
import json, sys, os
SUF, LONG = sys.argv[1], sys.argv[2]
RUNS = [("e40", "link2_sam31"), ("e40", "link2_sam3"), ("e41", "e41_sam31")]
def load(f): return [json.loads(l) for l in open(f)] if os.path.exists(f) else None
rep, ok = {}, True
for d, run in RUNS:
    C = load(f"results/{d}/{run}{SUF}_records.jsonl")
    if not C: rep[run] = "MISSING"; ok = False; continue
    O = {(r["video"], r["prompt"]): r for r in load(f"results/{d}/{run}_records.jsonl")}
    EV = {(r["video"], r["prompt"]): r for r in (load(f"results/{d}/{run}_evictctl_records.jsonl") or [])}
    rows = []
    for c in C:
        o = O.get((c["video"], c["prompt"]))
        if o is None or c.get("error"): rows.append({"video": c["video"], "prompt": c["prompt"], "passed": False, "why": "no original or error"}); ok = False; continue
        fo, fc = o["frames"], c["frames"]; idm = 0; bd = pd = 0.0
        if set(fo) != set(fc): idm = len(set(fo) ^ set(fc))
        for k in set(fo) & set(fc):
            a, b = fo[k], fc[k]
            if a["ids"] != b["ids"]: idm += 1; continue
            for x, y in zip(a["boxes"], b["boxes"]): bd = max([bd] + [abs(p - q) for p, q in zip(x, y)])
            pd = max([pd] + [abs(p - q) for p, q in zip(a["probs"], b["probs"])])
        p = idm == 0 and bd <= 1e-3 and pd <= 1e-3
        ok &= p
        ev = EV.get((c["video"], c["prompt"]), {})
        rows.append({"video": c["video"], "prompt": c["prompt"], "frames": c["decoded_frames"], "ids_mismatch_frames": idm,
                     "max_box_diff": bd, "max_prob_diff": pd, "exact": idm == 0 and bd == 0 and pd == 0, "passed": p,
                     "peak_gb_offload": c.get("peak_gb"), "peak_gb_evict_only": ev.get("peak_gb"), "rss_gb_offload": c.get("rss_gb"),
                     "offload_flag": c.get("offload")})
    rep[run] = rows
L = load(f"results/e41/e41_sam31{LONG}_records.jsonl")
long_ok = bool(L) and all(r.get("frames_ok") and r.get("error") is None for r in L)
rep["long_clip"] = [{k: r.get(k) for k in ("video", "decoded_frames", "frames_out", "frames_ok", "error", "peak_gb", "rss_gb", "offload")} for r in (L or [])]
out = {"control": sys.argv[4] if len(sys.argv) > 4 else "amendment 6 offload identity", "suffix": SUF, "long_suffix": LONG, "passed": bool(ok and long_ok),
       "pairs_passed": bool(ok), "long_clip_ok": long_ok, "report": rep}
json.dump(out, open(sys.argv[3] if len(sys.argv) > 3 else "results/e40/offload_control.json", "w"), indent=1)
print("OFFLOAD_CONTROL_PASSED" if out["passed"] else "OFFLOAD_CONTROL_FAILED", "pairs", ok, "long", long_ok)
