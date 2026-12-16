"""Attribute live CUDA memory in a torch memory snapshot to the sam3 source lines that allocated it."""
import pickle, sys, collections
for path in sys.argv[1:]:
    s = pickle.load(open(path, "rb"))
    agg, cnt, tot = collections.Counter(), collections.Counter(), 0
    for seg in s["segments"]:
        for b in seg["blocks"]:
            if b.get("state") != "active_allocated": continue
            tot += b["size"]
            fr = [f for f in (b.get("frames") or []) if "/sam3/" in f.get("filename", "")][:2]
            key = " <- ".join(f'{f["filename"].split("/sam3/")[-1]}:{f["line"]} {f["name"]}' for f in fr) or "(allocated before recording or no sam3 frame)"
            agg[key] += b["size"]; cnt[key] += 1
    print(f"\n== {path}: live {tot/1e9:.2f} GB")
    for k, v in agg.most_common(15): print(f"  {v/1e9:8.2f} GB  n={cnt[k]:6d}  {k}")
