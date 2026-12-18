"""E40 link 2 and E41 (registered c9f9e9c; amendment 1 at 1bc679e). Video runs with the sam3 package.
--task link2: the committed link-2 samples (eval/sample_ids/e40_link2_{nextgqa,meva}.csv), each prompt on each video,
              with --model sam3 or sam3.1.
--task e41:   every MEVA test clip (eval/sample_ids/e41_meva_person_labels.csv), prompt "person", SAM 3.1 only.
Per (video, prompt): start_session once per video, reset_session before each prompt, text prompt on frame 0,
propagate over every frame. Stored per frame: object ids, probabilities, boxes as the API returns them (masks are
not stored). Frames are kept on CPU. The D48 keyword filter is applied to init_state for both models and what it
drops is recorded (expected: offload_state_to_cpu for SAM 3.1, nothing for SAM 3).
Checks that stop the run: the first output of a model lacks out_obj_ids, out_probs or out_boxes_xywh; a CUDA
out-of-memory error. Any other per-video exception is recorded and the run continues. Resumable.
Technical rule (registered): one output per frame; frames_out is compared with the decoded frame count.
Usage: python scripts/e40_video.py --task link2 --model sam3.1 [--limit N]   (N > 0 writes _smoke files)"""
import resource
import subprocess, re
import argparse, csv, inspect, json, os, time

import cv2
import torch

ap = argparse.ArgumentParser()
ap.add_argument("--task", choices=["link2", "e41"], required=True)
ap.add_argument("--model", choices=["sam3", "sam3.1"], required=True)
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--index", type=int, default=-1)  # E40 amendment 4: one video per process
ap.add_argument("--count", action="store_true")  # print the number of videos and exit
ap.add_argument("--evict", action="store_true")  # amendment 5: evict_cached_frame_outputs during propagation
ap.add_argument("--out-suffix", default="")  # amendment 5: write to a separate records file (control runs)
ap.add_argument("--offload-outputs", action="store_true")  # amendment 6: offload_output_to_cpu_for_eval on every tracker module
ap.add_argument("--state-cpu31", action="store_true")  # diagnostic: SAM 3.1 storage_device=cpu (library option, not passed by the outer init_state)
ap.add_argument("--mem-history", default="")  # diagnostic: CUDA allocation history; snapshot written after each prompt
ap.add_argument("--tracker-state-cpu", action="store_true")  # amendment 7: tracker init_state offload_state_to_cpu=True
args = ap.parse_args()
assert not (args.task == "e41" and args.model != "sam3.1"), "E41 is registered for SAM 3.1 only"

REQ = ("out_obj_ids", "out_probs", "out_boxes_xywh")
OUTD = "results/e40" if args.task == "link2" else "results/e41"
os.makedirs(OUTD, exist_ok=True)
tag = f"{args.task}_{args.model.replace('.', '')}{'_smoke' if args.limit else ''}{args.out_suffix}"
OUT, META = f"{OUTD}/{tag}_records.jsonl", f"{OUTD}/{tag}_meta.json"

jobs = []
if args.task == "link2":
    for ds in ("nextgqa", "meva"):
        for r in csv.DictReader(open(f"eval/sample_ids/e40_link2_{ds}.csv")):
            vid = r.get("video_id") or r.get("clip_id")
            jobs.append((ds, vid, r["path"], r["prompts"].split("|")))
else:
    for r in csv.DictReader(open("eval/sample_ids/e41_meva_person_labels.csv")):
        jobs.append(("meva", r["clip_id"], r["path"], ["person"]))
if args.limit:
    jobs = jobs[: args.limit]
for _, vid, path, _ in jobs:
    assert os.path.exists(path), f"missing video {vid}: {path}"
if args.count:
    print(len(jobs)); raise SystemExit(0)
if args.index >= 0:
    jobs = [jobs[args.index]]

def decoded_frames(path):
    cap, n = cv2.VideoCapture(path), 0
    while cap.grab():
        n += 1
    cap.release()
    return n

done = set()
if os.path.exists(OUT):
    for l in open(OUT):
        if l.strip():
            d = json.loads(l); done.add((d["dataset"], d["video"], d["prompt"]))

if all((ds, vid, p) in done for ds, vid, _, ps in jobs for p in ps):
    print("ALL_DONE_FOR_THIS_PROCESS"); raise SystemExit(0)
from sam3.model_builder import build_sam3_predictor  # noqa: E402
t0 = time.time()
pred = build_sam3_predictor(checkpoint_path=None, version=args.model, use_fa3=False)
meta = {"task": args.task, "model": args.model, "predictor": type(pred).__name__, "load_s": round(time.time() - t0, 1),
        "init_state_dropped": {}, "first_output": None, "n_jobs": len(jobs)}
_orig_init = pred.model.init_state
_allowed = set(inspect.signature(_orig_init).parameters)
meta["init_state_params"] = sorted(_allowed)
def _init_filtered(**kw):  # D48
    if "input_is_mp4" in _allowed and "input_is_mp4" not in kw:
        kw["input_is_mp4"] = str(kw.get("resource_path", "")).endswith(".mp4")
    meta["init_state_dropped"].update({k: str(v) for k, v in kw.items() if k not in _allowed})
    _st = _orig_init(**{k: v for k, v in kw.items() if k in _allowed})
    if args.state_cpu31 and args.model == "sam3.1":
        meta["state_cpu31_before"] = str(_st.get("storage_device"))
        _st["storage_device"] = torch.device("cpu"); _st["offload_state_to_cpu"] = True
    return _st
pred.model.init_state = _init_filtered
if args.offload_outputs:  # amendment 6
    _hits = []
    for _n, _m in pred.model.named_modules():
        if hasattr(_m, "offload_output_to_cpu_for_eval"):
            _m.offload_output_to_cpu_for_eval = True
            _hits.append([_n or "<root>", type(_m).__name__, bool(_m.training)])
    print("OFFLOAD_OUTPUTS_SET", _hits, flush=True)
    if not _hits:
        raise SystemExit("[STOP] no module has offload_output_to_cpu_for_eval")
    meta["offload_outputs"] = _hits
if args.tracker_state_cpu:  # amendment 7
    _tw = []
    for _n, _m in pred.model.named_modules():
        _f = getattr(_m, "init_state", None)
        if _f is None:
            continue
        try:
            _ps = inspect.signature(_f).parameters
        except (TypeError, ValueError):
            continue
        if "offload_state_to_cpu" in _ps and "cached_features" in _ps:
            def _mk(orig):
                def _w(*a, **kw):
                    kw.setdefault("offload_state_to_cpu", True)
                    return orig(*a, **kw)
                return _w
            _m.init_state = _mk(_f)
            _tw.append([_n or "<root>", type(_m).__name__])
    print("TRACKER_STATE_CPU_SET", _tw, flush=True)
    if not _tw:
        raise SystemExit("[STOP] no tracker init_state with cached_features and offload_state_to_cpu")
    meta["tracker_state_cpu"] = _tw
if args.tracker_state_cpu and args.model == "sam3.1":  # amendment 9: device-aware helpers (see device_helpers_patch.py)
    import sam3.model.video_tracking_multiplex as _vtm
    import sam3.model.video_tracking_multiplex_demo as _vtmd
    def _append_dev(d1, d2, k1, k2, dim=0, strict=True):
        if strict:
            assert k1 in d1, f"{k1} not found"
        else:
            if k1 not in d1:
                return
        x = d2[k2]
        if hasattr(d1[k1], "device") and hasattr(x, "to"):
            x = x.to(device=d1[k1].device)
        d1[k1] = torch.cat([d1[k1], x], dim=dim)
    def _merge_dev(d1, d2, k1, k2, d2_idx, strict=True):
        if strict:
            assert k1 in d1, f"{k1} not found"
        else:
            if k1 not in d1:
                return
        d1[k1][d2_idx] = d2[k2].to(device=d1[k1].device, dtype=d1[k1].dtype)
    _pt = []
    for _mod in (_vtm, _vtmd):
        for _nm, _fn in (("_append", _append_dev), ("_merge", _merge_dev)):
            if hasattr(_mod, _nm):
                setattr(_mod, _nm, _fn)
                _pt.append(_mod.__name__ + "." + _nm)
    print("DEVICE_HELPERS_PATCHED", _pt, flush=True)
    if not {"sam3.model.video_tracking_multiplex._append", "sam3.model.video_tracking_multiplex._merge"} <= set(_pt):
        raise SystemExit("[STOP] device helpers not found in sam3.model.video_tracking_multiplex")
    meta["device_helpers_patched"] = _pt
if args.mem_history:
    os.makedirs(os.path.dirname(args.mem_history), exist_ok=True)
    torch.cuda.memory._record_memory_history(max_entries=200000)
    meta["mem_history"] = args.mem_history

def tolist(x):
    return x.tolist() if hasattr(x, "tolist") else list(x)

# E40/E41 memory guard: stop one video cleanly before the cluster's per-job GPU limit (shards x 1019 MiB).
def _guard_limit():
    jid = os.environ.get("SLURM_JOB_ID", "")
    lf = f"/var/run/slurm-gpu-shards/{jid}.limit"
    if jid and os.path.exists(lf):
        return int(open(lf).read().strip()), lf
    if jid:
        out = subprocess.run(["scontrol", "show", "job", jid], capture_output=True, text=True).stdout
        m = re.search(r"gres/shard[=:](\d+)", out)
        if m: return int(m.group(1)) * (95830 // 94), "scontrol"
        raise SystemExit("[STOP] memory guard: job limit unknown")
    return None, "not in SLURM"
GUARD_LIMIT_MIB, _gsrc = _guard_limit()
GUARD_MARGIN_MIB = int(os.environ.get("E40_GUARD_MARGIN_MIB", "6144"))
meta["guard"] = {"limit_mib": GUARD_LIMIT_MIB, "margin_mib": GUARD_MARGIN_MIB, "source": _gsrc}
print("MEM_GUARD_SET", meta["guard"], flush=True)
def _smi_mib():
    try:
        out = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=20).stdout
        for line in out.splitlines():
            a = [x.strip() for x in line.split(",")]
            if len(a) == 2 and a[0] == str(os.getpid()): return int(a[1])
    except Exception:  # noqa: BLE001
        return None
    return None
class MemGuard(RuntimeError):
    pass
_G = {"offset": None, "n": 0}
def guard_check(rec):
    if GUARD_LIMIT_MIB is None: return
    res = torch.cuda.memory_reserved() / 2**20
    _G["n"] += 1
    if _G["offset"] is None or _G["n"] % 50 == 0:
        sm = _smi_mib()
        if sm is not None: _G["offset"] = max(0.0, sm - res)
    used = res + (_G["offset"] or 0.0)
    prev = rec.get("_guard_prev")
    if prev is not None: rec["guard_max_frame_rise_mib"] = max(rec.get("guard_max_frame_rise_mib", 0), round(used - prev))
    rec["_guard_prev"] = used
    rec["guard_max_used_mib"] = max(rec.get("guard_max_used_mib", 0), round(used))
    if used > GUARD_LIMIT_MIB - GUARD_MARGIN_MIB:
        raise MemGuard(f"MEM_GUARD used~{used:.0f} MiB > limit {GUARD_LIMIT_MIB} - margin {GUARD_MARGIN_MIB} at frame {len(rec['frames'])}")

torch.cuda.reset_peak_memory_stats()
with open(OUT, "a") as f:
    for ds, vid, path, prompts in jobs:
        todo = [p for p in prompts if (ds, vid, p) not in done]
        if not todo:
            continue
        n_dec = decoded_frames(path)
        # amendment 7: SAM 3 holds all frames on the GPU (3 x 1008 x 1008 float32 each) plus about 8 GiB of model and work memory
        if args.model == "sam3" and GUARD_LIMIT_MIB is not None:
            _est = n_dec * 3 * 1008 * 1008 * 4 / 2**20 + 8192
            if _est > GUARD_LIMIT_MIB - GUARD_MARGIN_MIB:
                for p in todo:
                    f.write(json.dumps({"dataset": ds, "video": vid, "prompt": p, "model": args.model, "decoded_frames": n_dec,
                                        "frames": {}, "frames_out": 0, "frames_ok": False, "evict": args.evict,
                                        "tracker_state_cpu": args.tracker_state_cpu,
                                        "error": f"MEM_GUARD_PRECHECK frames on GPU ~{_est:.0f} MiB > limit {GUARD_LIMIT_MIB} - margin {GUARD_MARGIN_MIB}"}) + "\n")
                    f.flush()
                print("MEM_GUARD_PRECHECK", vid, n_dec, round(_est), flush=True)
                continue
        sid = None
        try:
            # E40 amendment 4: SAM 3 also keeps its tracking state on CPU; SAM 3.1 does not accept the option (D48)
            sid = pred.handle_request(dict(type="start_session", resource_path=path, offload_video_to_cpu=True,
                                           offload_state_to_cpu=(args.model == "sam3")))["session_id"]
            for p in todo:
                rec = {"dataset": ds, "video": vid, "prompt": p, "model": args.model, "decoded_frames": n_dec,
                       "frames": {}, "error": None}
                t1 = time.time()
                torch.cuda.reset_peak_memory_stats()
                try:
                    pred.handle_request(dict(type="reset_session", session_id=sid))
                    pred.handle_request(dict(type="add_prompt", session_id=sid, frame_index=0, text=p))
                    for resp in pred.handle_stream_request(dict(type="propagate_in_video", session_id=sid,
                                                                     evict_cached_frame_outputs=args.evict)):
                        o = resp["outputs"]
                        if meta["first_output"] is None:
                            missing = [k for k in REQ if k not in o]
                            bx = o.get("out_boxes_xywh")
                            meta["first_output"] = {"keys": sorted(map(str, o)), "missing": missing,
                                                    "box_max": float(bx.max()) if hasattr(bx, "max") and getattr(bx, "size", 1) else None}
                            json.dump(meta, open(META, "w"), indent=1)
                            if missing:
                                raise SystemExit(f"[STOP] output keys missing for {args.model}: {missing}")
                        rec["frames"][int(resp["frame_index"])] = {"ids": tolist(o["out_obj_ids"]),
                                                                   "probs": [round(float(v), 4) for v in tolist(o["out_probs"])],
                                                                   "boxes": [[round(float(c), 5) for c in b] for b in tolist(o["out_boxes_xywh"])]}
                        guard_check(rec)
                except SystemExit:
                    raise
                except Exception as e:  # noqa: BLE001
                    if "out of memory" in str(e).lower():
                        raise
                    rec["error"] = f"{type(e).__name__}: {e}"[:300]
                rec["frames_out"] = len(rec["frames"])
                rec.pop("_guard_prev", None)
                rec["frames_ok"] = rec["frames_out"] == n_dec
                rec["s"] = round(time.time() - t1, 1)
                rec["peak_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 2)
                rec["rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
                rec["offload"] = args.offload_outputs
                rec["tracker_state_cpu"] = args.tracker_state_cpu
                if args.mem_history:
                    torch.cuda.memory._dump_snapshot(f"{args.mem_history}_{vid}_{p}.pickle")
                rec["evict"] = args.evict
                f.write(json.dumps(rec) + "\n"); f.flush()
        except SystemExit:
            raise
        except Exception as e:  # noqa: BLE001
            if "out of memory" in str(e).lower():
                raise
            for p in todo:
                f.write(json.dumps({"dataset": ds, "video": vid, "prompt": p, "model": args.model, "decoded_frames": n_dec,
                                    "frames": {}, "frames_out": 0, "frames_ok": False,
                                    "error": f"session: {type(e).__name__}: {e}"[:300]}) + "\n")
            f.flush()
        finally:
            if sid is not None:
                try:
                    pred.handle_request(dict(type="close_session", session_id=sid))
                except Exception:  # noqa: BLE001
                    pass

recs = [json.loads(l) for l in open(OUT) if l.strip()]
meta.update({"records": len(recs), "errors": sum(bool(r["error"]) for r in recs),
             "frames_ok": sum(r["frames_ok"] for r in recs),
             "with_any_object": sum(any(fr["ids"] for fr in r["frames"].values()) for r in recs),
             "peak_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2), "elapsed_s": round(time.time() - t0, 1)})
json.dump(meta, open(META, "w"), indent=1)
print(json.dumps({k: meta[k] for k in ("task", "model", "predictor", "init_state_dropped", "first_output", "records",
                                       "errors", "frames_ok", "with_any_object", "peak_gb", "elapsed_s")}, indent=1))
print("E40_VIDEO_DONE")
