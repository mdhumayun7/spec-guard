# Figure captions, Phase 2B close (drafts, 2026-11-23)

Captions carry no numbers; numbers are quoted in the text from the tables and result files.

**fig_router.** The decidable router (E28). A normaliser writes the query as one line in a specified
format. A decidable check sends the row to route T when the E17 parser reads the line and every clause
of it is stated in the query, and to route P otherwise. Route T answers with a template program written
by code; route P with a C5-G program written by Qwen2.5-Coder-7B. The answer is a set of boxes and is
empty when nothing matches, which is how absent referents are rejected. Qwen3-VL-8B with prompts S1 and
S1E answers the same rows and is scored by the same scorer. Read together with fig_architecture.
Source: scripts/make_router_figure.py (schematic; the example line is illustrative).

**fig_components.** Accuracy at IoU 0.5 of the C5 DeepSeek program alone, with only the whole-image
rule, with only the property test, with both checks (Spec-Guard) and of the detector-only baseline B0,
on RefCOCO testB, RefCOCO+ testB and Ref-Adv-s. Post hoc decomposition of registered runs (A2).
Source: results/analysis/a1_a2.json.

**fig_risk_coverage.** Accuracy of the programs that the checks accept against the share accepted
(coverage), for the program alone (all rows), each check alone and both. Post hoc (A2).
Source: results/analysis/a1_a2.json.

**fig_no_target.** No-target accuracy of the decidable router and of Qwen3-VL-8B with prompt S1 and
with S1E on gRefCOCO testA and on the untouched confirmation sample from gRefCOCO train (E30, E33).
Source: results/e32/e32_e33_{testA,conf}_results.json.

**fig_cost_accuracy.** Accuracy against median wall-clock seconds per query on a log scale, with the
10th to 90th percentile of the per-row time, for the systems run in the same process on the same rows:
gRefCOCO testA (sample F1; router and Qwen3-VL-8B with S1) and Ref-Adv-s (accuracy at IoU 0.5; B0,
program alone, Spec-Guard and Qwen3-VL-8B with S1). Times are the stage timings recorded for every row
on one H100 NVL shard allocation at batch 1. Descriptive and post hoc; the S1E run recorded no
timings. Source: results/analysis/cost_accuracy.json (control: total time equals the sum of stages
on every row; one E31 row without timings is excluded and listed).

**fig_qualitative_v2.** Two examples per category, drawn with a rule committed before selection
(seed 4): (a) no target, the router answers nothing and Qwen3-VL-8B returns a box with both prompts;
(b) several targets, the router returns the exact set and Qwen3-VL-8B with S1 does not; (c) a target
is present and the router answers nothing (a limitation); (d) Ref-Adv-s, Spec-Guard accepts a correct
program where Qwen3-VL-8B is wrong; (e) Ref-Adv-s, Qwen3-VL-8B is right and Spec-Guard is wrong (a
limitation). Dashed: ground truth. Source: results/figures/qualitative_v2_selection.json,
scripts/make_qualitative_v2.py.
