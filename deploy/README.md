# Spec-Guard demo service (deployment D1)

Deployment level D1 of the roadmap (Section 16). One FastAPI process serves a single-page interface
(`deploy/static`: plain HTML, CSS and JavaScript, bundled IBM Plex fonts under the SIL Open Font
License, no external requests) and a JSON API. The registered E28 router answers a referring
expression on an uploaded image and every stage is shown. It runs on an SVNIT HPC GPU node and is
opened on a laptop through an SSH tunnel. Research prototype; not a surveillance or identification
product.

## What the interface shows

| Page | Content |
|---|---|
| Overview | What the system does in one sentence; a real paraphrased test row replayed through the animated route diagram (input, normaliser, route switch, template program or program writer, execution, Spec-Guard), with its image, ground truth and both answers; three headline results with their intervals |
| Live demo | Drop, paste or choose an image (four OpenRef test examples with thumbnails), type an expression, run on the GPU (Ctrl Enter). The route diagram switches to the lane taken. Answer boxes with layer toggles (Spec-Guard, Qwen3-VL-8B, ground truth for examples) and zoom to the boxes; tabs for the checks (normaliser line, parsed template, route reason, G1, G2, G4), the program that ran, a timing waterfall, every perception call, and the downloadable JSON record. Earlier runs of the session stay one click away. |
| Test set explorer | All 2,449 archived E28 test rows: filters by query type, phrasing (P0 to P4) and outcome (router right and VLM wrong, router wrong, both right, sent to a generated program), text search, random row, J and K keys. Each row shows the image with ground truth and both answers, F1 of the router, the generated program and Qwen3-VL-8B, the same expression in its five phrasings, and both programs side by side. |
| Results | Read from archived JSON only: summary sentence, F1 by query type (hover values), main table, paired differences with 95% intervals, every pre-registered hypothesis including the falsified ones, latency, route shares, the RefCOCO fallback setting (E24), and numbers other 2026 papers report, with sources and a not-same-sample note |
| Architecture | Interactive diagram; selecting a component shows its model, rule, freeze point and code path |
| About | Scope, privacy, network, limits, configuration of the running instance, SHA-256 integrity of every archived file the explorer reads, API endpoints |

Light and dark themes; responsive to phone width; keyboard focus visible; reduced motion respected.

HTTP endpoints: `GET /health`, `GET /api/version`, `GET /api/summary`, `GET /api/rows`,
`GET /api/rows/{id}`, `GET /api/image/{id}` (manifest ids only), `GET /api/examples`, `POST /api/run`
(multipart `query` with `image` or `example_id`, optional `vlm`, `fallback`), documentation at
`/api/docs`. Security headers: a strict Content-Security-Policy (same origin only), `nosniff`, no
referrer. One query at a time; a second concurrent query is refused with a clear message.

## Same code as the paper (roadmap Section 16.3)

`deploy/pipeline.py` imports the experiment code: the normaliser prompt and reader
(`scripts/e27_rule.py`), the route and template program (`scripts/e28_route.py`), the C5-G prompt and
`extract()` used for every archived program, the executor with the E25 primitives (`specguard.api`),
the result conversion of `scripts/openref_execute.py`, the Spec-Guard checks
(`specguard.guard.checks`) and the frozen S1 prompt and parser (`scripts/openref_qwen3vl.py`). Two
calls are re-implemented in a few lines (greedy chat-template generation and the namespace patch for
the primitives); the executor's timeout is enforced by a watchdog thread because the server runs
handlers outside the main thread. `deploy/bench.py` checks all of this against the archived E28 run
(parity control).

## Modes

| Command | Needs | Use |
|---|---|---|
| `bash deploy/start_demo.sh` | GPU node (srun) | live service |
| `bash deploy/start_demo.sh --with-vlm` | GPU node, more GPU memory | live service with the Qwen3-VL-8B comparison |
| `bash deploy/start_demo.sh --offline` | CPU only | Architecture, Results, Explorer |
| `python deploy/app.py --offline --host 127.0.0.1 --data-root <openref>` | laptop with Python | fallback independent of the cluster |
| `python deploy/app.py --mock` | nothing | interface tests only (perception mocked) |

## Setup (once, on the login node, which has internet)

```bash
cd ~/hpc-prog/humayun/Dessertation/spec-guard
conda activate specguard
python -m pip install --dry-run -r deploy/requirements.txt   # check first that nothing else changes
python -m pip install -r deploy/requirements.txt
python -c "import fastapi, uvicorn, multipart; print(fastapi.__version__, uvicorn.__version__)"
```

## Run (Section 16.4)

```bash
# login node: interactive GPU session
srun --partition=gpu --gres=shard:51 --cpus-per-task=8 --mem=64G --time=03:00:00 --pty bash
# GPU node
bash deploy/start_demo.sh
```

On the laptop, in a MobaXterm local terminal, with the node name the script prints:

```bash
ssh -N -L 7860:<node>:7860 <user>@<login-address>
```

Open http://localhost:7860 and check http://localhost:7860/health. Stop with Ctrl+C and leave the
srun session so the GPU is released.

## Evaluation-day runbook

1. Day before: run `deploy/run_d1_bench.sh` once (latency table and parity), run the live service,
   try the four examples, and record a screen video of one full walkthrough as the last fallback.
2. 60 minutes before: start the srun session (GPU shards may be busy at that hour), start the
   service, open the tunnel, run each example once so every model is warm.
3. Before presenting: `/health` shows `mode: live`, the GPU name, and `verified` for every
   archived file.
4. If no GPU is available: `bash deploy/start_demo.sh --offline` on a CPU session, or the laptop
   fallback below. Architecture, Results and Explorer are complete without a GPU; only the Live page
   is disabled, and it says so.
5. Order that tells the story in about ten minutes: Overview (the animated example), Architecture,
   Live demo (ordinal template, then the same image with its paraphrase, then a multi-target
   example), Test set explorer (the five phrasings of one expression, then Random row with outcome
   "Router wrong" to show a failure honestly), Results.

Laptop fallback (no cluster): clone the repository, `pip install -r deploy/requirements.txt pyyaml pillow`, copy
the OpenRef `test/` image folder from the cluster, and run
`python deploy/app.py --offline --host 127.0.0.1 --data-root <folder>`.

## Latency table and parity control (Section 16.6)

```bash
sbatch --gres=shard:51 deploy/run_d1_bench.sh
```

writes `results/deploy/d1_bench.json` and `results/tables/d1_latency.md`: cold start; end-to-end and
per-stage latency (mean and median) for 100 fixed OpenRef test rows (25 per query type, seed 4);
Qwen3-VL-8B latency on the same rows; peak GPU memory; and parity with the archived E28 run
(normaliser line, route, answer boxes). No latency number enters the dissertation before this
control has run.

## Security and privacy (Section 16.5)

1. Generated code runs in the restricted executor namespace: API functions only, no imports, no
   file or network access, with a timeout (60 s in the demo). A program still running at the
   timeout is abandoned and reported as a timeout.
2. Input limits: image file at most 25 MB, at most 16 megapixels and 4096 px per side; expression at
   most 200 characters (`configs/deploy.yaml`). One query at a time.
3. No retention: images are processed in memory and never written to disk; the audit record is
   returned to the browser and stored nowhere on the server. The page loads no external fonts,
   scripts or analytics (Content-Security-Policy restricts every resource to the same origin).
4. Network: the server binds to the compute node's own hostname, never a public interface; access is
   only through the SSH tunnel. Models load from the local cache with the Hugging Face hub offline.
   The image endpoint serves only files named in the test manifest.
5. Scope: a research prototype for referring-expression grounding; not for identifying or tracking
   people.

## Files

| File | Role |
|---|---|
| `deploy/app.py` | FastAPI service, modes, endpoints, security headers |
| `deploy/static/` | interface: `index.html`, `app.css`, `app.js`, `fonts/` (IBM Plex, OFL) |
| `deploy/pipeline.py` | E28 router on one image with the audit record (shared with the bench) |
| `deploy/replay.py` | archived E28 test rows with integrity check and per-sample F1 |
| `deploy/results.py` | results served to the interface, read from archived JSON |
| `deploy/architecture.svg` | static pipeline diagram for documents |
| `deploy/published_2026.json` | numbers other papers report, each with its source |
| `deploy/bench.py`, `deploy/run_d1_bench.sh` | latency table and parity control |
| `deploy/start_demo.sh` | start script with the GPU assertion |
| `configs/deploy.yaml` | models, prompts, decoding, limits, examples |
