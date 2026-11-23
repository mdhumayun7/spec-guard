# Paper 1 evidence map (prepared 2026-11-23, Phase 2B close)

Every claim Paper 1 may make, with its number, its interval where one exists, and the archived source the
number must be read from. Numbers here are copied from registered results already recorded in
docs/experiments.md and docs/decisions.md; when writing, re-read them from the source file, never from
this page. Same-run comparisons and published 2026 numbers are kept apart.

## Proposed framing (supervisor confirmation pending; docs/decisions.md, 2026-11-23)
Diagnosis plus decidable checks: why visual programs lose to the detector they call; what decidable
checks with a fallback recover; what they detect that a 2026 VLM does not (absent referents, complete
target sets); what they cost. No claim of beating 2026 VLMs or trained systems.

## Claims and evidence

| # | Claim | Evidence (number) | Source |
|---|---|---|---|
| 1 | Programs lose to the detector they call (legacy stack) | B0 minus C5, RefCOCO testA: Qwen +6.29 (4.55, 8.01), DeepSeek +3.45 (1.79, 5.11); RefCOCOg: +16.59, +11.21 | results/tables/phase1_results.md, phase1_significance.md |
| 2 | On the modern stack, much of the loss is the whole-image return | E20, E21 | results/tables/phase2b_* ; docs/experiments.md E20, E21 |
| 3 | A decidable check with fallback beats a 2024 model-written test (PropTest-style) on untouched data | E24: +0.94 (0.66, 1.25) RefCOCO testB, +0.78 (0.51, 1.07) RefCOCO+ testB (DeepSeek) | results/e24/e24_results.json; docs/decisions.md 2026-11-21 |
| 4 | Checks improve on the unchecked program on every benchmark tested | E24 C5 DeepSeek: RefCOCO testB +16.00 (14.68, 17.34), RefCOCO+ testB +10.21 (8.81, 11.50); E31 Ref-Adv-s +6.83 (4.12, 9.63) | results/analysis/a1_a2.json (A2); results/e31/e31_results.json |
| 5 | The programs the checks accept are far more precise (selective prediction; central figure) | accepted 70.58% vs all 48.62% at 40.3% coverage (RefCOCO testB); 59.07% vs 39.68% at 33.5% (RefCOCO+ testB); 45.03% vs 25.48% at 13.2% (Ref-Adv-s) | results/analysis/a1_a2.json; results/figures/fig_risk_coverage.pdf |
| 6 | Both checks together beat either alone; the property test carries most of the gain | A2, every C5 cell and Ref-Adv-s; whole-image rule adds 0.76 to 0.94 on top | results/analysis/a1_a2.json; results/figures/fig_components.pdf |
| 7 | A grouping primitive fixes ordinal composition | E25 Qwen C5-G two-clause 69.54 vs 4.64, +64.90 (56.95, 72.85) | results/tables/phase2b_e25.* |
| 8 | A decidable template route is robust to rephrasing | E27 S3-N paraphrase minus template -0.91 (-2.47, +0.26); free program -17.71 (-23.18, -12.37) | results/tables/phase2b_e27.* |
| 9 | The decidable router beats a 2026 VLM on OpenRef ordinal and multi-target queries | E28; E29 all template rows 63.45 (Qwen) and 63.71 (DeepSeek) vs Qwen3-VL-8B 47.73 | results/tables/phase2b_e28.*; docs/experiments.md E29 |
| 10 | Decidable programs reject absent referents; a 2026 VLM almost never does, even when told it may | E30 H1 +29.97 (28.54, 31.44); E33 H1 +17.63 (16.11, 19.22) over the S1E prompt; testB +27.67 | results/e30/e30_testA_results.json; results/e32/e32_e33_testA_results.json; results/figures/fig_no_target.pdf |
| 11 | Decidable programs return complete target sets more often | exact-set on multiple-target rows 18.92 vs 0.38 (S1), 1.22 (S1E), testA (registered metric, no hypothesis) | results/e32/e32_e33_testA_results.json |
| 12 | Training-free and cheap to deploy | D1: 2,114 ms median per OpenRef query, peak 40,950 MiB; same code as the experiments | results/tables/d1_latency.md |

## Limits the paper must state (registered, falsified or negative)

| # | Limit | Evidence | Source |
|---|---|---|---|
| L1 | Far below a 2026 VLM on single-referent grounding | Qwen3-VL-8B 24.52 to 40.74 above every program condition (E23 T7); gRefCOCO single-target -40.80 (E30) | results/tables/phase2b_t7.*; results/e30/e30_testA_results.json |
| L2 | Spec-Guard below the detector-only answer on RefCOCO testB | E24 H4 -3.24; RefCOCO+ +0.22 (not distinguishable) | results/e24/e24_results.json |
| L3 | The gain over PropTest is small | +0.78 to +0.94 | as claim 3 |
| L4 | The router does not generalise to RefCOCO-style language as a whole | E30 H2, H3 falsified (-9.37, -9.94) | results/e30/e30_testA_results.json |
| L5 | Combining the router's rejection with the VLM does not help | E32 H1 falsified -4.20 (-5.25, -3.17) on untouched data | results/e32/e32_e33_conf_results.json |
| L6 | The router's rejections are imprecise; many are broken programs | A1: empty on 17.5% of target-present rows; 26 to 41% of false rejections are program errors | results/analysis/a1_a2.json |
| L7 | Adversarial expressions | E31: Spec-Guard 32.31 vs Qwen3-VL-8B 57.09 | results/e31/e31_results.json |

## Published 2026 numbers (not same-run; for scale only)
VGE (arXiv 2611.22625): gRefCOCO testA F1 80.6 (trained), zero-shot Qwen3.5-9B 71.1, no-target 27.2. Ref-Adv
(ICLR 2026): Qwen2.5-VL-72B 54.0, Qwen3-VL-32B-Thinking 65.6, Qwen3.5-397B-A17B 68.0. VIRO (arXiv 2601.12781):
RefCOCO testA 71.9 with a 72B writer. Positioning: Table M4 of the progress report; docs/literature_watch.md.

## Figures and tables available
- results/figures/fig_risk_coverage.pdf, fig_components.pdf, fig_no_target.pdf (scripts/make_paper_figures.py)
- results/tables/phase1_*, phase2b_*, d1_latency.md, d1_refcoco_parity.md, e30.md, e31.md, e32_e33.md
- Still to make: study overview, cost against accuracy, qualitative examples by a selection rule fixed in advance.

## Before submission
Re-run the literature search (roadmap Section 18); confirm no 2026 paper claims decidable specification
checks of visual programs with fallback; update Table M4.

## Dated notes

**2026-11-23, after the cost analysis (results/analysis/cost_accuracy.json, fig_cost_accuracy).**
Claim 12 is narrowed. The D1 latency (2,114 ms median per OpenRef query) stands, but the per-row stage
timings of E30 and E31, recorded in the same process on the same rows, show that the program systems are
slower per query than Qwen3-VL-8B in this implementation: on gRefCOCO testA the router's median is
1.84 s against 1.10 s for Qwen3-VL-8B (S1); on Ref-Adv-s Spec-Guard's median is 7.25 s against 1.42 s,
and the detector-only answer 0.60 s. The paper may claim "training-free, runs on one GPU, cost measured";
it may not claim that the checked programs are cheaper than a 2026 VLM. Added as limit L8.

| # | Limit | Evidence | Source |
|---|---|---|---|
| L8 | Not cheaper per query than an 8B VLM | median s per query: router 1.84 vs Qwen3-VL-8B 1.10 (gRefCOCO testA); Spec-Guard 7.25 vs 1.42 (Ref-Adv-s) | results/analysis/cost_accuracy.json |

Figures now available (in addition to the list above): fig_cost_accuracy (scripts/make_cost_figure.py);
fig_router, the router half of the study overview, read with fig_architecture
(scripts/make_router_figure.py); fig_qualitative_v2, selection fixed and written
(results/figures/qualitative_v2_selection.json), rendering to be run on the cluster because the images
are there (scripts/make_qualitative_v2.py --render). The earlier fig_qualitative (RefCOCO testA) is kept.
Captions: results/figures/captions_phase2b_final.md. Setup, datasets and reproducibility are
consolidated in docs/paper_setup.md.

**2026-11-23, on re-reading the registered outputs while writing the paper checklist.** Two qualifications
that the claims table above leaves out; the paper must quote them with the claims.

- Note A, with claim 5. On RefCOCO testB the detector alone (B0) is 78.62% on the rows whose C5 DeepSeek
  program the checks accept, against 70.58% for the accepted programs: program minus B0 on accepted rows
  -8.04 (-10.15, -5.91). On RefCOCO+ testB +0.67 (-1.79, 3.26), not distinguishable. The checks select
  easier rows; they do not make the accepted programs better than the detector. Source:
  results/e24/e24_analysis_stdout.txt, selective_c5_ds (registered E24 analysis).
- Note B, with claim 10. E33 H1 holds on both splits, but the router's lead over S1E in no-target accuracy is
  +17.63 (16.11, 19.22) on testA and +3.85 (1.15, 6.54) on the untouched confirmation sample. Source:
  results/e32/e32_e33_conf_results.json.

| # | Limit | Evidence | Source |
|---|---|---|---|
| L9 | Accepted programs are less accurate than B0 on the same rows (RefCOCO testB) | -8.04 (-10.15, -5.91) | results/e24/e24_analysis_stdout.txt |
| L10 | The absence lead over a prompt that allows empty answers is small on untouched data | E33 H1 conf +3.85 (1.15, 6.54) | results/e32/e32_e33_conf_results.json |
