"""SAM 3.1 video inference smoke test (Phase 4, F2). Technical check only; no accuracy is measured.
Pass rule, fixed before the run: session starts, the text prompt is accepted, propagation yields one output per
frame and the frame count equals the manifest's frames column, and no exception is raised.
Clip: the first row of eval/sample_ids/svqa_meva_test_clips_v2.csv by clip_id. Prompt: "person"."""
import csv, json, os, sys, time
import torch
from sam3.model_builder import build_sam3_predictor

MAN = "eval/sample_ids/svqa_meva_test_clips_v2.csv"
CLIPS = "/home/mazaveri/hpc-prog/humayun/Dessertation/data/surveillancevqa/clips/MEVA_v2"
OUT = "results/checks/sam31_smoke.json"

def describe(v):
    if torch.is_tensor(v): return {"type": "tensor", "shape": list(v.shape), "dtype": str(v.dtype)}
    if hasattr(v, "shape"): return {"type": type(v).__name__, "shape": list(v.shape), "dtype": str(getattr(v, "dtype", ""))}
    if isinstance(v, (list, tuple)): return {"type": type(v).__name__, "len": len(v)}
    if isinstance(v, dict): return {"type": "dict", "keys": sorted(map(str, v.keys()))}
    return {"type": type(v).__name__, "value": str(v)[:80]}

def n_objects(out):
    for k in ("out_obj_ids", "obj_ids", "object_ids"):
        if isinstance(out, dict) and k in out:
            return len(out[k])
    return None

row = sorted(csv.DictReader(open(MAN)), key=lambda r: r["clip_id"])[0]
clip = os.path.join(CLIPS, row["clip_id"] + ".mp4")
assert os.path.exists(clip), clip
os.makedirs(os.path.dirname(OUT), exist_ok=True)
res = {"clip_id": row["clip_id"], "manifest_frames": int(row["frames"]), "prompt": "person", "passed": False}
CTRL = os.environ.get("SMOKE_CONTROL_DIR")  # positive control: a JPEG folder known to contain people
if CTRL:
    OUT = "results/checks/sam31_smoke_control.json"
    clip = CTRL
    res = {"clip_id": "sam3_assets_" + os.path.basename(CTRL.rstrip("/")),
           "manifest_frames": len([f for f in os.listdir(CTRL) if f.lower().endswith(".jpg")]),
           "prompt": "person", "control": True,
           "rule": "frames_out equals the JPEG count and at least one object on some frame", "passed": False}
torch.cuda.reset_peak_memory_stats()
t0 = time.time()
pred = build_sam3_predictor(checkpoint_path=None, version="sam3.1", use_fa3=False)
res["predictor"] = type(pred).__name__; res["load_s"] = round(time.time() - t0, 1)
# Workaround for sam3 e5c4f02: Sam3BasePredictor.start_session passes keyword arguments that the SAM 3.1
# multiplex init_state does not accept. Filter them in this process only (the package is not edited) and record them.
import inspect
_orig_init = pred.model.init_state
_allowed = set(inspect.signature(_orig_init).parameters)
res["init_state_params"] = sorted(_allowed); res["init_state_dropped"] = {}
def _init_state_filtered(**kw):
    if "input_is_mp4" in _allowed and "input_is_mp4" not in kw:
        kw["input_is_mp4"] = str(kw.get("resource_path", "")).endswith(".mp4")
    res["init_state_dropped"].update({k: str(v) for k, v in kw.items() if k not in _allowed})
    res["init_state_passed"] = {k: str(v) for k, v in kw.items() if k in _allowed}
    return _orig_init(**{k: v for k, v in kw.items() if k in _allowed})
pred.model.init_state = _init_state_filtered
try:
    t1 = time.time()
    sid = pred.handle_request(dict(type="start_session", resource_path=clip, offload_video_to_cpu=True))["session_id"]
    res["offload_video_to_cpu"] = True
    r = pred.handle_request(dict(type="add_prompt", session_id=sid, frame_index=0, text="person"))
    out0 = r["outputs"]
    res["frame0_output_keys"] = {str(k): describe(v) for k, v in (out0.items() if isinstance(out0, dict) else [("value", out0)])}
    frames, objs = {}, []
    for resp in pred.handle_stream_request(dict(type="propagate_in_video", session_id=sid)):
        frames[resp["frame_index"]] = True
        objs.append(n_objects(resp["outputs"]))
        if len(frames) % 25 == 0:
            res["peak_gb_at_frame"] = {**res.get("peak_gb_at_frame", {}), len(frames): round(torch.cuda.max_memory_allocated() / 1e9, 2)}
            json.dump(res, open(OUT, "w"), indent=1)
    pred.handle_request(dict(type="close_session", session_id=sid))
    res.update({"frames_out": len(frames), "frame_index_min": min(frames), "frame_index_max": max(frames),
                "objects_per_frame_first10": objs[:10],
                "objects_max": max([o for o in objs if o is not None], default=None),
                "infer_s": round(time.time() - t1, 1),
                "peak_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2)})
    res["passed"] = res["frames_out"] == res["manifest_frames"]
    if res.get("control"):
        res["passed"] = res["passed"] and (res["objects_max"] or 0) > 0
except Exception as e:
    res["error"] = f"{type(e).__name__}: {e}"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(res, open(OUT, "w"), indent=1)
print(json.dumps(res, indent=1))
print("SAM31_SMOKE_OK" if res["passed"] else "SAM31_SMOKE_FAIL")
sys.exit(0 if res["passed"] else 1)
