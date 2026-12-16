"""E41 analysis (registered c9f9e9c; amendment 1 1bc679e). Written and committed before the full-run records were
read. Control (read first): one record for each of the 412 MEVA clips in eval/sample_ids/e41_meva_person_labels.csv,
no record with an error, and one output per decoded frame on every record. If it fails, nothing is reported.
Measures: on person-positive clips, the share with at least one person detection on some frame (clip-level recall
proxy) and the mean share of frames with a detection; the same on person-unlabelled clips for contrast; Wilson 95
percent intervals for the clip shares. Detections are the API outputs as returned (the predictor's own output
probability threshold); no further threshold is applied.
Decision rule (registered): recall proxy below 0.80 -> every SurveillanceVQA result is reported with
person-dependent questions separated and a perception-limit statement; otherwise as is.
Manual-check list (registered): up to 30 person-positive clips with no detection and 30 with detections, drawn with
seed 4, written to results/e41/e41_manual_check.csv with empty person_visible and notes columns, to be filled by hand
before the result is interpreted.
Amendments 7 and 8 (d7ce9f2, aa482b7; this change committed before the E41 run and before any measure was computed):
a clip whose record is a memory-guard stop (MEM_GUARD_PRECHECK, or MemGuard: MEM_GUARD) is a registered exclusion:
it leaves the denominators and is listed with its frame count and label; counts per label group are reported beside
the result. Any other error, or a record without one output per decoded frame, still fails the control. SAM 3.1
tracks at most 16 objects (max_num_objects=16); clip-level presence is unaffected, per-frame counts are not reported.
Usage: python scripts/e41_analyze.py"""
import csv, hashlib, json, math, random, sys
from pathlib import Path

REC = "results/e41/e41_sam31_records.jsonl"
LAB = "eval/sample_ids/e41_meva_person_labels.csv"
OUT, MAN = "results/e41/e41_results.json", "results/e41/e41_manual_check.csv"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()  # noqa: E731


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def is_guard(r):
    """Memory-guard stop recorded by scripts/e40_video.py (amendment 7): pre-check or per-frame guard."""
    e = r.get("error") or ""
    return e.startswith("MEM_GUARD_PRECHECK") or e.startswith("MemGuard: MEM_GUARD")


def main():
    labels = {r["clip_id"]: r for r in csv.DictReader(open(LAB))}
    recs = {}
    for l in open(REC):
        if l.strip():
            r = json.loads(l)
            assert r["video"] not in recs, f"duplicate {r['video']}"
            recs[r["video"]] = r
    guard = sorted(c for c, r in recs.items() if is_guard(r))
    keep = {c: r for c, r in recs.items() if c not in set(guard)}
    ctl = {"labels": len(labels), "records": len(recs), "keys_equal": set(recs) == set(labels),
           "guard_excluded": len(guard),
           "errors": sum(bool(r["error"]) and not is_guard(r) for r in recs.values()),
           "frames_ok": sum(bool(r["frames_ok"]) for r in keep.values()), "clips_analysed": len(keep)}
    ctl["passed"] = (len(labels) == 412 and ctl["keys_equal"] and ctl["errors"] == 0 and ctl["frames_ok"] == len(keep)
                     and len(keep) > 0)
    print("control", json.dumps(ctl))
    if not ctl["passed"]:
        sys.exit("[STOP] control failed: E41 not summarised")
    excluded = [{"clip_id": c, "frames": recs[c]["decoded_frames"], "frames_out": recs[c].get("frames_out"),
                 "person_positive": labels[c]["person_positive"] == "1", "error": recs[c]["error"]} for c in guard]
    per = {}
    for c, r in keep.items():
        n = r["decoded_frames"]
        det = sum(1 for t in range(n) if r["frames"][str(t)]["ids"])
        per[c] = {"any": det > 0, "frame_share": det / n, "positive": labels[c]["person_positive"] == "1"}
    res = {"experiment": "E41", "inputs": {REC: sha(REC), LAB: sha(LAB)}, "control": ctl,
           "excluded_by_guard": {"clips": len(excluded),
                                 "person_positive": sum(e["person_positive"] for e in excluded),
                                 "person_unlabelled": sum(not e["person_positive"] for e in excluded),
                                 "frames": sorted(e["frames"] for e in excluded), "list": excluded},
           "note_object_cap": "SAM 3.1 tracks at most 16 objects (max_num_objects=16); clip-level presence is "
                              "unaffected; per-frame person counts are capped and not reported"}
    for grp, flag in (("person_positive", True), ("person_unlabelled", False)):
        cs = [c for c in per if per[c]["positive"] == flag]
        k = sum(per[c]["any"] for c in cs)
        res[grp] = {"clips": len(cs), "with_detection": k, "share": round(k / len(cs), 4) if cs else None,
                    "wilson95": wilson(k, len(cs)),
                    "mean_frame_share": round(sum(per[c]["frame_share"] for c in cs) / len(cs), 4) if cs else None}
    rp = res["person_positive"]["share"]
    res["decision"] = ("below 0.80: SurveillanceVQA results reported with person-dependent questions separated and a "
                       "perception-limit statement") if rp is not None and rp < 0.80 else "at or above 0.80: reported as is"
    rng = random.Random(4)
    miss = sorted(c for c in per if per[c]["positive"] and not per[c]["any"])
    hit = sorted(c for c in per if per[c]["positive"] and per[c]["any"])
    pick = [("positive_no_detection", c) for c in (rng.sample(miss, 30) if len(miss) > 30 else miss)]
    pick += [("positive_with_detection", c) for c in (rng.sample(hit, 30) if len(hit) > 30 else hit)]
    with open(MAN, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group", "clip_id", "path", "matched_words", "person_visible", "notes"])
        for g, c in pick:
            w.writerow([g, c, labels[c]["path"], labels[c]["matched_words"], "", ""])
    res["manual_check"] = {"file": MAN, "positive_no_detection": len(miss), "positive_with_detection": len(hit),
                           "listed": len(pick), "status": "to be filled by hand before interpretation"}
    Path(OUT).write_text(json.dumps(res, indent=1))
    out = {k: res[k] for k in ("person_positive", "person_unlabelled", "decision", "manual_check")}
    out["excluded_by_guard"] = {k: v for k, v in res["excluded_by_guard"].items() if k != "list"}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
