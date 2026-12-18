"""Content check of the MSAD key-to-file mapping (D52) with a vision-language model, run on the cluster only.

For every SurveillanceVQA MSAD test key whose file differs between the lexicographic and the numeric order, the
SurveillanceVQA caption of that key is scored against frames of each candidate file. A random file from a different
class or scenario serves as a negative control. Score = logit("Yes") - logit("No") of the first answer token to the
question whether the description matches the frames. No frame leaves the cluster.

Decision rule (fixed before the run, recorded in docs/deviations.md D52 follow-up):
  an order X (lexicographic or numeric) is supported if (a) X beats the other order in at least 75 percent of keys with
  a two-sided sign test p < 0.001, over all keys and over anomaly keys, and (b) X beats the random control file in at
  least 75 percent of keys with a higher mean score (the model discriminates matching from non-matching videos).
  Verdict: LEXICOGRAPHIC_CONFIRMED or NUMERIC_INDICATED if that order is supported; INVALID_CONTROL if neither order
  beats the random file in at least 75 percent of keys; INCONCLUSIVE otherwise.
"""
import argparse, csv, json, math, os, random, sys, time


def sign_test_p(wins, n):
    """Two-sided exact binomial (p = 0.5) test, ties already removed."""
    if n == 0:
        return 1.0
    k = max(wins, n - wins)
    tail = sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def sample_frames(path, n, max_side, ffbin):
    """n frames at uniform decoded-frame positions, decoded by ffmpeg (no OpenCV needed), resized to max_side."""
    import subprocess
    from PIL import Image
    pr = subprocess.run([os.path.join(ffbin, "ffprobe"), "-v", "error", "-count_frames", "-select_streams", "v:0",
                         "-show_entries", "stream=nb_read_frames,width,height", "-of", "json", path],
                        capture_output=True, text=True)
    st = json.loads(pr.stdout or "{}").get("streams", [{}])[0]
    total, w, h = int(st.get("nb_read_frames", 0) or 0), int(st.get("width", 0)), int(st.get("height", 0))
    if total <= 0 or w <= 0 or h <= 0:
        raise RuntimeError(f"no frames: {path}")
    idx = sorted({int((i + 0.5) * total / n) for i in range(n)})
    sel = "+".join(f"eq(n\\,{i})" for i in idx)
    res = subprocess.run([os.path.join(ffbin, "ffmpeg"), "-v", "error", "-i", path, "-vf", f"select='{sel}'",
                          "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    raw = res.stdout
    size = w * h * 3
    out = []
    for k in range(len(raw) // size):
        im = Image.frombytes("RGB", (w, h), raw[k * size:(k + 1) * size])
        s = max_side / max(w, h)
        if s < 1:
            im = im.resize((int(w * s), int(h * s)), Image.BICUBIC)
        out.append(im)
    if len(out) < n // 2:
        raise RuntimeError(f"too few frames decoded ({len(out)} of {len(idx)}): {path}; ffmpeg exit {res.returncode}: "
                           f"{res.stderr.decode(errors='replace')[-400:]}")
    return out


class Scorer:
    def __init__(self, model_path, dry_run):
        self.dry = dry_run
        if dry_run:
            self.rng = random.Random(0)
            return
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor
        self.torch = torch
        self.proc = AutoProcessor.from_pretrained(model_path)
        self.model = AutoModelForImageTextToText.from_pretrained(model_path, dtype=torch.bfloat16, device_map="cuda").eval()
        tok = self.proc.tokenizer
        self.yes = [tok.encode(w, add_special_tokens=False)[0] for w in ("Yes", " Yes", "yes")]
        self.no = [tok.encode(w, add_special_tokens=False)[0] for w in ("No", " No", "no")]

    def score(self, frames, caption):
        if self.dry:
            return self.rng.gauss(0, 1)
        content = [{"type": "image", "image": f} for f in frames]
        content.append({"type": "text", "text": (
            f"The {len(frames)} images above are frames sampled in temporal order from one surveillance video.\n"
            f"Description: {caption}\n"
            "Does this description match the video shown in the frames? Answer with Yes or No.")})
        msgs = [{"role": "user", "content": content}]
        inp = self.proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True, return_dict=True,
                                            return_tensors="pt").to(self.model.device)
        with self.torch.inference_mode():
            logits = self.model(**inp).logits[0, -1].float()
        return (self.torch.logsumexp(logits[self.yes], 0) - self.torch.logsumexp(logits[self.no], 0)).item()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map-lex", required=True)
    ap.add_argument("--map-num", required=True)
    ap.add_argument("--videos", required=True)
    ap.add_argument("--category", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--nframes", type=int, default=8)
    ap.add_argument("--max-side", type=int, default=448)
    ap.add_argument("--max-chars", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--ffmpeg-bin", required=True, help="directory with ffmpeg and ffprobe (env media)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    cat = json.load(open(a.category))
    lex = {r["svqa_key"]: r for r in csv.DictReader(open(a.map_lex))}
    num = {r["svqa_key"]: r for r in csv.DictReader(open(a.map_num))}
    keys = sorted(k for k, r in lex.items() if r["needed_for_test"] == "True" and num[k]["release_path"] != r["release_path"])
    group = lambda p: os.path.dirname(p)
    pool = sorted({r["release_path"] for r in lex.values() if r["needed_for_test"] == "True"})
    rng = random.Random(a.seed)
    missing = [p for k in keys for p in (lex[k]["release_path"], num[k]["release_path"])
               if not os.path.exists(os.path.join(a.videos, p))]
    if missing:
        sys.exit(f"[FATAL] {len(set(missing))} candidate files not on disk, e.g. {sorted(set(missing))[:3]}")
    print(f"keys where the orders differ: {len(keys)} (anomaly {sum(k.startswith('MSAD_anomaly') for k in keys)})", flush=True)

    sc = Scorer(a.model, a.dry_run)
    cache, rows, t0 = {}, [], time.time()

    def frames(p):
        if p not in cache:
            cache.clear()
            cache[p] = sample_frames(os.path.join(a.videos, p), a.nframes, a.max_side, a.ffmpeg_bin)
        return cache[p]

    for n, k in enumerate(keys, 1):
        cap = " ".join(cat[k]["sentences"])[: a.max_chars]
        pl, pn = lex[k]["release_path"], num[k]["release_path"]
        pr = rng.choice([p for p in pool if group(p) != group(pl)])
        row = dict(key=k, lex=pl, num=pn, rand=pr)
        for name, p in (("lex", pl), ("num", pn), ("rand", pr)):
            row["s_" + name] = round(sc.score(frames(p), cap), 4)
        rows.append(row)
        if n % 10 == 0 or n == len(keys):
            print(f"{n}/{len(keys)} {time.time() - t0:.0f}s", flush=True)

    def summary(sub):
        d = {}
        for a1, a2 in (("lex", "rand"), ("num", "rand"), ("lex", "num")):
            diffs = [r["s_" + a1] - r["s_" + a2] for r in sub]
            w = sum(x > 0 for x in diffs); l = sum(x < 0 for x in diffs); nn = w + l
            d[f"{a1}_vs_{a2}"] = dict(n=len(sub), wins=w, losses=l, ties=len(sub) - nn,
                                      win_rate=round(w / nn, 4) if nn else None, sign_p=sign_test_p(w, nn),
                                      mean_diff=round(sum(diffs) / len(diffs), 4) if diffs else None)
        d["mean_score"] = {x: round(sum(r["s_" + x] for r in sub) / len(sub), 4) for x in ("lex", "num", "rand")} if sub else {}
        return d

    allk = summary(rows)
    anom = summary([r for r in rows if r["key"].startswith("MSAD_anomaly")])
    def beats_rand(who):
        x = allk[f"{who}_vs_rand"]
        return (x["win_rate"] or 0) >= 0.75 and allk["mean_score"][who] > allk["mean_score"]["rand"]

    def beats_other(s, who):
        x = s["lex_vs_num"]
        if x["win_rate"] is None:
            return False
        rate = x["win_rate"] if who == "lex" else 1 - x["win_rate"]
        return rate >= 0.75 and x["sign_p"] < 0.001

    supported = {w: beats_rand(w) and beats_other(allk, w) and beats_other(anom, w) for w in ("lex", "num")}
    control_ok = beats_rand("lex") or beats_rand("num")
    if supported["lex"]:
        verdict = "LEXICOGRAPHIC_CONFIRMED"
    elif supported["num"]:
        verdict = "NUMERIC_INDICATED"
    elif not control_ok:
        verdict = "INVALID_CONTROL"
    else:
        verdict = "INCONCLUSIVE"
    out = dict(verdict=verdict, control_ok=control_ok, supported=supported, all=allk, anomaly=anom, dry_run=a.dry_run, model=a.model,
               nframes=a.nframes, max_side=a.max_side, max_chars=a.max_chars, seed=a.seed, rows=rows)
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
    print("VERDICT", verdict, flush=True)


if __name__ == "__main__":
    main()
