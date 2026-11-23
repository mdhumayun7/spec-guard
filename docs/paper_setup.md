# Paper 1: experimental setup, datasets and reproducibility (consolidated 2026-11-23)

This page brings together facts that were recorded in separate places: docs/experiments.md (registrations),
docs/deviations.md, docs/licences.md, configs/deploy.yaml, environment/requirements.lock.txt and the
manifests in eval/sample_ids/. It adds no new result. When a number is used in the paper, it is read from
the source file named here, not from this page.

## 1. Experimental setup

### 1.1 Systems under study

| System | What it is | Frozen in | Used in |
|---|---|---|---|
| Visual program, conditions C1 to C5 | An open code model writes a Python program against one ImagePatch API (ViperGPT-style). C1: released API prompt; C2: adds a return-type contract; C3: adds depth primitives; C4: adds when-to-use rules; C5: replaces one C4 guideline so the descriptive phrase reaches find() | Phase 1; E7 | E7, E18, E20 to E24 |
| Spec-Guard | Decidable checks on the program and its result (G1 output contract, G2 query preservation in find(), the whole-image rule G4/E21, and a PropTest-style property test written by the code model, E22); a flagged row falls back to the detector baseline B0 | E21, E22, E24 | E24, E31 |
| Decidable router | A normaliser (Qwen2.5-Coder-7B, frozen E27 prompt, 48 tokens) writes the query in a specified format. Route T if the E17 parser reads the line and the query-preservation check passes (E28 amendment 1): a template program written by code, no language model. Otherwise route P: a C5-G program by Qwen2.5-Coder-7B. The answer is a set of boxes and may be empty | E28 | E28, E29, E30, E32, E33 |
| Grouping primitives | group_lines and order_from added to the API (C5-G prompt) | E25 | E25 onwards |

### 1.2 Models

| Role | Model (Hugging Face ID) | Notes |
|---|---|---|
| Program writer | Qwen/Qwen2.5-Coder-7B-Instruct | greedy; 320 new tokens for programs; also the router's normaliser |
| Program writer, property-test writer | deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct | greedy; 192 new tokens for property tests (E22) |
| Program writer (reduced grid, D27) | 01-ai/Yi-Coder-9B-Chat | E7 C1, C2, C5 on RefCOCO testA only |
| Detector, 2026 stack | facebook/sam3 (SAM 3) | threshold 0.30 on the RefCOCO family (E7, E24); 0.40 on OpenRef and gRefCOCO (chosen on dev in E17). The checkpoint is facebook/sam3, not sam3.1 (D25 revision) |
| Image-text matching, 2026 stack | google/siglip2-so400m-patch14-384 | verify_property, best_text_match |
| Depth, 2026 stack | Depth Anything V2 Large | D26 revision (Depth Anything 3 rejected); CC-BY-NC-4.0, academic use |
| 2021-22 stack | GLIP-L, CLIP ViT-L/14, MiDaS | Phase 1 (D9, D11) |
| End-to-end 2026 comparator | Qwen/Qwen3-VL-8B-Instruct | prompt S1 (the original Qwen3-VL grounding prompt, frozen in E17); prompt S1E = S1 plus one sentence that allows an empty answer (E33, asserted in scripts/e33_vlm_prompt.py) |

### 1.3 Baselines run on the same rows with the same scorer
- B0: the detector's top box for the full expression (corrected after the crop fix, D34); also the Spec-Guard fallback.
- Qwen3-VL-8B with S1, and with S1E on gRefCOCO (E33).
- PropTest-style model-written test (E22, E24).
- Fixed ordinal rule over the detector (S3, E17) on OpenRef.

### 1.4 Metrics
- RefCOCO, RefCOCO+, RefCOCOg, Ref-Adv-s: accuracy of the first answer box at IoU 0.5 (Ref-Adv-s also 0.75 and 0.9).
- OpenRef: per-sample F1 at IoU 0.5.
- gRefCOCO: sample F1 with greedy one-to-one matching at IoU 0.5, an empty answer scoring 1 on a no-target row (the VGE definition, arXiv 2611.22625, Supplementary S3.4); exact-set accuracy (GREC Precision@(F1=1, IoU>=0.5)); no-target accuracy (N-acc). Code: scripts/e30_e31_analyze.py, with a metric self-test that runs before every analysis.
- Selective prediction (A2, post hoc): coverage = share of rows whose program is accepted by the checks; accuracy of the accepted programs.
- Cost (post hoc, descriptive): median wall-clock seconds per row from the stage timings recorded in the E30 and E31 runs (results/analysis/cost_accuracy.json).

### 1.5 Statistics and protocol
- Every hypothesis is registered in docs/experiments.md before its job; a hypothesis holds when the lower bound of its 95 percent interval is above zero. Falsified hypotheses are reported with the confirmed ones.
- Intervals are paired bootstrap intervals clustered by referent (ref_id) where rows share a referent. Draws and seed are fixed in each registration; for example E28: 10,000 draws, seed 4; E30 to E33: 2,000 resamples, seed 0, clustered by ref_id (E30, E32, E33) or by row (E31).
- Development and confirmation data are separate. Thresholds were chosen on dev only (E17). The E32 rule was proposed after E30 testA and testB were seen, so it was confirmed on a separate sample from gRefCOCO train (Section 2).
- Oracle runs are reported only as upper bounds, never as accuracy.
- Deviations from the roadmap or a registration are recorded in docs/deviations.md (D1 onwards; the next is D41).

### 1.6 Hardware and software
- SVNIT HPC cluster, SLURM; NVIDIA H100 NVL GPUs allocated as GPU shards (gres shard:N); no internet on compute nodes; every job script asserts that a GPU is visible before it starts.
- Peak GPU memory recorded per row: E30 router plus Qwen3-VL-8B in one process at most 41,325 MiB; E31 Spec-Guard plus Qwen3-VL-8B at most 71,103 MiB (run records, peak_gpu_mib).
- Software (environment/requirements.lock.txt): Python 3.10, torch 2.11.0+cu128, torchvision 0.26.0+cu128, transformers 5.17.0, accelerate 1.15.0, numpy 2.2.6, pillow 12.3.0. The 2021-22 stack runs in a separate environment (glip_env).
- Decoding is greedy everywhere, so runs are deterministic up to GPU numerics; route-P programs regenerated under another transformers version are reported, not required, to match (D28).
- The public demo (deploy/) imports the same src/specguard code as the experiments; its parity with the archived runs is in results/tables/d1_refcoco_parity.md and d1_latency.md.

## 2. Datasets

| Benchmark | Split used | Rows | Composition | Role | Experiments | Licence status (docs/licences.md) |
|---|---|---|---|---|---|---|
| RefCOCO (UNC) | testA | 5,657 | single referent | test | Phase 1, E7, E9, E18 | annotations: REFER, licence not verified; images COCO train2014 (Flickr terms) |
| RefCOCO (UNC) | testB | 5,095 | single referent | untouched test | E24, A2 | as above |
| RefCOCO (UNC) | val | 10,834 | single referent | validation | E21, E22 | as above |
| RefCOCO+ (UNC) | testA | 5,726 | single referent, no location words | test | Phase 1, E7, E9, E18 | as above |
| RefCOCO+ (UNC) | testB | 4,889 | as above | untouched test | E24, A2 | as above |
| RefCOCO+ (UNC) | val | 10,758 | as above | validation | E21, E22 | as above |
| RefCOCOg (UMD) | test | 9,602 | single referent, longer expressions | test | Phase 1, E7, E9 | annotations via the jxu124/refcocog mirror (D24), no licence on the card |
| OpenRef | test | 1,681 samples (ordinal 195, multi-target 983, single-target 503) plus 768 paraphrase rows (192 samples x P1 to P4) | compositional; zero, one or several targets | test | E17, E19, E25, E27, E28, E29 | apache-2.0 on the dataset card; image sources not verified |
| OpenRef | dev | 6,704 (E17); 310 (E28 control) | as above | threshold choice and controls only | E17, E25, E27, E28 | as above |
| gRefCOCO | testA | 19,200 expressions (6,265 references, 750 images): no target 4,448, single 5,917, multiple 8,835 | generalized: zero, one or several targets | test | E30, E32 (post hoc), E33 | annotations: licence not stated; images COCO train2014 |
| gRefCOCO | testB | 16,063 expressions (4,618 references, 750 images): no target 4,673, single 5,646, multiple 5,744 | as above | test | E30, E32 (post hoc) | as above |
| gRefCOCO | train, confirmation sample | 4,000 expressions, one per reference (3,592 images): no target 1,040, single 1,310, multiple 1,650; seed 4 | as above; no image shared with testA, testB or val | untouched confirmation | E32, E33 | as above |
| Ref-Adv-s | all released cases | 1,142 (457 with negation; 259 COCO and 883 Open Images; distractors 2-3: 698, 4-6: 315, 7+: 129) | adversarial single referent | test | E31 | code Apache 2.0; data "under its own license", not read; not redistributed |

Notes.
- RefCOCO-family row counts are the line counts of eval/sample_ids/*_full_fileorder.tsv minus the header, and agree with the n of the registered results.
- gRefCOCO val is not used: it holds no single-target expression (8,905 no-target, 5,324 multiple-target), so it cannot measure the cost of a rule on single-target rows (scripts/e32_manifests.py).
- Ref-Adv-s ground truth is the pixel box "solution", clipped to the image (E31 amendment 1, tolerance 2.5 units of 1000 against normalized_solution).
- Neither gRefCOCO nor Ref-Adv-s is included in the public demo.

## 3. Reproducibility

### 3.1 Where each result comes from
Every table and figure is generated from archived files under results/; no number is typed by hand.

| Output | Script | Reads |
|---|---|---|
| results/tables/phase1_results, phase1_subsets, phase1_significance (.md, .tex) | eval/make_tables.py | results/phase1_stats, results/phase1_summaries |
| results/tables/e17_results.md | scripts/e17_table.py | results/e17 |
| results/tables/phase2b_main, phase2b_fallback, phase2b_openref | scripts/make_phase2b_tables.py | results/e17, e18_e7, e18_specguard, e19, e20, phase2a_qwen3vl |
| results/tables/phase2b_val | scripts/make_phase2b_val_tables.py | results/e21, e22 |
| results/tables/phase2b_t7 | scripts/make_t7_table.py | results/e18_e7, e20, e23, phase2a_e14, phase2a_qwen3vl |
| results/tables/phase2b_e24, e25, e27, e28 | scripts/make_e24_table.py, make_e25_table.py, make_e27_table.py, make_e28_table.py | results/e24, e25, e27, e28 |
| results/tables/phase2b_latency (.md, .tex), figures fig_gap, fig_rescue, fig_val, fig_openref, captions.md | scripts/make_paper_figures_e23.py | results/latency, e18_e7, e20, e21, e22, e17, e19, e18_complementarity |
| results/tables/e30.md | scripts/make_e30_table.py | results/e30/*_results.json |
| results/tables/e31.md, e32_e33.md | scripts/make_e31_e33_tables.py | results/e31, results/e32 |
| results/e30/*_results.json, results/e31/e31_results.json | scripts/e30_e31_analyze.py | run records results/e30/runs, results/e31/runs |
| results/e32/e32_e33_*_results.json | scripts/e32_e33_analyze.py | results/e30/runs, e32/runs, e33/runs |
| results/analysis/a1_a2.json | scripts/a1_a2_analysis.py | E24, E30 to E33 run records |
| fig_components, fig_risk_coverage, fig_no_target | scripts/make_paper_figures.py | results/analysis/a1_a2.json, results/e32 |
| fig_cost_accuracy, results/analysis/cost_accuracy.json | scripts/make_cost_figure.py | results/e30/runs, e31/runs, registered results |
| fig_architecture (study overview, programs and Spec-Guard) | scripts/make_architecture_figure.py | none (schematic) |
| fig_router (study overview, router) | scripts/make_router_figure.py | none (schematic) |
| fig_qualitative | scripts/make_qualitative_figure.py | E18/E23 records; images on the cluster |
| fig_qualitative_v2 | scripts/make_qualitative_v2.py (--select, then --render on the cluster) | E30, E31, E33 records, manifests; images on the cluster |
| results/tables/d1_latency, d1_refcoco_parity | deploy/bench.py | results/deploy |
| results/walkthrough/walkthrough.json | scripts/walkthrough_run.py (GPU job scripts/run_walkthrough.sh) | the pipeline on four cases fixed by rule |
| fig_walkthrough_router, fig_walkthrough_specguard | scripts/make_walkthrough_figure.py | results/walkthrough/walkthrough.json; images on the cluster |

### 3.2 Re-running an experiment
1. Environment: create the specguard environment from environment/requirements.lock.txt; model weights are read from the Hugging Face cache on the cluster (no download on compute nodes).
2. Manifests: regenerate with the manifest script of the experiment (for example scripts/e30_e31_manifest.py, scripts/e32_manifests.py); each registration records the expected counts or SHA-256 of its manifest.
3. Runs: submit the job script of the experiment (for example scripts/run_e30_e31.sh, scripts/run_e33.sh) through its watcher (scripts/e30_watch.sh, scripts/e31_e33_watch.sh). Runs are sharded by row position and resume from their output files; an out-of-memory row is not recorded and is run again.
4. Analysis: run the registered analysis script; its control (row counts, missing rows, errors, metric self-test) must pass before any hypothesis is evaluated.
5. Tables and figures: run the scripts of Section 3.1.

### 3.3 Versions and records
- Each run record carries the git commit of the code that produced it; each experiment has a git tag (for example e29-registered, e30-final, e31-final, e32-final, e33-final; phase2b-final after the merge of d1-ui into main).
- Seeds: sample draws use seed 4 (for example E8 sample, E32 confirmation sample, qualitative selections); bootstrap seeds are fixed in each registration.
- docs/research_log.md records every job ID and reading; its history is never rewritten.

### 3.4 Known limits to reproducibility
- Timings depend on the shared GPU allocation; cost figures use medians and are descriptive.
- Figures drawn with another matplotlib version differ by a few pixels of bounding box (recorded in scripts/make_paper_figures_e23.py); the plotted values do not change.
- Licences of the gRefCOCO annotations and of the Ref-Adv-s data are not yet confirmed; neither is redistributed.
