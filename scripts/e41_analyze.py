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


def main():
    labels = {r["clip_id"]: r for r in csv.DictReader(open(LAB))}
    recs = {}
    for l in open(REC):
        if l.strip():
            r = json.loads(l)
            assert r["video"] not in recs, f"duplicate {r['video']}"
            recs[r["video"]] = r
    ctl = {"labels": len(labels), "records": len(recs), "keys_equal": set(recs) == set(labels),
           "errors": sum(bool(r["error"]) for r in recs.values()), "frames_ok": sum(r["frames_ok"] for r in recs.values())}
    ctl["passed"] = len(labels) == 412 and ctl["keys_equal"] and ctl["errors"] == 0 and ctl["frames_ok"] == len(labels)
    print("control", json.dumps(ctl))
    if not ctl["passed"]:
        sys.exit("[STOP] control failed: E41 not summarised")
    per = {}
    for c, r in recs.items():
        n = r["decoded_frames"]
        det = sum(1 for t in range(n) if r["frames"][str(t)]["ids"])
        per[c] = {"any": det > 0, "frame_share": det / n, "positive": labels[c]["person_positive"] == "1"}
    res = {"experiment": "E41", "inputs": {REC: sha(REC), LAB: sha(LAB)}, "control": ctl}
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
    print(json.dumps({k: res[k] for k in ("person_positive", "person_unlabelled", "decision", "manual_check")}, indent=1))


if __name__ == "__main__":
    main()
