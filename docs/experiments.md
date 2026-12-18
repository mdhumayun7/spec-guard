# Experiment Register

Each entry is written before the experiment runs. The prediction and the
falsifier are fixed in advance; the result section is filled in afterwards and
the prediction is never edited to match it.

Entries E1 to E6 (Phase 1) were not pre-registered. Phase 1 results are
documented in results/tables/phase1_results.md and in docs/deviations.md, and
no retrospective predictions are added here.

---

## E7 - Does the Phase 1 diagnosis survive a 2026 perception stack?

**Written:** 2026-10-28, before any modern-stack job was submitted.

**Question.** Phase 1 established that the no-program baseline B0 beats the
best program condition C5 in every cell, and that each added specification
recovers accuracy. Those results used GLIP (2022), CLIP (2021) and MiDaS
(2022). E7 asks whether the same pattern holds when the perception stack is
replaced with SAM 3.1, SigLIP 2 and Depth Anything 3 Mono Large.

**Hypothesis 1 (specification sensitivity is tool-independent).** The ordering
C1 < C2 < C4 < C5 holds on the modern stack for Qwen2.5-Coder-7B and
DeepSeek-Coder-V2-Lite, on all three datasets.

*Falsifier:* if the ordering breaks on the modern stack for either generator on
RefCOCO testA, the specification effect is tool-dependent and the Phase 1
claim must be restricted to the legacy stack.

**Hypothesis 2 (the baseline gap persists).** Modern B0 still exceeds modern
C5 in every cell, with the cluster-bootstrap 95 percent confidence interval of
the difference excluding zero.

*Falsifier:* if any cell shows C5 at or above B0 with a confidence interval
excluding zero, the diagnosis does not generalise and the Phase 2B target
changes.

**Hypothesis 3 (the B0 gain is smaller on RefCOCOg).** The improvement of
modern B0 over legacy B0 is smaller on RefCOCOg test than on RefCOCO testA.

*Reasoning:* B0 passes the entire expression to the detector. The SAM 3 paper
states that the model is not designed for long referring expressions or for
queries requiring reasoning (Carion et al., arXiv:2511.16719). RefCOCOg
expressions average 8.43 words against 3.61 for RefCOCO and 3.53 for
RefCOCO+, and the Phase 1 B0 minus C5 gap was 11.21 to 16.59 points on
RefCOCOg against 3.45 to 6.88 on testA.

*Falsifier:* if the modern B0 gain is of comparable size on all three
datasets, this reasoning is wrong and the long-expression argument for Phase 2B
loses its empirical support on the modern stack.

**Configuration.** Modern stack: SAM 3.1 (facebook/sam3.1), SigLIP 2 So400m
patch14-384, DA3MONO-LARGE. Legacy stack: GLIP-L, CLIP ViT-L/14, MiDaS DPT
hybrid, unchanged from Phase 1. Generators: Qwen2.5-Coder-7B-Instruct and
DeepSeek-Coder-V2-Lite-Instruct on C1 to C5 and B0 across RefCOCO testA,
RefCOCO+ testA and RefCOCOg test; Yi-Coder-9B-Chat on C1, C2 and C5 on
RefCOCO testA only (D27). Generation limit 320 tokens, unchanged from Phase 1
for comparability.

*Note added 2026-11-22 (the registered text above is unchanged).* The models
named in this registration are not the ones the runs used. Every modern-stack
run of E7 and of every later experiment used SAM 3 (facebook/sam3) and Depth
Anything V2 Large (depth-anything/Depth-Anything-V2-Large-hf), with SigLIP 2
So400m patch14-384 as registered. Depth Anything 3 was rejected before any
wrapper was written (D26 revision, 2026-10-28); facebook/sam3.1 carries no
transformers image weights, and the SAM 3 wrapper loaded facebook/sam3 from its
first commit (D25 revision, 2026-11-22). The hypotheses, the design and the
analysis are unaffected; results and papers name SAM 3 and Depth Anything V2
Large.

**Control (runs before any modern number is recorded).** Re-run one unmodified
C4 cell on the legacy stack after the mask-to-box change to the tool API, and
confirm it reproduces the archived Phase 1 value. If it does not, the API
change has altered the legacy pipeline and no modern result may be compared
against Phase 1 until the difference is explained.

**Status.** Not started. Wrappers not yet written.

**Result.** To be filled in after the control passes and the runs complete.

### E7 control - pre-migration baseline (written 2026-10-28, before the job was submitted)

Phase 1 is executed by the package vipergpt_repro in
~/hpc-prog/humayun/vipergpt. The directory spec-guard/src/specguard is
scaffolding that imports vipergpt_repro and is not itself importable, so the
migration to a single specguard package is recorded as D28 and is carried out
before the modern wrappers are written.

Two controls bound the migration:

1. Pre-migration: re-run C4 at 500 samples on the unchanged vipergpt_repro
   code (run_c4_premig.sh, identical to run_c4.sh except the job name and the
   output tag). This establishes whether the pipeline reproduces its own
   archived numbers at all.
2. Post-migration: run the same cell on the migrated specguard package.

Archived targets, from results/m3_summaries (500 samples, testA, Qwen2.5-
Coder-7B, greedy, max_new_tokens 320):

| Cell | spatial n / acc | non-spatial n / acc | overall |
|---|---|---|---|
| C4 RefCOCO | 289 / 37.02 | 211 / 48.82 | 42.00 |
| C4 RefCOCO+ | 47 / 19.15 | 453 / 37.09 | 35.40 |

Overall values are computed from the subset accuracies; the summary files
record subsets only.

Prediction: the pre-migration run reproduces these four subset accuracies
exactly, since decoding is greedy and the executor is deterministic.

Falsifier: if the pre-migration run does not reproduce them, the pipeline is
not deterministic, and no post-migration difference may be attributed to the
migration until the source of variation is identified.

Rule: these control runs are equivalence checks. Their numbers are never
reported as accuracy and never enter a results table.

### E7 control - generation variance band (written 2026-10-28, before the runs)

Three independent C4 RefCOCO+ generation runs of 500 samples exist from
2026-10-28, produced under identical settings: Qwen2.5-Coder-7B-Instruct,
api_depth_cond.prompt, greedy, max_new_tokens 320, batch size 8. Program text
differs between pairs by 51 to 65 of 500. One has been executed (36.80).

The two remaining runs will be executed under today's code, which is
deterministic at execution (verified: identical results across two jobs on two
nodes). Any difference between the three accuracies is therefore attributable
to generation alone.

Purpose: to obtain the spread of accuracy caused by generation
non-determinism, so that every gap reported in E7 and in Phase 2B can be
judged against it.

Prediction: the three accuracies span at most 3 points.

Falsifier: a spread above 3 points means single-run cells cannot support any
claim smaller than the spread, and every reported condition must be run at
least three times.

Rule fixed in advance: the band is the full range of the three values, not a
confidence interval, and three runs give only a coarse estimate. It is reported
as such and never presented as a statistical interval. No gap smaller than the
band is claimed as an effect in any paper or table.

### Result of the variance band measurement (2026-10-29)

Three C4 RefCOCO+ generation runs of 500 samples, executed under identical
conditions: overall 37.00, 36.80, 36.80. Range 0.20 points.

The prediction of at most 3 points holds. Per-sample IoU differs on 14 of 500
between two runs whose programs differ on 51 of 500, so program-level variation
largely does not reach the accuracy metric.

The band used from here on is 0.20 points for a 500-sample C4 cell. It is a
range over three runs, not a confidence interval, and it is a coarse estimate
of one cell. It does not license treating larger cells or other conditions as
equally stable, and it is re-measured where a claim depends on a gap of similar
size.

Consequence for Phase 1: the smallest reported gap is Yi-Coder-9B C4 to C5 at
+1.40 points, seven times the band, so the Phase 1 orderings are not threatened
by generation variance. The cluster-bootstrap intervals in the Phase 1 tables
measure sampling variability over queries and do not include this component;
the paper states that.

### Migration control (written 2026-10-29, before the migration)

D28(a) moves the executing code from vipergpt_repro to a single specguard
package. The files already present under spec-guard/src/specguard are
byte-identical copies of the running code, verified for depth.py, glip.py,
vision_bus.py and execute_refcoco.py, so the migration is a change of layout,
imports and packaging, not of behaviour.

Control: the August 2026 C4 RefCOCO+ programs (500 samples,
outputs/runs/20260816T001337...), executed unchanged through the migrated
specguard package.

Target, from two runs of the same programs on two nodes under vipergpt_repro
on 2026-10-28: spatial 47 / 21.28, non-spatial 453 / 39.29, overall 37.60.

Prediction: the migrated package reproduces these values exactly. Execution was
shown to be bitwise deterministic across nodes, and no model, weight, threshold
or code path is altered by the migration, so any difference indicates a
migration error rather than variance.

Falsifier: any difference at all, however small. The generation variance band
of 0.20 points does not apply here, because generation is not re-run; the same
program file is the input to both sides.

Until this control passes, no modern-stack work is built on the migrated
package and the legacy results stay with vipergpt_repro.

### Result of the migration control (2026-10-29)

Job 32872, glip_env, 25 shards, node2. Package confirmed as
spec-guard/src/specguard/__init__.py in the job log.

August 2026 C4 RefCOCO+ programs executed through the migrated package:
spatial 47 / 21.28, non-spatial 453 / 39.29, overall 37.60.

Identical to the target in every figure. The prediction holds: the migration
changed layout, imports and packaging only, and did not change behaviour.

specguard is from this point the executing code. vipergpt_repro is retained
unchanged as the record of how the Phase 1 and the 2026-10-28 control numbers
were produced, and is not deleted.

### Depth model verification (written 2026-10-29, before the runs)

D26 adopted Depth Anything V2 Large in place of MiDaS for the modern stack. The
sign convention of the new model is established empirically, not from its
documentation, because a synthetic scene previously gave the wrong answer to
exactly this question: the scene encoded depth as a brightness gradient and the
model read the brightness.

Script: scripts/verify_depth_models.py, adapted from verify_depth.py, with the
depth model taken from the DEPTH_MODEL environment variable, test 2 raised from
25 to 60 image pairs and test 3 from 15 to 100 queries so that the two models
can be compared rather than only checked for sign.

Both models are run: Intel/dpt-hybrid-midas and
depth-anything/Depth-Anything-V2-Large-hf.

Prediction 1 (sign). Depth Anything V2 produces relative inverse depth as MiDaS
does, so the existing inversion in compute_depth is correct for it unchanged
and both real-data tests pass.

Falsifier: if the tests fail for DA-V2 with the current code, its output
convention differs and the wrapper needs an explicit per-model branch, which is
then recorded as a deviation.

Prediction 2 (quality). DA-V2 scores at least as high as MiDaS on test 3,
depth-query selection against ground-truth boxes.

Falsifier: if DA-V2 scores lower than MiDaS, the stated reason for D26 does not
hold on this task and MiDaS is retained for the modern stack, with D26 revised
again.

Test 1, the synthetic scene, is reported but is not part of the decision. It is
known to be invalid for this purpose.

The three-run protocol of D28(c) does not apply: no generation is involved and
execution is deterministic, so one run of each model is sufficient.


### Result of the depth model verification (2026-10-29)

Prediction 1 (sign) holds. Job 32875, specguard environment, both models on the
same COCO image through the same code path.

| | MiDaS dpt-hybrid | DA-V2 Large (hf) |
|---|---|---|
| map shape | (480, 640), matches image | (480, 640), matches image |
| unique values | 303838 | 304912 |
| min / median / max | 434.00 / 1278.46 / 2174.79 | 2.88 / 210.67 / 458.53 |
| mean top third | 831.99 | 118.92 |
| mean bottom third | 1773.56 | 328.67 |
| bottom greater than top | yes | yes |

Both models produce relative inverse depth, in which a larger raw value means
nearer. The floor, in the lower part of the frame, is nearer than the upper
part in both. The inversion already present in compute_depth and
depth_of_region is therefore correct for DA-V2 unchanged, and no per-model
branch is needed. The absolute scales differ, which does not matter: the claim
scope is ordering, not metres, and the ordering primitives require only
monotonicity in true distance.

Prediction 2 (quality) is not yet tested. The earlier attempt through
verify_depth.py did not isolate depth: test 1 uses a synthetic scene already
known to be invalid for this purpose, test 2 rests on the weak heuristic that a
larger box of the same class is nearer, which scored 48.2 percent for MiDaS and
so carries no signal either way, and test 3 selects among GLIP candidates and
therefore measures the detector as much as the depth model. A test against
ground-truth boxes with no detector in the path is required before any claim
that one depth model orders better than the other.

Environment cross-check: MiDaS run in the specguard environment (torch 2.11.0,
transformers 5.17.0) reproduces its result from glip_env (torch 2.1.2,
transformers 4.36.2) to four significant figures: bottom third 1773.56 against
1773.60, top third 831.99 against 832.24. The depth path does not depend on the
environment, which matters because the legacy and the modern stack now run in
different environments.

## E8 - Detector candidate sets: GLIP against SAM 3, before E7

**Written:** 2026-10-29, before the runs.

**Why this runs first.** Two properties of the detector change between the
legacy and the modern stack, and either could produce a difference in E7 that
has nothing to do with detection quality. They are measured separately so that
E7 is not confounded.

First, candidate-set size. A single RefCOCO image gave SAM 3 fifty boxes for
"person" at its default threshold of 0.3, with scores from 0.96 downward. SAM 3
segments every instance of a concept exhaustively, where GLIP returns what
passes a score threshold of 0.2 (D8). Phase 1 experiment E2 established that
selection, not detection, is where programs lose: the correct box was present
in 95.8 percent of candidate sets, while detector order recovered only 54.2
percent and CLIP re-ranking 28.6 percent. A larger candidate set therefore
makes the selection problem harder even if detection improves.

Second, the box source. Sam3Processor exposes both predicted boxes and instance
masks from one forward pass. Tight bounding boxes of masks are generally
tighter than the COCO-style boxes RefCOCO is annotated with, so the choice can
shift IoU without any change in what the detector found. On one image the two
sources agreed exactly on all fifty boxes, which is one observation, not a
result.

**Protocol.** 100 RefCOCO testA images drawn with a fixed seed, recorded in
eval/sample_ids/. For each referent the prompt is the COCO category name of the
annotated object, a bare noun: Phase 1 measured that 85.9 to 96.3 percent of
generated find() calls carry a single-word argument, so this is what the
pipeline actually passes. GLIP runs in glip_env at threshold 0.2, SAM 3 in the
specguard environment at 0.3 (D29). Each writes JSON; the comparison is made
offline from the archived files.

**Prediction 1 (candidate count).** The median number of candidates per image
is at least twice as large for SAM 3 as for GLIP.

*Falsifier:* a median within 50 percent of GLIP's means candidate-set size is
not a confound, and no cap is introduced.

**Prediction 2 (box source).** Predicted boxes and tight mask boxes agree
closely: mean IoU between the two at least 0.95, and fewer than 10 percent of
detections differing by more than 2 pixels on any side.

*Falsifier:* a mean IoU below 0.95, or more than 10 percent differing, means
the choice is material and must be settled by evidence against ground truth
rather than by preference. The default stays at predicted boxes either way
until that evidence exists.

**Also recorded, as a diagnostic bound and never as accuracy.** The share of
images in which some candidate reaches IoU 0.5 or more with the ground-truth
box, for each detector. This is the counterpart of the 95.8 percent ceiling
measured for GLIP in E2. It is an upper bound under perfect selection, not a
result, and the project rule that oracle runs are never reported as accuracy
applies to it.

**Status.** Not started.


**Protocol addendum (2026-10-29, written after the sample was built and before
any detector ran).** The sample is 97 person referents, 1 dining table, 1 hot
dog, 1 snowboard. This is a property of RefCOCO testA, which is the
person-dominated split by construction, and not an artefact of the draw: one
referent per image, seed 4, recorded in eval/sample_ids/e8_sample.tsv. E7 runs
on testA under D23, so the sample is representative of where the comparison
will be made. The consequence is that E8 measures candidate sets for a crowded
category, where instances per image are many; its conclusions are not extended
to sparse categories without a separate measurement on testB.

### E8 result (2026-10-29). Both predictions falsified.

Jobs 32901 (GLIP, glip_env) and 32902/32903 (SAM 3, specguard environment),
100 RefCOCO testA images, prompt is the referent's COCO category name.

| | GLIP-L at 0.2 | SAM 3 at 0.3 |
|---|---|---|
| candidates per image, median | 13 | 6 |
| candidates per image, mean | 19.59 | 10.91 |
| candidates, max | 100 | 106 |
| ceiling at IoU 0.5 | 99.0 | 98.0 |
| top-1 at IoU 0.5 | 31.0 | 38.0 |
| predicted box against mask box, mean IoU | not applicable | 0.9442 |
| mask-source ceiling / top-1 | not applicable | 98.0 / 38.0 |

Prediction 1 is falsified, and in the opposite direction. SAM 3 returns fewer
candidates than GLIP, not at least twice as many: a median of 6 against 13 and
a mean of 10.91 against 19.59. The fifty detections seen on one image during
the smoke test were an outlier; the maxima are comparable at 106 and 100.
Candidate-set inflation is therefore not a confound in E7, and no cap is
introduced: the D12 knobs max_detections and find_nms_iou stay at 0, the
setting under which every previously reported number was produced.

Prediction 2 is falsified narrowly. The mean IoU between a predicted box and
the tight bounding box of its mask is 0.9442, below the stated 0.95. The two
box sources do differ. The difference does not reach the metric: ceiling is
98.0 for both and top-1 is 38.0 for both. The default stays at predicted boxes,
now on evidence rather than on preference, and the mask path remains available
behind sam3_box_source for any later test at a stricter IoU threshold, where a
5.6 percent difference in box geometry could matter more.

Observed, not predicted, and therefore not a result of this experiment: SAM 3
reaches a higher top-1 than GLIP, 38.0 against 31.0, with half the candidates
and an equal ceiling. If that holds at scale it bears directly on the Phase 1
E2 finding that selection rather than detection is where programs lose. E7
tests it on full splits; nothing is claimed from 100 images.

Determinism: the SAM 3 run was repeated in job 32903 and reproduced every
figure exactly, so the modern detector is deterministic in execution as the
legacy one is.

Scope. 100 images, 97 of them person referents, one referent per image, testA,
bare-noun prompts. The ceiling figures are diagnostic bounds under perfect
selection and are never reported as accuracy.

### E7 protocol amendment (2026-10-29, before any E7 run)

Generation is independent of the perception stack: the text of a generated
program does not depend on whether it will be executed against GLIP or SAM 3.
E7 therefore generates each cell once and executes the same programs.jsonl
twice, once under STACK=legacy in glip_env and once under STACK=modern in the
specguard environment.

This makes the legacy-versus-modern comparison paired on identical programs, so
the generation variance measured on 2026-10-28 - 10 to 13 percent of program
text, 0.20 points of accuracy - cannot contribute to the difference between the
two stacks. It also halves the generation cost, which matters under the
two-job queue limit.

The three-run protocol of D28(c) still applies to any claim about a condition's
accuracy, where the band is reported alongside the point estimate. It does not
apply to the stack delta, which is exact for a given program set.

## E7 result, part 1 (2026-10-30). Hypothesis 2 falsified.

Jobs 32910 (legacy, glip_env, 6:55:42) and 32911 (modern, specguard
environment, 8:49:08), 50 shards each, 10 of 10 cells executed, none failed.
Full testA: RefCOCO 5657 expressions, RefCOCO+ 5726. All figures below are from
results/phase2a_e7/stats/, confidence intervals are ref_id cluster bootstraps,
and an interval excluding zero is what "significant" means here.

### Control: the legacy arm reproduces Phase 1 exactly

All ten legacy cells equal their Phase 1 full-split values to the last decimal:
B0 53.40 and 49.00, C5 DeepSeek 49.96 and 43.26, C5 Qwen 47.11 and 43.05, C2
Qwen 38.66 and 28.55, C1 0.00 on both. The migrated package under today's code
therefore reproduces the Phase 1 tables on identical programs. The 2.2 point
drift found on 2026-10-28 is specific to the August 2026 executor and does not
affect the Phase 1 October results.

### Hypothesis 2: modern B0 exceeds modern C5 in every cell

Falsified. It survives in one of four cells.

| dataset, generator | legacy B0 minus C5 | modern B0 minus C5 |
|---|---|---|
| RefCOCO, DeepSeek | 3.45 (1.79, 5.11) | 0.12 (-1.37, 1.60), not significant |
| RefCOCO, Qwen | 6.29 (4.55, 8.01) | 2.02 (0.53, 3.49) |
| RefCOCO+, DeepSeek | 5.75 (4.40, 7.06) | **-1.64 (-2.84, -0.47)**, C5 above B0 |
| RefCOCO+, Qwen | 5.96 (4.84, 7.08) | 0.86 (-0.26, 1.96), not significant |

On the legacy stack B0 beats both generators on both datasets by about 3.5 to
6.3 points, with McNemar p from 8e-07 to 1e-29. On the modern stack the gap is
gone in three cells and reversed in the fourth: DeepSeek C5 exceeds B0 on
RefCOCO+ by 1.64 points, cluster interval (0.47, 2.84), p=0.0029. The reversal
sits entirely in the non-spatial subset, 1.85 (0.64, 3.04) on n=5132; the
spatial subset of RefCOCO+ is 594 expressions and shows nothing, -0.17
(-4.09, 3.65).

### The mechanism: the stack change moves B0 and the programs in opposite directions

Paired on identical programs, so only perception differs.

| cell | legacy to modern | cluster CI | p |
|---|---|---|---|
| B0 RefCOCO | +0.67 | (-1.14, 2.52) | 0.40 |
| B0 RefCOCO+ | **-2.17** | (-3.77, -0.61) | 0.002 |
| C2 Qwen RefCOCO | +3.13 | (1.76, 4.48) | 3e-07 |
| C2 Qwen RefCOCO+ | +0.51 | (-0.72, 1.73) | 0.38 |
| C5 DeepSeek RefCOCO | +4.00 | (2.37, 5.64) | 4e-08 |
| C5 DeepSeek RefCOCO+ | +5.22 | (3.49, 6.95) | 9e-13 |
| C5 Qwen RefCOCO | +4.95 | (3.42, 6.45) | 5e-13 |
| C5 Qwen RefCOCO+ | +2.93 | (1.38, 4.46) | 2e-05 |

The modern stack gives B0 nothing: no change on RefCOCO and a significant loss
on RefCOCO+. It gives every program condition between 2.9 and 5.2 points, and
every one of those intervals excludes zero. The closing of the B0-to-C5 gap is
therefore not B0 standing still while programs catch up by chance; it is the
same detector helping one and hurting the other.

This is the prediction recorded in roadmap Section 2.6 before any modern run,
and it now has three independent measurements behind it. E8 found SAM 3 ahead
of GLIP on bare nouns, top-1 38.0 against 31.0 with half the candidates. The
SAM 3 paper states the model is not designed for long referring expressions
(arXiv:2511.16719). B0 passes the whole expression and loses; programs pass
bare nouns, 85.9 to 96.3 percent of find() calls being single words in Phase 1,
and gain.

C1 is 0.00 on both stacks on both datasets. A missing return-type contract is a
program-level failure and no detector repairs it.

### Hypothesis 1: the ordering C1 < C2 < C4 < C5

Holds where measured: C1 0.00 < C2 41.79 < C5 52.06 on modern RefCOCO, and
0.00 < 29.06 < 45.98 on modern RefCOCO+. C3 and C4 are not yet run, so the
hypothesis is not yet fully tested.

### Hypothesis 3: the B0 gain is smaller on RefCOCOg

Not yet tested; RefCOCOg is not in the current cell list. The RefCOCO+ result
points the same way, since B0 loses most where expressions carry attributes
rather than locations.

### Efficiency, a Phase 2A deliverable

Peak GPU memory, logged per job through scontrol listpids: legacy 33208 MiB
over 2472 samples, modern

## E7 result, part 2 (2026-10-31). Hypothesis 3 falsified, in the opposite direction.

Twenty-four of thirty-two cells complete on both stacks, including all of
RefCOCOg test (9602 expressions). Figures from results/phase2a_e7/stats/,
ref_id cluster bootstrap intervals, an interval excluding zero means
significant.

### The B0-to-C5 gap shrinks on every dataset and both generators

| dataset, generator | legacy B0 minus C5 | modern B0 minus C5 |
|---|---|---|
| RefCOCO, DeepSeek | 3.45 (1.79, 5.11) | 0.12 (-1.37, 1.60), ns |
| RefCOCO, Qwen | 6.29 (4.55, 8.01) | 2.02 (0.53, 3.49) |
| RefCOCO+, DeepSeek | 5.75 (4.40, 7.06) | **-1.64 (-2.84, -0.47)**, C5 above B0 |
| RefCOCO+, Qwen | 5.96 (4.84, 7.08) | 0.86 (-0.26, 1.96), ns |
| RefCOCOg, DeepSeek | 11.21 (10.00, 12.40) | 2.01 (0.96, 3.07) |
| RefCOCOg, Qwen | 16.61 (15.36, 17.83) | 9.85 (8.73, 10.99) |

On the legacy stack B0 beats the program condition in all six cells, by 3.45 to
16.61 points, every interval excluding zero. On the modern stack B0 still wins
three, draws two and loses one. The gap falls in every cell: by 97, 68, 86, 82
and 41 percent respectively, and past zero on RefCOCO+ with DeepSeek.

The Phase 1 headline, that generated programs lose to the detector they call,
is therefore specific to the 2021-22 perception stack. With a 2026 detector it
survives only on RefCOCOg with the weaker generator.

### Hypothesis 3: the modern B0 gain is smaller on RefCOCOg

Falsified, and the direction is reversed. The gain is largest there.

| dataset | B0 legacy to modern | significant |
|---|---|---|
| RefCOCO+ | **-2.17** (-3.77, -0.61) | yes, a loss |
| RefCOCO | +0.67 (-1.14, 2.52) | no |
| RefCOCOg | **+3.18** (1.85, 4.48) | yes, p=2.4e-07 |

The reasoning behind the prediction was that B0 passes the whole expression to
the detector, that the SAM 3 paper states the model is not designed for long
referring expressions (arXiv:2511.16719), and that RefCOCOg expressions are
longest at 8.43 words against 3.61 and 3.53. The data do not support it. B0
gains most where expressions are longest and loses only on RefCOCO+.

What separates RefCOCO+ is not length but content: it is the split that forbids
location words, so its expressions are carried by attributes. [Judgment] The
pattern across the three splits is consistent with SAM 3 being weaker than GLIP
at discriminating among same-category instances by attribute alone, while being
stronger on descriptive text that supplies additional noun anchors. This is a
hypothesis for Phase 2B to test, not a finding of E7; what E7 establishes is
the split dependence itself.

### The programs gain most where expressions are longest

| cell | legacy to modern | cluster CI |
|---|---|---|
| C5 DeepSeek RefCOCOg | **+12.37** | (11.10, 13.63) |
| C5 Qwen RefCOCOg | +9.94 | (8.70, 11.12) |
| C2 DeepSeek RefCOCOg | +7.57 | (6.54, 8.59) |
| C4 DeepSeek RefCOCOg | +6.99 | (5.75, 8.21) |
| C5 DeepSeek RefCOCO+ | +5.22 | (3.49, 6.95) |
| C5 Qwen RefCOCO | +4.95 | (3.42, 6.45) |
| C5 DeepSeek RefCOCO | +4.00 | (2.37, 5.64) |
| C2 Qwen RefCOCOg | +3.74 | (2.73, 4.76) |
| C2 Qwen RefCOCO | +3.13 | (1.76, 4.48) |
| C5 Qwen RefCOCO+ | +2.93 | (1.38, 4.46) |
| C2 Qwen RefCOCO+ | +0.51 | (-0.72, 1.73), ns |

Every program condition improves, ten of eleven significantly, and the four
largest gains are all on RefCOCOg. That is the half of the decomposition
argument the data do support: the longer the expression, the more a program has
to decompose, and the more the modern detector rewards it. The B0 half of the
same argument is what failed.

### Consequence for Phase 2B

The target Spec-Guard must reach has moved. On the modern stack B0 is 54.07,
46.84 and 55.91 on RefCOCO, RefCOCO+ and RefCOCOg, and the unaided C5 condition
is already level with it on two of six cells and above it on one. The remaining
gap is largest on RefCOCOg with Qwen, 9.85 points, which is where a
specification layer has the most to recover.

### Still outstanding

C4 Qwen RefCOCOg, all four C3 cells and the three Yi cells are still executing
on the legacy side; the modern side finished all thirty-two. The SAM 3
threshold remains at the library default of 0.3 and is untuned.

## E7 complete (2026-11-01). H1 holds, H2 and H3 falsified.

Jobs 32910 and 32911 (first ten cells), 32921 and 32922 (remaining twenty-two).
Thirty-two cells on each stack, none failed. RefCOCO testA 5657 expressions,
RefCOCO+ testA 5726, RefCOCOg test 9602. Generation was not repeated: the
archived Phase 1 programs were executed once per stack, so every comparison
below is paired on identical program text. Intervals are ref_id cluster
bootstraps; an interval excluding zero is what significant means.

### Hypothesis 1: C1 < C2 < C4 < C5. Holds.

Modern stack, every dataset and generator:

| | C1 | C2 | C4 | C5 |
|---|---|---|---|---|
| RefCOCO Qwen | 0.00 | 41.79 | 46.76 | 52.06 |
| RefCOCO DeepSeek | 0.00 | 37.65 | 48.31 | 53.95 |
| RefCOCO+ Qwen | 0.00 | 29.06 | 37.20 | 45.98 |
| RefCOCO+ DeepSeek | 0.00 | 29.88 | 39.59 | 48.48 |
| RefCOCOg Qwen | not run | 29.22 | 37.37 | 46.05 |
| RefCOCOg DeepSeek | not run | 34.25 | 45.54 | 53.90 |

The ordering holds on the legacy stack too. The specification effect is
therefore not an artefact of the 2021-22 perception models: adding a
return-type contract, then conditional depth, then the descriptive prompt
raises accuracy monotonically whichever detector executes the program.

C3, the unconditional depth prompt, sits below C2 for Qwen on RefCOCO
(40.39 against 41.79) and on RefCOCO+ (28.05 against 29.06), and above C2 for
DeepSeek. The same generator-dependent over-application was measured in Phase 1
on the legacy stack. It survives the tool change unchanged, which was not
predicted and is recorded here as an observation.

### Hypothesis 2: modern B0 exceeds modern C5 in every cell. Falsified.

| dataset, generator | legacy B0 minus C5 | modern B0 minus C5 |
|---|---|---|
| RefCOCO, DeepSeek | 3.45 (1.79, 5.11) | 0.12 (-1.37, 1.60), ns |
| RefCOCO, Qwen | 6.29 (4.55, 8.01) | 2.02 (0.53, 3.49) |
| RefCOCO, Yi | 6.88 (5.12, 8.61) | 2.37 (0.87, 3.83) |
| RefCOCO+, DeepSeek | 5.75 (4.40, 7.06) | **-1.64 (-2.84, -0.47)** |
| RefCOCO+, Qwen | 5.96 (4.84, 7.08) | 0.86 (-0.26, 1.96), ns |
| RefCOCOg, DeepSeek | 11.21 (10.00, 12.40) | 2.01 (0.96, 3.07) |
| RefCOCOg, Qwen | 16.61 (15.36, 17.83) | 9.85 (8.73, 10.99) |

On the legacy stack B0 beats the best program condition in all seven cells, by
3.45 to 16.61 points. On the modern stack it wins four, draws two, and loses
one: DeepSeek C5 exceeds B0 on RefCOCO+ by 1.64 points, p=0.0029.

The Phase 1 headline, that generated programs lose to the detector they call,
is specific to the perception stack it was measured on.

### Hypothesis 3: the modern B0 gain is smaller on RefCOCOg. Falsified, reversed.

| dataset | B0 legacy to modern |
|---|---|
| RefCOCO+ | -2.17 (-3.77, -0.61), a significant loss |
| RefCOCO | +0.67 (-1.14, 2.52), ns |
| RefCOCOg | +3.18 (1.85, 4.48), p=2.4e-07 |

The prediction rested on expression length and on the SAM 3 paper's statement
that the model is not designed for long referring expressions
(arXiv:2511.16719). B0 in fact gains most on the longest-expression split and
loses only on RefCOCO+.

### The stack change helps programs and not the baseline

Twenty-five program-condition deltas, legacy to modern, paired on identical
programs: twenty are significantly positive, five are not significant, and
none is significantly negative. The three baseline deltas are +0.67 ns,
+3.18 and -2.17.

Largest gains, all on RefCOCOg: C5 DeepSeek +12.37 (11.10, 13.63), C5 Qwen
+9.94, C2 DeepSeek +7.57, C4 DeepSeek +6.99.

All five non-significant program deltas are on RefCOCO+: C2 Qwen +0.51,
C3 Qwen +1.14 (p=0.074), C3 DeepSeek +0.58, C4 Qwen -0.84 (p=0.20), C4
DeepSeek +0.07. RefCOCO+ is also the only split where B0 loses. The weakness
of the modern stack is therefore specific to that split rather than to the
baseline, and it affects the conditions that rely least on the descriptive
prompt; C5, which relies on it most, still gains there (+2.93 and +5.22).

[Judgment] RefCOCO+ is the split that forbids location words, so its
expressions are carried by attributes. The pattern is consistent with SAM 3
being weaker than GLIP at separating same-category instances by attribute
alone. This is a hypothesis for Phase 2B, not a finding of E7; E7 establishes
the split dependence.

Yi-Coder-9B, on the reduced grid of D27, follows the same pattern: C5 +5.18
(3.72, 6.66), C2 +2.56, and the gap to B0 falling from 6.88 to 2.37. Its C1 is
the only non-zero C1 in the study and it also gains, 4.03 to 5.30 (0.83, 1.75),
p=9e-09. Where a program is valid the perception upgrade helps it; where the
return-type contract is broken, as for Qwen and DeepSeek at C1, no detector
recovers anything and both stacks score 0.00.

### Efficiency

Peak GPU memory, per job through scontrol listpids: legacy 41528 MiB over
15079 samples, modern 11878 MiB over 3151 samples. The modern stack runs in
3.5 times less memory.

### Caveats

The SAM 3 threshold is the library default of 0.3 and is untuned; GLIP's 0.2
came from a sweep (D8). The modern stack reaches these figures without tuning.

Three perception models changed together. E7 cannot attribute the gains to any
one of them; an ablation swapping one at a time is required before the paper
claims a cause.

Single generation sample per cell. The measured generation variance band is
0.20 accuracy points and execution carries a further 0.02 to 0.05 from
timeouts and rare selection flips. Every effect called significant here is at
least fourteen times that combined figure.

A short concurrent job shared the node during the C3 and Yi cells of the legacy
arm; timeouts are load-dependent, and this is recorded for provenance.


## E9 - Qwen3-VL-8B, the 2026 end-to-end baseline

### Convention probe result (2026-11-01, job 32995)

The box convention was established before any baseline run, because guessing it
wrong produces an exactly-zero table, which this project treats as the
signature of a coordinate bug rather than of a weak model.

100 RefCOCO testA samples (eval/sample_ids/e8_sample.tsv, seed 4), prompt
"Locate <expression>. Report bbox coordinates in JSON format.", scored under
three candidate conventions:

| convention | acc@IoU 0.5 |
|---|---|
| absolute pixels on the original image | 0.0 |
| absolute pixels on the processor-resized image | 0.0 |
| **normalised 0 to 1000** | **95.0** |

Qwen3-VL-8B-Instruct returns coordinates normalised to 0-1000, which are scaled
by the original image width and height. Parsing succeeded on 100 of 100: the
model answers with a fenced JSON list of objects carrying bbox_2d and label.
Peak GPU memory 17726 MiB.

The 95.0 figure is a calibration by-product, not a reported result: 100
samples, 97 of them person referents, one referent per image. The reported
baseline comes from the full splits.

### What this means for the paper

[Judgment] On standard referring expression grounding there is no accuracy
contest. The pipeline's best is 54.07 on RefCOCO testA; a 2026 open-weight VLM
is around 95 on a sample of the same split, consistent with the 90.7 reported
for Qwen3-VL on RefCOCO val (arXiv:2605.07141). No specification layer closes a
forty-point gap.

Paper 1 therefore rests on the three things that gap does not touch, and the
third is no longer optional:

1. The diagnosis, now measured across 32 cells and two perception stacks, and
   shown to be tool-dependent.
2. Auditability: an inspectable program and execution trace, which an
   end-to-end VLM does not provide.
3. Compositional queries, where 2026 models still degrade (OpenRef,
   arXiv:2605.25706). If the VLM is at 95 on ordinary expressions, this is the
   only place a program can win, so the ordinal and multi-target evaluation and
   experiment E6 move from optional to required.

### Next

Full-split baseline on RefCOCO testA, RefCOCO+ testA and RefCOCOg test, saving
the raw model output per sample so that the convention can be re-scored offline
without re-running the model.
## E10 pre-registration - SAM 3 detection threshold

Written before the run. GLIP's threshold of 0.2 came from a sweep (D8); SAM 3
has been run throughout Phase 2A at the transformers default of 0.3, which no
measurement on this data supports.

Design. B0 selects matches[0] from a list sorted by score, with the area
filter, the candidate cap and NMS all off. Top-1 is therefore invariant to the
threshold, and the threshold changes the B0 prediction on exactly one class of
sample: those where the highest detection score falls below it, where B0 falls
back to returning the whole image. One pass over the split recording the top-1
box, its score and the whole-image box is sufficient to evaluate every
threshold offline. Split: RefCOCO val (10834 expressions) and RefCOCO+ val
(10758), in full, no sampling. Grid: 0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30,
0.35, 0.40, 0.50. Metric: accuracy at IoU 0.5, as for D8.

Decision rule. The threshold adopted for the modern stack is the one with the
highest val accuracy on RefCOCO val, with ties broken towards the lower value.
It is fixed before any test-split number is recomputed, and the test splits are
not consulted in choosing it.

H1. The accuracy difference across the whole grid is below 0.5 points on both
val splits, because top-1 is threshold-invariant and the empty-set case is
rare. Falsifier: a spread of 0.5 points or more between the best and the worst
threshold on either split.

H2. If H1 holds for B0, the threshold still matters for the program conditions,
because a program reasons over the whole candidate list rather than its first
element. Falsifier for the follow-up: a C5 run at the best and at the worst B0
threshold differing by less than the measured execution variance of 0.05
points, in which case the default is kept and the matter is closed with the B0
measurement alone.

Reported either way. If H1 is falsified the Phase 2A test numbers are
recomputed at the adopted threshold, and the deviation records that the E7
numbers in this document were produced at 0.3.
## E11 pre-registration - execution variance of a full split

Written before the run. D28 recorded that re-executing the archived August
programs on today's code was bit-identical across two jobs on two nodes. A
later research log entry corrected that for full splits: five E7 legacy cells
differed from the Phase 1 tables by 0.01 to 0.05 points, traced to six samples
reaching the 300 s timeout under load and one rare candidate-selection flip.
The size of that component is therefore estimated, not measured.

Design. One cell is executed twice in the same job, on the same node, with the
same programs, the same stack and the same shard count: legacy C5-DeepSeek on
RefCOCO testA, 5657 samples, programs
20260927T210649__nogit__m1_refcoco_testA_DeepSeek-Coder-V2-Lite_depth_desc_greedy.jsonl.
The two runs are compared per sample, not only on the aggregate.

Metric. The absolute difference in accuracy at IoU 0.5 between the two runs,
the number of samples whose predicted box differs, and the number whose error
field differs.

H1. The accuracy difference is at most 0.05 points, the upper end of the range
already observed. Falsifier: a difference above 0.05.

H2. Every per-sample difference is attributable either to a timeout or to a
candidate-selection flip, with no third mechanism. Falsifier: a differing
sample whose error field is unchanged and whose box change cannot be traced to
either.

Use. The measured value replaces the estimated 0.02 to 0.05 wherever a
reported gap is compared against execution variance, and the paper quotes it
alongside the generation variance band.
## E10 result and E13 pre-registration - the modern stack is re-run at the adopted threshold

E10 result. H1 is falsified, and not marginally. On RefCOCO val the accuracy
across the grid spans 19.3 points and on RefCOCO+ val 15.0, with the best
value at 0.00 on both and a monotone decline as the threshold rises: 68.52 at
0.00 against 54.06 at 0.30 on RefCOCO val, and 53.46 against 42.67 on
RefCOCO+ val. The mechanism is the empty-set fallback. At 0.30 no detection
survives on 31.45 and 31.99 percent of val samples, and B0 then returns the
whole image.

The same measurement on the test splits, from the archived E7 B0 records,
shows how unequal the Phase 2A comparison was: GLIP at its swept threshold of
0.2 returns the whole image on 2.32 percent of RefCOCO testA and 2.79 percent
of RefCOCO+ testA, while SAM 3 at 0.3 does so on 32.58 and 32.36 percent.

Adopted threshold: 0.00, by the decision rule registered with E10. For B0 this
is not a loose setting but the absence of a fallback: the top-scoring detection
is always taken, and since candidates are ordered by score a low-scoring
detection can never become the top one.

E13. All modern-stack cells of the E7 grid, and the seven Yi cells added in
E12, are re-executed at the adopted threshold. The legacy arm is untouched;
GLIP keeps the threshold swept for it in D8. The archived runs at 0.3 are kept
as the record of what was executed before and are not overwritten.

Tuning scope. The threshold is tuned on val with the no-program baseline,
because programs were generated for the test splits only and no val programs
exist. The same value is then applied to every condition. No test split enters
the choice.

H3. The modern-stack conclusions of E7 change. Specifically, B0 on the modern
stack rises by close to the val margin, and the stack delta against the legacy
arm turns clearly positive where it was near zero. Falsifier: modern B0 on
RefCOCO testA rising by less than 5 points.

H4. The program conditions gain less than B0 does, because a program reasons
over the whole candidate list and at threshold 0.00 that list contains every
detection the model emits, including many weak ones. Falsifier: any program
condition gaining more than B0 on the same dataset.

Risk recorded in advance: with no threshold, candidate lists are longer, so
execution is slower and more samples may reach the 300 s timeout. Timeout
counts are compared against the archived 0.3 runs, where 2 of 32 modern cells
had any timeout at all.y

## E6 pre-registration - a program over 2026 perception

Written before the run. E9 measured Qwen3-VL-8B-Instruct used alone, at 93.39,
90.27 and 88.74 on the three splits, 33 to 42 points above the program
pipeline. E6 asks the opposite question: whether a program placed over that
same perception beats the perception used alone, at least on the queries where
the model itself is weakest.

Design. Qwen3-VL replaces the detector behind find(). The program is unchanged
and the generators are unchanged; only the perception module differs. The
no-program comparison is E9 itself, which is exactly find(full query)[0] under
this module, so no new baseline run is needed.

Two design questions are settled by calibration before any cell is run, on 100
samples of RefCOCO testA, and recorded as a deviation whatever the answer:

  (a) Candidate list. find() requires a list, and the programs iterate and
      filter over it. The prompt is changed to request every instance of the
      phrase rather than one box. The calibration records how many boxes are
      returned per call, whether the count varies with the phrase, and how
      often a single box is returned.

  (b) Rank. The pipeline sorts candidates by detector confidence and Qwen3-VL
      reports none. The model's own output order is used as the rank. The
      calibration reports how often the first returned box is the one closest
      to the ground truth, which is the only evidence available for whether
      that order carries signal.

If the calibration shows one box returned on most calls, the programs
degenerate to the no-program baseline and the experiment answers nothing. In
that case E6 stops at the calibration, the finding is recorded, and the
remaining effort goes to Phase 2B.

Cells. Two, chosen to be decisive rather than complete: C5-DeepSeek on
RefCOCO+ testA, where the baseline's spatial subset trails its non-spatial one
by 8.62 points, and C5-DeepSeek on RefCOCOg test, where the expressions are
longest. A program makes one to three find() calls per sample, so each cell is
roughly 15,000 model calls against E9's 21,592 in 6.5 hours.

H1. Overall accuracy does not beat the baseline. The Phase 1 mechanism
predicts this: programs reduce the query to bare nouns on 85.9 to 96.3 percent
of detector calls, which discards the long-expression understanding that gives
this model its 90 percent. Falsifier: a program condition exceeding the E9
accuracy on either dataset.

H2. On the spatial and relational subset the program beats the baseline.
Falsifier: no gain on that subset on either dataset, with the cluster bootstrap
interval including zero.

H3. The gain, if any, is larger on RefCOCOg than on RefCOCO+, because its
expressions are longer and carry more relational structure. Falsifier: the
RefCOCO+ gain exceeding the RefCOCOg gain.

Reported either way. H1 is expected to hold and is registered so that the
result is not later presented as a surprise. The contribution this experiment
can support is narrow and stated in advance: that an auditable program over
2026 perception helps on compositional queries, not that it competes on
aggregate accuracy.
### E6 amendment, before any run

Measured on the archived programs rather than assumed, with the find()
arguments extracted from the program text. The Phase 1 figure of 85.9 to 96.3
percent single-word arguments describes conditions like C2. On C2-DeepSeek
RefCOCO it is 88.3 percent, with 1.13 words per argument; on C5-DeepSeek it is
54.7 percent, with 2.26 words, and the argument equals the full query on 23.4
percent of calls against 11.7. C5 also leaves only 25 programs with no find()
call, against 524 for C2.

Two consequences. H1 stands, because a bare noun still reaches the perception
module on over half the calls, but its basis is this measurement and not the
Phase 1 figure, which belongs to a different condition. And the cost estimate
falls: find() is called 1.05 times per program, so the two cells are about
6,000 and 10,000 model calls, roughly 1.8 and 3 hours at the rate E9 measured,
and both fit in one job.

Recorded as a result in its own right: the specification that C5 adds is
visible in the program text as richer find() arguments, which is a static
measurement of the same mechanism the rescue rate shows behaviourally.
## E13 withdrawn, and E14 pre-registration - the defect is the fallback, not the threshold

E13 was cancelled after 65 and 45 minutes, jobs 33052 and 33053, before any
cell completed. Its first cell, modern C2-DeepSeek on RefCOCOg, was running at
a mean IoU of 0.147 against 0.3524 for the same cell at threshold 0.3. The
cause is measured: at threshold 0.00 SAM 3 returns exactly 200 candidates on
every sample, which is its own cap. B0 is unaffected because it takes the top
one; a program sorts and filters over all 200 and picks badly.

H4 of the E13 pre-registration said the program conditions would gain less
than B0. They do not gain less, they lose heavily, so H4 is falsified in a
stronger form than it was written.

The reading of E10 that led to E13 was wrong, and the error is recorded as
such. Three distinct problems were treated as one. The whole-image fallback
when no detection survives harms B0, on 32 percent of modern samples. The
length of the candidate list harms the programs. The threshold is only the
instrument through which both act, and no single value of it can be right for
both.

Corrected design, in three parts.

First, the no-program baseline is redefined: B0 returns the detector's
top-scoring detection unconditionally, rather than the whole image when no
detection passes the threshold. The detector's best guess for the query is its
top detection whether or not that detection clears an arbitrary score; the
whole image is an artefact of the harness, not a property of the baseline.
This strengthens the baseline that currently beats every program condition,
which is stated rather than buried.

Second, the modern detector's threshold is calibrated against the candidate
list length rather than against B0 accuracy, because under the corrected
definition the threshold no longer affects B0 at all. GLIP at its swept 0.2
presents the programs with a candidate list of some mean length; the SAM 3
threshold adopted is the one whose mean length matches it on val. The
comparison between stacks is then about detection quality at a comparable list
length, not about one stack handing the programs ten times more candidates
than the other.

Third, only the modern program cells are re-executed. The legacy program cells
keep GLIP at 0.2 and are untouched, so the principal finding of this phase,
the C5 against C2 complementarity, does not depend on any of this: B0 does not
enter it and the legacy arm does not change.

E14 is the calibration pass that part two needs. One pass per detector per val
split records, for every sample, the top-scoring box and its score and the
number of candidates surviving each threshold in the grid 0.00 to 0.50. From
those records both quantities follow offline: the corrected-B0 accuracy at any
threshold for either stack, and the mean candidate length per threshold for
count matching. Splits: RefCOCO val and RefCOCO+ val, in full. Detectors: GLIP
at its own grid and SAM 3 at its own.

H1. GLIP at 0.2 presents a mean candidate list an order of magnitude shorter
than SAM 3 at 0.00. Falsifier: the two within a factor of two of each other,
in which case list length cannot explain the E13 collapse and the diagnosis
above is wrong.

H2. Under the corrected B0 definition, the modern stack's B0 exceeds the
legacy stack's on all splits, because SAM 3's top detection is better than
GLIP's even where its scores are low. Falsifier: modern corrected B0 at or
below legacy corrected B0 on any split.

H3. The threshold that matches GLIP's mean candidate length lies above 0.00 and
below 0.30. Falsifier: a matching value outside that interval, which would mean
the two detectors' score distributions are not comparable in this way and a
different calibration is needed.
## E15 pre-registration - is there a decidable condition under which the program beats the detector

Written before any feature is tried. G1 and G2 as specified route away from
the program and converge on the baseline, which cannot exceed it. The question
this experiment settles is the opposite one: whether there is a condition,
decidable without seeing either answer, under which the program beats the
no-program baseline. If there is, Spec-Guard runs the detector by default and
the program only under that condition. If there is not, the accuracy route is
closed for this method and the contribution stands on the diagnosis, the
compositional subset and auditability.

Headroom, measured first so the ceiling is known before the search: the share
of samples the program wins and the baseline loses is 12.02 percent for
C5-DeepSeek on RefCOCO testA, 7.54 on RefCOCO+ testA and 10.50 on RefCOCOg
test, with 680 against 875, 432 against 761 and 1008 against 2084 discordant
samples in the two directions. A perfect router would reach 65.42, 56.55 and
63.23 against the baseline's 53.40, 49.00 and 52.73. No router can exceed
that, and only by identifying those samples without the answer.

Protocol against overfitting. Expressions are split by ref_id into two halves
with numpy seed 4, so no referent appears in both. Gates are searched on half
A alone. The gate selected there is applied once to half B and that is the
reported number. Half B is not consulted during the search, and the search is
not repeated after seeing it.

Candidate features, fixed now, all decidable from the program text, the
expression, or the recorded execution outcome without knowing whether either
branch was correct:

  1. G2 does not fire, that is every content word of the expression survives
     into some find() argument
  2. G1 does not fire
  3. is_spatial, the Phase 1 lexicon
  4. the number of find() calls the program makes
  5. the mean word count of its find() arguments
  6. the token count of the expression
  7. the program uses a depth primitive
  8. the program sorts or filters over the candidate list
  9. the recorded return kind is a patch

Selection rule. A gate is a single feature or a conjunction of at most two,
with numeric features thresholded on a fixed grid of deciles computed on half
A. The gate chosen is the one maximising the accuracy gain over the baseline
on half A, subject to the program winning more often than the baseline within
the gated set. At most 90 candidate gates are evaluated, which is recorded so
the multiplicity is known.

H1. At least one gate gives a gain over the baseline on half A that is
positive and survives on half B with a cluster bootstrap interval excluding
zero. Falsifier: no gate transfers, that is every gate with a positive gain on
half A has an interval including zero on half B.

H2. The best gate includes feature 1 or feature 5, because both measure
whether the query reached the perception module intact, which is the mechanism
the prompt ladder and the complementarity result both point at. Falsifier: the
best gate using neither.

H3. The gain is larger on C5 cells than on C2 cells, because C5 already has
the better win-to-loss ratio among discordant samples, 680 against 875 as
opposed to 543 against 1830. Falsifier: a C2 cell gaining more than every C5
cell.

Reported either way, and the falsification of H1 is the result that closes the
accuracy route rather than a setback to be worked around.
## E16 pre-registration - the modern arm re-executed at the calibrated threshold

Written while the jobs run and before any cell is read. The design was fixed
in the E14 entry, which registered that only the modern program cells would be
re-executed and that the threshold would be whichever value matched GLIP's
mean candidate-list length. That value is 0.05: GLIP at its swept 0.2 presents
a mean of 14.54 candidates and SAM 3 presents 14.33 at 0.05.

Cells: the 32 modern cells of the E7 grid plus the 7 Yi cells added in E12, 39
in all, in two balanced jobs of 19 and 20 cells. Tags carry _t005 so the runs
at 0.30 are neither skipped nor overwritten; they remain the record of what was
executed before. The legacy arm is untouched.

The baseline these are compared against is the corrected one from E14, which
takes the detector's top detection unconditionally: 69.70, 58.35 and 71.12 on
RefCOCO testA, RefCOCO+ testA and RefCOCOg test, against 53.28, 48.93 and 52.73
for the legacy detector.

H1. Every modern program condition rises relative to its run at 0.30, because a
list of 14 candidates is more useful to a program than the 1.86 it had.
Falsifier: any cell falling.

H2. Every modern program condition remains below the corrected modern baseline,
by a margin far larger than the 3.45 to 6.88 points Phase 1 measured on the
legacy stack. Falsifier: any cell reaching or exceeding 69.70, 58.35 or 71.12 on
its split.

H3. The C5 against C2 complementarity effect, which is this phase's principal
finding, survives on the modern arm at the new threshold, as it already does on
the legacy arm. Falsifier: fewer than four of the six modern cells positive.

Reported either way. H2 is expected to hold and is registered so that a result
making the central claim stronger is not presented as a surprise: the Phase 1
finding would then hold more clearly under 2026 perception than under 2021,
which is the opposite of what the uncorrected E7 appeared to show.
### E16 result - H1 falsified; the run stopped after three cells

Three RefCOCOg cells completed before the run was stopped, jobs 33388 and
33389; 33388 was also cancelled externally at 23:40. All three fell relative to
the same cells at 0.3: C5-DeepSeek 53.90 to 51.12, C2-DeepSeek 34.25 to 23.94,
C2-Qwen-7B 29.22 to 20.42. Timeouts were 7, 3 and 0 of 9602, so this is not a
load effect. H1 is falsified in every cell measured, and the remaining 36 cells
were not run, since they would have taken about three days to repeat a
direction already established three times.

The calibration criterion was wrong. Matching the mean candidate count to
GLIP's assumed that a candidate means the same thing under both detectors. It
does not: SAM 3's low-scoring candidates are mostly spurious, and a program
choosing among 14 of them by position picks badly. The fall is smallest for C5,
which passes descriptive phrases, and largest for C2, which passes bare nouns,
so the threshold interacts with the same argument-richness mechanism the
prompt ladder shows.

H2 is untested at 0.05 and holds at 0.3: the best modern program condition,
C5-DeepSeek, is 15.75, 9.87 and 17.22 points below the corrected baseline.
H3 is unaffected, because the complementarity result never involved B0.
Programs are therefore evaluated at 0.3 (D33).

---

## E17 - Programs on OpenRef ordinal and multi-target queries (pre-registered 2026-11-13)

### Question
Do generated programs ground ordinal and multi-target expressions better than a 2026 VLM
(Qwen3-VL-8B) and than the program-free detector baseline, and is any advantage due to the
LLM writing a program rather than to structure that a fixed hand-written rule supplies?

### Data
OpenRef (arXiv 2605.25706, Apache-2.0), Hugging Face Wuzj/OpenRef, revision
e82876c9cbf3fd47ac55a1e0ec68822ba3c9ef85. SHA-256 of every file in
vipergpt_store/data/openref/SHA256SUMS.txt. Version check: train 12,286 + val 1,760 +
test 3,540 = 17,586, equal to the image count reported by the paper.

| Set | Use | Ordinal | Multi | Single |
|---|---|---|---|---|
| test (test/*_test_labels.json) | Reported numbers only; run once on frozen code | 195 | 983 | 503 |
| dev = train + val, filename prefix | Prompt design, debugging, threshold choice | 776 | per prefix | per prefix |

Single is included as a control category where the VLM is known to be strong. None, Logo,
Celebrity, Landmark and Polysemy are out of scope: they test recognition of named entities
or rejection, not composition.

Expressions are used verbatim, including the braces in ordinal templates ("{fifth}"), for
every system.

### Metric
Per-sample F1 at IoU 0.5, averaged over samples, as defined in the OpenRef paper:
F1_i = 2 TP_i / (2 TP_i + FP_i + FN_i). Matching is one-to-one, greedy by descending IoU,
a match requiring IoU >= 0.5 (the paper does not specify the matching; this is our choice,
stated). Boxes: GT [x, y, w, h] in percent of original size, converted to pixels. A system
returning no box on a sample with targets scores 0 on that sample.
Statistics: 95 percent bootstrap intervals and paired-difference intervals, resampling
samples (each test image is unique), 10,000 draws, seed 4.

### Systems
- S1 Qwen3-VL-8B-Instruct direct: same weights as E9, prompt asking for all matching boxes
  as a JSON list; coordinates normalised 0-1000 (D31).
- S2 B0: SAM 3 with the full expression; returns every detection with score >= tau.
  tau chosen on dev from {0.3, 0.4, 0.5, 0.6, 0.7} by mean F1 over the dev ordinal, multi
  and single sets, then fixed. Top-1 variant also reported.
- S3 Rule baseline (ordinal only): regex parse of the template (direction, ordinal,
  row or column), SAM 3 "person" detections at tau, rows or columns formed by 1-D
  clustering of box centres, index selected. Written and debugged on dev only.
- S4 Programs: C5 prompt, modern stack, find() at tau, DeepSeek-Coder-V2-Lite and
  Qwen2.5-Coder-7B. The prompt is amended so execute_command may return a list of patches
  (C5-L); the amendment is committed before any dev run. Generation greedy, as in E7.

Code, prompts and tau are frozen and tagged e17-frozen before the test run.

### Control (must pass before any comparison enters a table)
C-E17: S1 on test reproduces the paper's Qwen3-VL-8B F1 within 5 points on each of
ordinal (27.7), multi (35.5) and single (74.7). If it does not, the scorer or prompt
differs from the paper's; the paired comparisons below remain valid as internal
comparisons, but no number is set beside the paper's, and the gap is recorded as a
deviation.

### Hypotheses and falsifiers
- H1: on ordinal test, S4 (best generator) F1 > S1 F1; paired interval excludes 0.
  Falsified if the interval includes 0 or lies below it.
- H2: on ordinal test, S3 F1 > S1 F1. If H2 holds and S4 is not above S3, the gain is
  attributed to explicit structure, not to program synthesis, and is reported as such.
- H3: on multi test, S4 F1 > S2 F1; paired interval excludes 0.
  Falsified if not; the E7 and E14 result (programs below their own detector) would then
  extend to multi-target queries.
- H4: on single test, S1 > S4. Expected; reported as the control that the VLM's strength
  on plain grounding is reproduced.

### Not concluded from this experiment
Any claim about None (rejection), named-entity categories, or about Spec-Guard. E6
(Qwen3-VL inside find()) is a separate experiment.

### E17 amendment 1 (2026-11-13, before any test run)
Dev smoke run of S1 (job 33397, 20 dev samples per category) showed that ordinal
templates name arbitrary objects ("... {third} peach", "... {ninth} car"), not only
persons. S3 is therefore amended: the object noun is taken from the template (the
words after the last ordinal clause), and SAM 3 is queried with that noun, not with
"person". No other part of E17 changes.
S1 has no tunable choice; its code is frozen under tag e17-s1-frozen and run on test
before S2 to S4 are developed. The smoke-run numbers (dev, n = 20 per category) are
pipeline checks only and enter no table.

### E17 amendment 2 (2026-11-13, before any S2 or S3 result on dev or test)
(a) The ordinal parser accepts the misspellings found in dev templates ("{nineth}",
"{eight}", 19 of 776 dev samples) and cardinal number words; dev parse rate 776/776.
The test parse rate is reported with the results, not tuned.
(b) S3 grid gains duplicate suppression: greedy NMS at IoU 0.5 or none, chosen with
alpha on dev ordinal F1, because a duplicated detection shifts every ordinal count.
(c) Selection rule, implemented in scripts/e17_offline.py: tau by the mean of S2's dev
ordinal, multi and single F1 (all detections >= tau); alpha and NMS by S3 dev ordinal F1
at that tau; ties to the earlier grid value. S2 top-1 is reported alongside.

### E17 amendment 3 (2026-11-13, after the S4 DeepSeek test execution, before any repair is run)
Observation (job 33418): 1,652 of 1,681 DeepSeek-Coder-V2-Lite C5-L test programs carry
the doctest marker ">>> " on every body line and fail with IndentationError; 29 parse.
Qwen2.5-Coder-7B C5-L programs: 0 of 1,681 carry the marker. Archived DeepSeek C5 programs
on RefCOCO, RefCOCO+ and RefCOCOg: 0 of 20,985 carry it. The executor ran correctly; the
failure is in the generated text.
(a) The pre-registered S4 DeepSeek result is the run on the unmodified programs and is
reported as such. It is not replaced.
(b) Post hoc analysis, labelled as post hoc wherever it appears: the same programs with a
leading ">>>" and at most one following space removed from each line
(scripts/e17_strip_doctest.py), executed with the same executor and tau. The rule reads no
ground truth and no execution result. It is applied to both generators; for Qwen it
changes nothing.
(c) Cause control on dev, 50 samples per category, DeepSeek: the original C5 prompt and
the C5-L prompt on the same OpenRef queries. If C5 produces no marker and C5-L does, the
marker is caused by the C5-L edit; if both do, by the OpenRef queries. Generation only;
counts of programs carrying the marker are the outcome.
H1 and H3 are evaluated on the pre-registered runs. The post hoc row is evidence about
what the programs compute, not a replacement test of H1 or H3.

### E17 amendment 4 (2026-11-13, before any of the runs it registers)
Cause control (amendment 3c), jobs 33420 and 33421, DeepSeek on the same OpenRef dev
queries: original C5 prompt 0 of 150 programs carry the ">>>" marker and 150 parse; C5-L
104 of the first 104 carry it and none parse (final count in the research log). The marker
is caused by the C5-L edit, which placed the added example before the "Examples:" heading,
not by the OpenRef queries.
Observation (job 33417): 33 of 195 Qwen2.5-Coder-7B ordinal programs fail with
"NameError: name 'next' is not defined"; the executor allow-list (_SAFE_BUILTINS) lacks
next, isinstance and the exception class names. Best-case bound with every errored ordinal
program counted correct: S4 minus S1 = +6.67 (95% CI -1.54, +15.38). H1 is therefore not
supported under any treatment of the errors; whether S4 is below S1 or only not above it
is what remains open.
Registered post hoc analyses, each labelled post hoc wherever reported, none replacing a
pre-registered row:
(A) Original C5 prompt (prompts/api_depth_desc.prompt, unchanged since Phase 1) on the E17
test manifest, both generators, same generator code, executor and tau. C5 returns a single
patch, so it is read on ordinal and single; multi is reported but C5 forbids a list.
(B) Sandbox sensitivity: executions repeated with next, iter, isinstance, hasattr and the
common exception classes added to the allow-list at run time (openref_execute.py
--extra-builtins; executor source unchanged). Applied to the Qwen C5-L programs, the
DeepSeek C5-L programs after the amendment 3 strip, and the C5 programs of (A).

---

## E18 - Re-execution of archived programs after D34 (pre-registered 2026-11-13)

### Question
Do the program-condition results of Phase 1, Phase 2A and E17 survive when crops show the
object's own pixels? D34 changes only crop pixels; programs are archived and execution is
deterministic (E11), so every program is re-executed unchanged with the fixed code and
compared with its own pre-D34 record.

### Order (two jobs at a time on the cluster; most consequential first)
1. E17 S4 on OpenRef test: Qwen-7B C5-L; DeepSeek C5-L stripped; Qwen-7B C5; DeepSeek C5.
2. E7 modern C5, DeepSeek and Qwen, RefCOCO testA, RefCOCO+ testA, RefCOCOg test.
3. E7 modern C2 and C4 (complementarity).
4. Legacy stack C2 to C5 (Phase 1 diagnosis).
B0, corrected B0, S1, S3 and E9 do not read crop pixels and are not re-run.

### Predictions and falsifiers
- P1 (control): every program that reads no crop pixels (d34_impact_audit) gives the same
  boxes before and after D34. Any change there means D34 touched more than crops; stop.
- P2: E17 ordinal, two-clause templates, every generator and prompt stays below 10 F1.
  Falsified if any post-D34 run exceeds 10 on two-clause ordinals.
- P3: E17 H1 conclusion holds: S4 (Qwen-7B C5-L) minus S1 on ordinal has a 95% CI
  that does not lie above zero.
- P4: Phase 2A headline holds: modern C5-DeepSeek stays below corrected B0 on all three
  datasets, paired CI excluding zero. Falsified on any dataset where the interval
  includes zero or lies above it; that dataset's conclusion is then withdrawn.

### Reporting
Every re-executed cell is reported pre-D34 and post-D34 side by side, with the
paired difference. Post-D34 numbers replace pre-D34 numbers in every forward-facing table;
the research log keeps both.
---

## E19 - Ordinal specification: worked examples of ordering within rows and columns (pre-registered 2026-11-17)

### Question
E17 found that programs fail on two-clause ordinal expressions (F1 3.3 to 5.8 after D34)
while a fixed rule over the same detections reaches 73.85. Is this a specification failure
that a pure prompt change repairs, without a new API primitive?

### Condition
C5-O: prompts/api_depth_desc_c5o.prompt, built by script as a strict superset of C5-L, with
two worked examples added after the "Examples:" heading (the placement that caused the
DeepSeek doctest markers in E17 is avoided): one one-clause ordinal and one two-clause
ordinal (group detections into rows or columns by centre, sort, index). Objects and wording
are written by hand and are not copied from test. Pure Python over find() results.
C5 and C5-L are unchanged.

### Design discipline
Prompt checked on OpenRef dev only (50 samples per category: parse rate, doctest markers,
return kinds). Code, prompt and tau (0.4, from E17) frozen and tagged e19-frozen before the
single test run. Same executor and post-D34 code as E18.

### Systems on test
S4-O: Qwen2.5-Coder-7B and DeepSeek-Coder-V2-Lite with C5-O; compared with E17 S1, S2, S3
and S4 (C5-L) on the same 1,681 samples.

### Control (must pass before any comparison)
C-E19: on dev, at least 99 percent of DeepSeek C5-O programs parse and none carries ">>>".

### Hypotheses and falsifiers
- H1: two-clause ordinal F1 (n=151) of the better generator exceeds 20. Falsified if not.
- H2: ordinal F1 of S4-O minus S1 (26.67) is positive with the paired interval excluding 0.
  Falsified otherwise.
- H3: S4-O stays below S3 (73.85) on ordinal. Expected; reported.
- H4: multi-target and single-target F1 of S4-O are not more than 2 points below C5-L of the
  same generator. Falsified if either falls further.

### Not concluded
Any RefCOCO effect (C5-O is not run there), or any claim about trained synthesizers.
### E19 amendment 1 (2026-11-17, after the dev control, before any test run)
C-E19 failed on dev: 137 of 150 DeepSeek-Coder-V2-Lite C5-O programs carry ">>>" and 13
parse. Cause: C5-O is a strict superset of C5-L, which already contains the multi-target
example placed before the "Examples:" heading that E17 amendment 4 identified as the
cause of the marker. The two new examples, placed inside the Examples section, are not
the cause, but the design inherited it.
Decision, to avoid a further prompt variant: (a) Qwen2.5-Coder-7B is the primary
generator for H1, H2 and H4; its control is the original one (at least 99 percent parse,
no marker). (b) DeepSeek is reported with the E17 strip rule (scripts/e17_strip_doctest.py)
applied to both C5-L and C5-O, labelled post hoc; its control is at least 99 percent parse
after stripping. No test run has been made.

### E19 amendment 2 (2026-11-17, after the dev design check, before any test result)
Dev design check (not reported as a result): Qwen and DeepSeek (stripped) C5-O, 50 dev samples
per category: ordinal one-clause F1 70.00 (n=30), two-clause 10.00 (n=20) for both. All 20
two-clause programs build row or column groups; failures seen in three programs were swapped
ordinal binding, sort direction inconsistent with the bottom-left origin, and a wrong grouping
criterion. The prompt is frozen unchanged (tag e19-frozen).

Error taxonomy, registered before test results, applied to failed two-clause test programs
(F1 = 0): a seeded random sample of 40 per generator (seed 4; all if fewer than 40). Each
program is assigned the first applicable code, in this order:
  E  runtime error (the executor's error field is set)
  N  no grouping: no rows or columns are built
  A  wrong axis: groups rows when the template names columns, or the reverse
  G  wrong grouping criterion: compares edges or uses a gap test that cannot separate lines
  D  wrong direction: sort order inconsistent with the template direction under the
     bottom-left origin (larger vertical_center is higher)
  B  wrong binding: an ordinal is applied to the wrong clause, or an index is off by one
  P  logic correct as read; the failure lies in the detections (missing or extra objects)
Coding is done by reading the program against its template, by the student, with the
records not consulted except for the error field. Counts per code are reported per generator.
Note (added at commit, 2026-11-17): this amendment was saved at 12:37:43 IST (file modification
time) and committed only after the test results (commit 6d28077). Execution jobs 33614 and 33615
ended at <END>; the first test score file was written at 18:33:10. Git does not record the order;
the file time and the job end times are the evidence.
### E19 amendment 3 (2026-11-17, after test results, after 12 of 40 Qwen programs were coded)
First-applicable coding hides co-occurring errors. In the first 12 Qwen programs, 7 of the 8
column templates whose two ordinals differ apply them to the wrong clauses (B), and 6 of 8 sort
within the column against the template direction (D), but carry E or G as primary code. The
primary code and its order are unchanged. In addition, the note field lists every other
applicable code as also:<codes>, for all 80 programs, including those already coded. Counts of
secondary codes are reported as post hoc.
### E19 amendment 4 (2026-11-17, after test results, during coding)
Deviation from amendment 2: the codes were proposed by an AI assistant reading each program
against its template and the error field, and were checked and confirmed by the student. No
independent second coding was done; agreement is not reported. The sample is dominated by one
noun (Qwen: peach 32 of 40, car 4, mango 2, person 2), so the 40 programs are not 40
independent images; the number of distinct images is reported with the counts.
Correction to amendment 4 (2026-11-17, after counting): each sample comes from 40 distinct
images (results/e17/s2_b0_all/test_manifest.jsonl), so the statement that the 40 programs
are not 40 independent images is withdrawn. Distinct program texts: Qwen 33, DeepSeek 31.
Noun composition, DeepSeek: peach 33, mango 3, car 2, drinks 1, person 1.
### E6 amendment 2 (2026-11-17, before any run): OpenRef arm and order of work

The RefCOCO design above is kept unchanged, with H1 to H3. A second arm is added on OpenRef
(E17 manifests). The E19 taxonomy attributed no failed two-clause program to the detections
(P = 0 of 80); that claim can be tested behaviourally only by changing the perception module
under the same programs.

Perception module (both arms, D35). find(x) and exists(x) are answered by
Qwen3-VL-8B-Instruct with the S1 prompt, checkpoint, dtype, greedy decoding, token limit and
box parser (scripts/openref_qwen3vl.py, tag e17-s1-frozen), the find() argument x in place of
the full expression. Boxes are scaled by the size of the image passed to find() (a crop for
nested calls), clipped to it, boxes under one pixel dropped, and returned in the model's
output order. SigLIP 2 and Depth Anything are unchanged from the modern stack. Each
(image, argument) answer is generated once and cached on disk, so every condition sees
identical detections.

OpenRef conditions:
  P-L     Qwen2.5-Coder-7B C5-L test programs (E17), archived, re-executed with VLM find.
  P-O     Qwen2.5-Coder-7B C5-O test programs (E19), archived, re-executed with VLM find.
  S3-vlm  the E17 fixed rule (alpha and NMS as frozen in results/e17/selection.json) on
          VLM find(template noun); perception control.
  DeepSeek C5-L and C5-O, stripped: post hoc, labelled.

Calibration on OpenRef dev, 50 per category, before any test run, reported whatever it shows:
boxes per call; share of calls returning one box; parse failures and token-limit hits; recall
of ground-truth boxes at IoU 0.5 by find(template noun) on ordinal, against SAM 3 at tau 0.4
on the same samples; on single, how often the first returned box matches the target when any
box does. Stop rule as registered above: if most calls return one box, this arm stops at
calibration.

Hypotheses, OpenRef test, F1 at IoU 0.5, paired bootstrap over samples, 10,000 draws, seed 4:
  H4 (control) S3-vlm two-clause ordinal F1 is at least 60. If H4 fails, H5 and H6 are not
               interpreted.
  H5 P-L and P-O two-clause ordinal F1 are each below 10 under VLM find.
  H6 For P-L and P-O, two-clause F1 under VLM find minus under SAM 3 has a point estimate
     within -5 to +5 and a 95 percent interval within -10 to +10.
  One-clause, multi and single: no direction predicted; reported with intervals.

Order of work: OpenRef calibration, OpenRef test, then the RefCOCO calibration on 100 RefCOCO
testA samples as registered above, then its two cells.
### E6 amendment 3 (2026-11-17, before any vlm output exists): controls

C-E6 (wrapper). On the dev samples of the S1 smoke run (results/e17/s1_qwen3vl,
dev_lim20, the first 20 per category, a subset of the calibration's first 50),
find(full expression) through the vlm stack returns the same boxes as S1 (same count,
every coordinate within 1 px after clipping S1 to the image) on at least 80 percent of
samples, and its mean F1 differs from S1 by at most 2 points in every category. Same
prompt, pixels and greedy decoding; the 80 percent allows for the run-to-run variation
measured in D28.
C-mod (modern path). The first 100 archived Qwen2.5-Coder-7B C5-L test programs,
re-executed on the modern stack after the D35 patch, reproduce the archived post-D34
outputs (kind, boxes, error) on every sample; programs that select from a set() of
patches are listed separately (E18).
A failure of either stops E6 until it is explained.
## E20 pre-registration (2026-11-17) - why a program loses to its own detector

Question. Programs trail their own detector on every cell (E14, E18). The static evidence
(find() argument richness, Phase 2A) suggests a mechanism; E20 traces it behaviourally.

Population. Modern stack after D34, C5-DeepSeek-Coder-V2-Lite, RefCOCO testA
(results/e18_e7/records): every sample with program IoU < 0.5 and corrected-B0 IoU >= 0.5 (E14).

Trace. Each program is re-executed on the modern stack with every module call recorded: find()
arguments and candidates (IoU to the ground truth for calls on the full image), attribute and
depth calls with their answers, and the final box. Control: the final box equals the archived
post-D34 prediction; samples where it does not are reported and excluded from the codes.

Automatic codes, whole population, first applicable:
  X  error or non-patch return
  F  the whole image is returned
  W  the referent (IoU >= 0.5) is in no full-image find() candidate list, or the program makes
     no full-image find() call
  R  the referent was among the candidates (needs reading)
Manual codes, 20 samples drawn with seed 4 from the whole population, first applicable: X, F, W
as above; V an attribute call (verify_property, best_text_match, best_image_match) removed or
out-ranked the referent; S a spatial or depth ordering, or an index, selected another
candidate; O other, described. Codes are proposed by an AI assistant from the trace and
confirmed by the student (as in E19 amendment 4); images are not inspected, so annotation
ambiguity is not coded.

Prediction, recorded before any trace exists: W is the largest automatic code, because the
program's find() argument is shorter than the expression B0 receives; among R samples, S
exceeds V.
## 2026-11-17 - E20: why programs lose to their detector; the whole-image fallback (job 33621)

Trace of every C5-DeepSeek loss to the corrected baseline on modern RefCOCO testA (program IoU
< 0.5, B0 IoU >= 0.5): 1,264 samples, control 0 mismatches against the archived post-D34
predictions. Automatic codes: F whole image returned 601 (47.55 percent), R referent among the
candidates 590 (46.68), W referent in no candidate list 43 (3.40), X error 30 (2.37). The
registered prediction (W largest) is falsified. Of the 601 F samples, 580 follow a full-image
find() that returned nothing at threshold 0.3; the program's prompt-taught fallback
(return image_patch) then returns the whole image. Manual codes for the first 3 of 20: S, S, S.

Post hoc counterfactual (scripts/e20_fallback_counterfactual.py, results/e20/
fallback_counterfactual.json): replacing each whole-image prediction with the corrected B0
prediction raises every modern program cell, +3.7 to +15.6 points. C5-DeepSeek: RefCOCO 54.98 to
65.23 (B0 69.70, gap -4.47), RefCOCO+ 49.53 to 60.32 (B0 58.35, +1.97, +0.96 to +2.99), RefCOCOg
56.08 to 65.94 (B0 71.12, -5.18). About 70 percent of the C5-DeepSeek RefCOCO gap to the
detector is this fallback. Found on test, so it is registered as E21 and tested on val.

E14 removed the same artefact from the baseline ("the whole image is an artefact of the harness,
not a property of the baseline") but not from the programs.

Correction of scope (entry of 2026-11-02, E15): E15's nine features included "the recorded
return kind is a patch", which does not distinguish a whole-image patch. The E15 result holds
for its features; the wording "any statically decidable property of the program, the query or
the execution outcome" in that entry is too broad and is withdrawn.

Single-request generation latency (batch 1, C5 prompt, 60 OpenRef test queries, first 5
excluded): Qwen2.5-Coder-7B mean 1.41 s (median 1.37, p90 1.38), 15.2 GB; DeepSeek-Coder-V2-Lite
mean 2.08 s (median 1.98, p90 2.65), 30.7 GB (jobs 33622, 33623).
## E22 pre-registration (2026-11-17) - a PropTest-style baseline on the E21 val programs

Baseline. PropTest (Koo et al., Findings of EMNLP 2024): an LLM writes a property test for the
query; if the program or its test fails, the query goes to a fallback detector. Reimplemented
here, labelled as such (D36): the test generator is DeepSeek-Coder-V2-Lite (the program
generator), with the PropTest instruction "Only answer with a function starting with def
execute_test" and 10 in-context examples written by us before reading any val query (the
paper's examples are not published); tests may call exists, verify_property and
best_text_match on the returned patch (no simple_query in this stack, D10); the fallback is the
corrected B0 (E14), the analogue of the paper's GLIP fallback.

Data. The fresh C5-DeepSeek programs and modern-stack executions of E21, RefCOCO val and
RefCOCO+ val. The test runs on the patch the program returned, rebuilt from its box. A program
error or non-patch return, or a test that fails (syntax, runtime, assertion, 60 s timeout),
sends the sample to B0.

Conditions: program; program + PropTest; program + E21 rule; program + both; B0.
Statistics: ref_id cluster bootstrap, 10,000 draws, seed 4.

H1. PropTest raises program accuracy on both splits; interval excludes zero.
H2. Most whole-image returns pass their property test (more than 50 percent), because a whole
    image contains the queried object; this is the mechanism behind H3.
H3. The E21 rule recovers more than PropTest on both splits; the paired difference
    (rule minus PropTest) has an interval excluding zero.
Smoke run on 20 RefCOCO testA samples only; val is not read before the full run.

## E21 pre-registration (2026-11-17) - the whole-image fallback, tested on unseen splits

Note added 2026-11-18. This text was written on 2026-11-17 and meant to be committed with the
E21 jobs; it did not reach this file. It is added unchanged on 2026-11-18, after the RefCOCO+
val result had been seen. Evidence that the rule and hypotheses were fixed before any val
execution: commit 24936b6 (2026-11-17, before the execution job 33643 started at 05:51 on
2026-11-18) contains scripts/e21_analyze.py with this rule and H1 to H3 in code, and
configs/e21_cells.txt.

Origin, stated plainly. E20 found that 47.55 percent of C5-DeepSeek's losses to the corrected
baseline on RefCOCO testA return the whole image, 580 of 601 after a full-image find() at
threshold 0.3 returned nothing. A post hoc counterfactual on test (results/e20/
fallback_counterfactual.json) replaced each whole-image prediction with the corrected B0
prediction and raised every modern program cell, by +3.7 to +15.6 points. Because the rule was
found on test, it is tested here on splits no program has been generated for.

Rule, fixed now. A program prediction equal to the whole image (every coordinate within 1 px)
is replaced by the corrected B0 prediction for the same sample (E14: the detector's top
detection for the full expression, unconditionally). Nothing else changes. The rule is
decidable at run time without the answer and costs one detector call.

Data. RefCOCO val (10,834) and RefCOCO+ val (10,758). Programs: DeepSeek-Coder-V2-Lite, C5
prompt (api_depth_desc.prompt), greedy, 320 new tokens, batch 2, generated fresh. Execution:
modern stack after D34, SAM 3 at 0.3 (D33), as for the test cells. B0: E14 val records.
Statistics: ref_id cluster bootstrap, 10,000 draws, seed 4.

H1. The rule raises program accuracy on both splits; interval excludes zero.
H2. On RefCOCO+ val the routed program is above corrected B0; interval excludes zero
    (test: +1.97, +0.96 to +2.99).
H3. On RefCOCO val the routed program stays below corrected B0; interval excludes zero
    (test: -4.47).
Reported whatever the outcome; no other rule, threshold or cell is tried on val.

## E23 - PropTest-style check and whole-image rule on testA, on the samples of E9, E14 and E20 (registered 2026-11-18, before any E23 job)

Purpose. (a) Complete the roadmap Section 18 comparison on one sample set: Qwen3-VL-8B end to end
(E9), corrected B0 (E14), C5-DeepSeek programs (E18), the whole-image rule (E20, E21) and the
PropTest-style check (E22 design). (b) Replicate E22 on a second pair of splits.

Design. Identical to E22 (D36): prompts/proptest_refcoco.prompt, DeepSeek-Coder-V2-Lite-Instruct,
greedy, batch 2, max_new_tokens 192, written by scripts/proptest_gen.py to
results/e22/tests_<version>_testA.jsonl. Tests run on the archived E18 modern C5-DeepSeek programs,
the post-D34 runs named as post_run in results/e18_e7/c5_ds_refcoco_compare.json and
c5_ds_refcocop_compare.json; the records are copied to results/e23/records with SHA-256 before any
analysis. Fallback to corrected B0 (E14 modern testA) on program failure, missing test, test error
or failed assert; non-numeric bounds are errors (D37). Whole-image rule exactly as E21 (returned
box equals the whole image within 1 px). Conditions on the same samples: program; PropTest; rule;
both; B0. Splits: RefCOCO testA (5,657), RefCOCO+ testA (5,726). Intervals: 95 percent ref_id
cluster bootstrap, 10,000 draws, seed 4.

Control C-E23. Before any hypothesis is evaluated: program accuracy recomputed from the copied
records equals acc_post in the E18 compare files; B0 equals corrected_b0_acc_iou50 in the E14
modern testA summaries; rule accuracy equals acc_counterfactual for c5_ds in
results/e20/fallback_counterfactual.json; all within 0.01. If any control fails, H1 to H4 are not
evaluated and the failure is reported.

Hypotheses.
H1. PropTest - program > 0 on both splits; interval excludes zero (replication of E22 H1).
H2. On RefCOCO testA, rule - PropTest < 0; interval excludes zero (E22 gave -4.55 on val).
H3. On RefCOCO+ testA, both - B0 > 0; interval excludes zero (E22 gave +1.44 on val, descriptive).
H4. On RefCOCO testA, both - B0 < 0; interval excludes zero (E22 gave -1.45 on val).

Limitation stated in advance. The whole-image rule was found on these test splits (E20), so H3
and H4 are not independent confirmations of the rule; the PropTest component and the combination
have not been evaluated on these splits. RefCOCO and RefCOCO+ testB, never used (D23), would be
the independent test.

Stop rule. If no test is extracted for more than 5 percent of samples on a split, H1 to H4 are
not evaluated on that split and the extraction failure is reported.

Pre-specified, descriptive. PropTest - B0; share of whole-image returns that pass their test;
share of samples routed to B0 by each check. The Section 18 comparison table reports E9
Qwen3-VL-8B accuracy on the same samples beside these conditions, without a registered test.

### E19 amendment 5 (2026-11-19, before any second coding)
Inter-coder agreement. The 80 coded programs are re-coded by a second coder from a blind package
(scripts/e19_second_coder_sheet.py: items pooled across both generators, shuffled with seed 19,
generator hidden, no recorded code shown; the package script never reads the *_codes.tsv files).
Only primary codes are compared. Reported: raw agreement and Cohen's kappa, overall and per
generator, with a 95 percent bootstrap interval over items (10,000 draws, seed 4), the confusion
matrix, and both coders' counts (scripts/e19_agreement.py). The recorded codes are not changed by
the second coding; disagreements are reported, not adjudicated. Independence: the student confirmed
the recorded codes (amendment 4), so a coder who has not seen them is preferred. Who coded, and
whether that person had seen the recorded codes, is stated with the result.

### E19 amendment 6 (2026-11-19, after the second coding, before agreement is computed)
Who coded. The second coding was done by the assistant that proposed the recorded codes
(amendment 4), working from the blind package only (reading.txt and definitions.txt). It did not
open results/e19/taxonomy/*_codes.tsv or key.json before the sheet was complete. Because the coder
is the same, the result is reported as intra-coder (test-retest) reliability, not as inter-coder
agreement, and it does not establish that the taxonomy is reproducible by an independent coder.
An independent second coder remains an open item. The analysis (scripts/e19_agreement.py) is
unchanged.

## E24 - Spec-Guard confirmed on untouched testB splits, with a component ablation and a second generator (registered 2026-11-19, before any E24 job)

Purpose. The whole-image rule was found on testA (E20). It and the PropTest-style check were then
tested on val (E21, E22) and testA (E23). The combination of the two was above the PropTest-style
check on all four of those splits, but that comparison was never registered, and the rule was
derived from testA. E24 tests the method claim once, on RefCOCO testB (5,095 expressions, 1,810
referents) and RefCOCO+ testB (4,889 expressions, 1,798 referents). No earlier experiment has used
either split (D23; lifted for E24 only, D38).

Method under test. Spec-Guard is the C5 program (DeepSeek-Coder-V2-Lite, prompts/
api_depth_desc.prompt), the whole-image rule (E21: returned box equal to the whole image within
1 px) and the PropTest-style test (E22 design, D36). A sample goes to corrected B0 when the program
fails, its test does not pass, or it returns the whole image. Nothing is tuned on testB: the
prompts, models, decoding, thresholds, test prompt and rule are those of E21 to E23.

Cells.
- c5_ds: the Spec-Guard programs.
- c1_ds: DeepSeek with prompts/api.prompt; the specification ablation.
- c5_q7: Qwen2.5-Coder-7B-Instruct with the C5 prompt; the replication with a second generator.

Pipeline.
- Generation: greedy, 320 new tokens, batch 2 for DeepSeek and 8 for Qwen
  (scripts/run_grid_gen_v4.sh, SPLIT=testB).
- Execution: modern stack after D34, SAM 3 at 0.3 (D33), scripts/run_e7.sh with
  configs/e24_cells.txt.
- Tests: DeepSeek, prompts/proptest_refcoco.prompt, greedy, 192 new tokens, batch 2
  (scripts/run_e22_gen.sh). There is one test per query, shared by all cells; each test is run on
  each cell's returned patch (scripts/run_e24_testexec.sh).
- B0: corrected B0, the SAM 3 top-1 detection for the full expression
  (scripts/e14_detector_pass.py --splits testB), after that script's control on the first 300
  RefCOCO testA samples.
- Archiving: programs and execution records are copied with SHA-256
  (scripts/e24_archive_records.py) before any analysis.

Conditions per cell, on the same samples: program; rule; PropTest; both. "Both" for c5_ds is
Spec-Guard. Statistics: 95 percent ref_id cluster bootstrap, 10,000 draws, seed 4. Analysis:
scripts/e24_analyze.py, committed with this registration.

Control C-E24. It runs before any hypothesis is evaluated; if any part fails, none is evaluated.
(a) The analysis core, applied to the E22 inputs, reproduces every accuracy in
    results/e22/e22_results.json within 0.01 and every interval exactly. This was checked on
    2026-11-19 before registration: all accuracies and intervals were reproduced.
(b) Every archived testB record file matches its MANIFEST SHA-256 and has the split's count.
(c) Records, test outcomes and B0 rows cover the same indices, and every index carries the same
    query in the records and the B0 rows.
(d) B0 accuracy recomputed by the analysis equals corrected_b0_acc_iou50 in the E14 testB
    summary, within 0.01.

Stop rule. A cell-split with no test for more than 5 percent of its samples is not evaluated.
Hypotheses that need it are not evaluated, and the failure is reported.

Primary hypotheses (c5_ds).
H1. Spec-Guard - PropTest > 0 on both splits; the interval excludes zero. (Descriptive so far:
    val +1.58 and +1.55, testA +2.17 and +2.32, from the archived tables.)
H2. Spec-Guard - program > 0 on both splits; the interval excludes zero.
H3. On RefCOCO+ testB, Spec-Guard - B0 > 0; the interval excludes zero.
H4. On RefCOCO testB, Spec-Guard - B0 < 0; the interval excludes zero. (Predicted from val and
    testA.)

Secondary hypotheses.
H5. Specification helps under the full guard: c5_ds both - c1_ds both > 0 on both splits.
H6. H1 holds for Qwen2.5-Coder-7B: c5_q7 both - c5_q7 PropTest > 0 on both splits.
H7 (selective prediction, called E26 in planning). On the samples Spec-Guard accepts (not routed
    to B0), program accuracy minus program accuracy on all samples > 0 on both splits.
H8 (selective prediction). On RefCOCO+ testB, on the samples Spec-Guard accepts, program - B0 > 0
    (paired). Basis: on the E23 testA records, computed on 2026-11-19 while preparing this
    registration and descriptive only, the accepted programs were above B0 on RefCOCO+ testA
    (75.56 against 69.87) and below it on RefCOCO testA (79.24 against 81.13). No hypothesis is
    made for RefCOCO.

Multiplicity. H1 to H4 are primary and are each judged at 95 percent; H5 to H8 are secondary. No
correction is applied; every hypothesis is reported, whatever the outcome.

Decision rule for Paper 1. If H1 holds on both splits, Paper 1 is proposed as diagnosis plus
method (roadmap Section 10). If H1 fails on either split, no advantage of Spec-Guard over the
PropTest-style check is claimed, and Paper 1 stays the diagnostic paper with a compositional
result (decisions.md, 2026-11-18). Either way, the decision is recorded in docs/decisions.md.

Not done. No other rule, threshold, prompt or cell is tried on testB. There is no smoke run on
testB; the pipeline is unchanged except for split support (D38). The execution logs print one
program accuracy per cell; no check or comparison is computed before scripts/e24_analyze.py runs.

Descriptive, pre-specified:
- every cell under every check;
- B0;
- routed shares;
- whole-image returns and their test pass share;
- the accepted share, with program and B0 accuracy on the accepted samples;
- the risk-coverage curve and its area for B0 ranked by detector score.

Estimated compute: about 19 GPU-hours.

### E24 result (2026-11-21)
Status: done. Jobs 33757 (B0), 33758 and 33817 (generation), 33768 and 33778 (tests), 33818 and 33822
(execution), 33836 and 33837 (test execution). Jobs 33779, 33783, 33793 and 33821 were cancelled by root
and rerun without change in content. Analysis output: results/e24/e24_results.json (tag e24-final).
Table: results/tables/phase2b_e24.md. Research log: 2026-11-21 entry on E24.
Control C-E24 passed in full; the stop rule was not triggered.
Primary hypotheses: H1, H2 and H4 hold; H3 is falsified (RefCOCO+ Spec-Guard - B0 +0.22, -0.60 to
+1.07).
Secondary hypotheses: H6 and H7 hold; H8 is falsified. H5 is reported as registered (False) but is
degenerate. DeepSeek C1 produced no correct program (accuracy 0.00, D19), so H5 compares Spec-Guard
with B0, and E24 gives no ablation of the specification.
Decision rule: H1 holds on both splits, so Paper 1 is proposed as diagnosis plus method
(docs/decisions.md, 2026-11-21).

## E25 - A grouping primitive for ordinal composition (registered 2026-11-21, before any E25 job)

Question. E19 showed that worked examples repair one-clause ordinal expressions but not two-clause
ones: two-clause F1 stays at 4.64 (Qwen2.5-Coder-7B) and 6.62 (DeepSeek-Coder-V2-Lite), against
73.85 on all ordinals for the E17 rule baseline S3 over the same detections. In the E19 taxonomy,
the failures are construction errors: no grouping (N), a wrong grouping criterion (G) or a sort
against the bottom-left origin (D). None is attributed to the detections (P = 0 of 80). E25 asks
whether moving that geometry into the API repairs composition. The program would keep only the
language part: which line, counted from which side, then which member, counted from which side.

Position in current work. Tool and skill libraries for visual programs are now induced or evolved
from experience:
- VADAR, CVPR 2025: agents write new API functions.
- Transductive Visual Programming, ICLR 2026: recurring program patterns become tools.
- EvoSpatial, arXiv 2610.16679: skills and tools are evolved with execution feedback.
- VSPS, arXiv 2603.15997: a trained synthesizer over a set-operation DSL; it documents no ordinal
  or line operator.
E25 asks a narrower, causal question with a registered comparison. Does adding one primitive,
chosen from a measured error taxonomy and nothing else, remove the failure on held-out data?

Intervention (one change, three parts, all fixed by this registration):
1. Primitives (src/specguard/api/grouping.py). order_from(patches, side) returns the patches
   ordered from "left", "right", "top" or "bottom". group_lines(patches, from_side) returns rows
   (from_side "top" or "bottom") or columns ("left" or "right"), numbered from that side. Both hide
   the bottom-left origin and merge near-duplicate detections. They implement S3's grouping with
   the settings chosen on dev in E17: alpha 0.3 and duplicate suppression at IoU 0.5
   (results/e17/selection.json). Nothing is tuned for E25.
2. Prompt C5-G (prompts/api_depth_desc_c5g.prompt, built by scripts/make_c5g_prompt.py from C5-O,
   sha256 prefix 99679822490b). The two C5-O ordinal examples are rewritten to call the
   primitives, with the same queries, objects and indices. The two functions are documented
   beside the depth functions; the group_lines docstring shows one column call. Nothing else
   changes; the build script asserts this.
3. Executor. scripts/openref_execute.py --primitives grouping adds the two names to the program
   namespace. The default is unchanged, so every archived run is unaffected.
Everything else is as in E19: generators, greedy decoding, 320 new tokens, batch, the modern stack
after D34, tau 0.40 and the 300 s timeout. Qwen is primary. DeepSeek is secondary, under the E17
strip rule (the E19 amendment 1 regime), because C5-O, and so C5-G, inherits the C5-L example
that makes DeepSeek emit doctest markers.

Data. OpenRef test, the E17 manifest (1,681 samples: ordinal 195, of which two-clause 151,
one-clause 41 and 3 unparsed; multi 983; single 503), run once on frozen code. Dev: 50 samples
per category, for the control only.

Comparisons, paired on the same samples (E17 metric: per-sample F1 at IoU 0.5; bootstrap over
samples, 10,000 draws, seed 4): C5-G against archived E19 C5-O (same generator), S1 (Qwen3-VL-8B
direct, E17) and S3 (E17).

Control C-E25. If any part fails for a generator, no hypothesis of that generator is evaluated.
(a) A reference program written only with the two primitives reproduces S3 exactly on every
    OpenRef dev ordinal sample (scripts/test_e25_grouping.py). Checked on 2026-11-21 before
    registration: 776 of 776 (one-clause 317, two-clause 459), plus 9 unit checks.
(b) The analysis reproduces E19 Qwen C5-O: ordinal 19.49, two-clause 4.64 (n 151), and C5-O
    minus S1 exactly as archived. Checked before registration on the archived files.
(c) Generation. On dev and on test, Qwen C5-G parses on at least 99 percent of samples with no
    marker. DeepSeek parses on at least 99 percent after stripping. The dev check
    (scripts/e25_dev_check.py) computes no F1. If it fails, the test run waits for an amendment.
(d) Execution. One record per manifest sample, tau 0.40, primitives "grouping", modern stack.

Primary hypotheses (Qwen):
H1. Two-clause ordinal F1, C5-G minus C5-O, above zero (lower bound above zero).
H2. Two-clause ordinal F1 of C5-G above 20, the E19 H1 threshold that C5-O failed.
H3. Ordinal F1 (n 195), C5-G minus S1, above zero (lower bound above zero). This would reverse
    the E17 and E19 result that programs trail Qwen3-VL-8B on ordinal queries.
H4. Multi and single F1, C5-G minus C5-O, not below -2 points (point estimate; the E19 H4 rule).

Expected, reported: H5. Ordinal F1 of C5-G below S3 (upper bound below zero).
Secondary: H6. H1 for DeepSeek under the strip rule.
Descriptive, pre-specified:
- one-clause F1;
- the share of two-clause programs that call group_lines;
- the share whose first group_lines side matches the template's first clause;
- execution errors;
- the share of the C5-O to S3 ordinal gap that C5-G closes.

Multiplicity. H1 to H4 are primary and are each judged at 95 percent. H5 and H6 are reported
whatever the outcome. No correction is applied.

What a result means. If H1 and H3 hold, the paper can claim that a diagnosis-derived primitive
repairs ordinal composition and that programs then beat a 2026 VLM on ordinal and multi-target
queries. If H1 holds and H3 does not, the repair is partial. If H1 fails, missing API vocabulary
is not the cause; the failure lies in binding language to the primitives. The taxonomy codes B and
A would then dominate, and that is reported as such.

Not done. No other primitive, prompt variant or setting is tried on test. RefCOCO is not run.
No retraining or fine-tuning.

Jobs. scripts/run_e25.sh runs generation and then execution, one job per generator. First on
dev, 50 per category, then the dev control. Then the freeze, tag e25-frozen. Then test, once.
Analysis: scripts/e25_analyze.py, committed with this registration. Estimated compute: about 3
GPU-hours.

### E25 result (2026-11-21)

Dev control passed (jobs 33847, 33848; results/e25/dev_check.txt; no F1 computed on dev). Code
unchanged between e25-registered (e5e08a0) and e25-frozen (ead1803). Test jobs 33849 (Qwen) and
33850 (DeepSeek), run once. Analysis scripts/e25_analyze.py, unchanged; output
results/e25/e25_results.json. Tables: results/tables/phase2b_e25.{md,tex} (scripts/make_e25_table.py).

Control C-E25 passed in every part for both generators: (a) 776 of 776 dev ordinal samples equal
S3; (b) E19 reproduced (ordinal 19.49, two-clause 4.64, C5-O minus S1 as archived); (c) Qwen parses
1,680 of 1,681 with no marker, DeepSeek 1,679 of 1,681 after stripping; (d) 1,681 records each,
tau 0.40, primitives grouping, modern stack.

Qwen2.5-Coder-7B, C5-G against C5-O: two-clause 69.54 against 4.64, +64.90 (56.95, 72.85); ordinal
71.28 against 19.49. Against S1 (Qwen3-VL-8B) on ordinal: +44.62 (35.90, 53.33). Against S3:
-2.56 (-7.18, +2.05). Multi -1.01 (-2.20, +0.16); single +2.19 (0.91, 3.57). Gap closed 0.95.
DeepSeek-Coder-V2-Lite (stripped): two-clause 38.48 against 6.62, +31.85 (23.85, 40.02); ordinal
45.18; against S3 -28.67; single -2.43 (-3.61, -1.40). Gap closed 0.48.
Execution errors 46 and 53 (C5-O: 93 and 50).

H1 holds. H2 holds. H3 holds. H4 holds. H5 is falsified: Qwen C5-G is not distinguishable from the
rule S3. H6 holds.

Descriptives as registered. group_lines is called in 150 of 151 (Qwen) and 151 of 151 (DeepSeek)
two-clause programs. The first group_lines side matches the query's first clause in 27 of 150
(Qwen) and 151 of 151 (DeepSeek). The Qwen figure reflects a transposed decomposition on column
templates (rows first, then the column index), analysed under D39.

D39 (post hoc, descriptive; scripts/e25_stratify.py, results/e25/d39_stratification.json). On the
104 two-clause samples where the literal and transposed readings select the same SAM 3 box, Qwen
C5-G scores 89.42 against 92.31 for S3; on the 25 where they differ, 36.00 against 48.00. Row
templates are hard for every system (Qwen 35.71, S3 35.71). DeepSeek groups along the named side
but binds the ordinal indices to the wrong clause in 119 of 123 column programs.

Reading. One primitive, chosen from the registered E19 taxonomy, repairs most of two-clause
composition and places programs 44.62 points above Qwen3-VL-8B on ordinal queries without loss on
multi-target. The program equals the rule on regular grids and stays below it on irregular ones;
binding of ordinals to clauses remains the failure for DeepSeek.

## E27 - Robustness to phrasing: programs with the grouping primitive against the rule, a normaliser and a VLM (registered 2026-11-21, before any E27 job)

Question. E25 showed that C5-G programs equal the fixed rule S3 on OpenRef ordinals (71.28 against
73.85; on the 192 parsable samples 71.35 against 75.00). S3 reads only the template grammar of
OpenRef ("from left {fifth} column from top {first} peach"), whose expressions are generated from
a property dictionary [OpenRef, arXiv 2605.25706]; that paper reports no result on other
phrasings. Khandelwal et al. (EMNLP 2023) traced the gains of visual programs to structure rather
than synthesis. E27 asks whether the program, which receives the same structure as primitives,
keeps its accuracy when the same meaning is phrased differently, where a fixed rule cannot read
it, and how it compares with the obvious alternative: an LLM that rewrites the phrasing into the
template, followed by the rule.

Data. The 192 OpenRef test ordinal samples the E17 parser reads (3 excluded, as in E17), each as
its template P0 and four paraphrases P1 to P4 produced by a fixed grammar (scripts/e27_paraphrase.py;
manifest eval/sample_ids/openref_e27_test.jsonl, 960 rows, SHA-256 prefix b3f8bf3e15d8):
  P1 "the first peach from the top in the fifth column from the left"
  P2 "in the fifth column from the left, the first peach from the top"
  P3 "the 1st peach counting from the top, in the 5th column counting from the left"
  P4 "the topmost peach of the fifth column from the left" (superlative where the index is 1)
One-clause samples have the matching one-clause forms. No language model writes paraphrases, so
the ground truth is the original one. Dev: 40 dev samples x P0 to P4 (200 rows), control only.

Systems, all frozen before this registration except the normaliser prompt, which is new:
- C5-G Qwen2.5-Coder-7B (primary) and DeepSeek-Coder-V2-Lite under the strip rule: E25 prompt,
  primitives, executor, decoding and tau, unchanged.
- S1 Qwen3-VL-8B direct, E17 prompt and parser, unchanged.
- S3, the E17 rule and parser, unchanged; it returns nothing for a phrasing it cannot read.
- S3-N, a new baseline: Qwen2.5-Coder-7B rewrites each expression into the template
  (prompts/e27_normalise.prompt: the format and three examples whose phrasing differs from P1 to P4
  and whose nouns do not occur in OpenRef ordinals; greedy, 48 tokens), then S3 reads the result.
  The normaliser is told the target format; the program is not told about paraphrases. This
  favours the baseline.
Detections: S3 and S3-N use the archived SAM 3 noun candidates of the original sample (E17); a
normalised line whose noun differs from the template noun is scored empty and counted.

Code changes, no effect on any archived run: scripts/openref_codegen.py, openref_execute.py and
openref_qwen3vl.py accept --manifest (default unchanged); new scripts e27_paraphrase.py,
e27_normalise.py, e27_rule.py, e27_dev_check.py, e27_analyze.py, run_e27.sh.

Unit and statistics. The original sample; its paraphrase F1 is the mean over P1 to P4. Per-sample
F1 at IoU 0.5 (E17 scorer). Paired bootstrap over the 192 samples, 10,000 draws, seed 4.

Control C-E27, before any hypothesis; a failed part stops the hypotheses that depend on it.
(a) The manifest regenerates identically and every paraphrase inverse-parses to its template.
    Checked before registration on all eligible samples: 775 dev and 192 test, 3,868 paraphrases.
(b) P0 reproduces earlier runs: S3 equals archived E17 S3 on every sample (checked before
    registration: 192 of 192, mean 75.00); C5-G Qwen and S1 within 3 F1 points of their archived
    E25 and E17 means on the same samples (bf16 generation is not bit-reproducible, D28).
(c) Generation: Qwen parses on at least 99 percent with no doctest marker; DeepSeek on at least
    99 percent after stripping; the normaliser answers every row. Checked on dev first
    (scripts/e27_dev_check.py, no F1); a dev failure stops the test run until an amendment.
(d) Execution: one record per row, tau 0.40, primitives grouping, the E27 manifest.

Hypotheses (Qwen primary):
H1. C5-G paraphrase F1 minus S3 paraphrase F1: lower bound above zero.
H2. C5-G keeps its accuracy: paraphrase F1 minus P0 F1 not below -10 points (point estimate).
H3. C5-G paraphrase F1 minus S1 paraphrase F1: lower bound above zero.
H4. Premise: S3 paraphrase F1 minus S3 P0 F1, upper bound below zero.
H5. Secondary: H1 for DeepSeek.
Reported with no direction predicted: C5-G minus S3-N on paraphrases (all, and two-clause), and
S3-N paraphrase minus P0. Descriptive: F1 per variant and system; one-clause and two-clause;
S3-N parse and noun status; two-clause programs calling group_lines, per variant; S1 paraphrase
minus P0.

What a result means. H1 and H4 together show that the rule's parity with the program on E25 is a
property of the template, not of the task. H2 and H3 show the program carries the primitive's
structure to unseen phrasings and stays above a 2026 VLM. If S3-N equals or beats C5-G, an LLM
normaliser plus a rule is the strongest system for ordinal queries; the program's advantage then
rests on generality across query types (multi-target and single-target, E17, E25), and the paper
says so. If H2 fails, the program's E25 gain depends on the template phrasing.

Not done. No change to the C5-G prompt, primitives or executor; no paraphrase examples in any
program prompt; no LLM-written paraphrases; no multi-target or single-target paraphrases; RefCOCO
not run.

Jobs. scripts/run_e27.sh <qwen7b|deepseek|s1|norm> <dev|test>, two at a time: dev first, then
scripts/e27_dev_check.py, the freeze tag e27-frozen, then test once per system, then
scripts/e27_rule.py s3 (offline) and scripts/e27_analyze.py. Estimated compute about 3 GPU-hours.

### E27 amendment 1 (2026-11-21, after the dev control, before the freeze and any test job; no F1 computed)

The dev control passed (jobs 33853 to 33856). The normaliser answered every dev row, but the E17
parser read only 26 of 40 P1 lines and 10 of 40 P3 lines. Every unreadable line inspected had the
correct sides, indices, units and noun in the paraphrase's own clause order, for example
"from top {third} peach from left {second} column" for "the third peach from the top in the second
column from the left". The template requires the row or column clause first. Scoring these as
failures would measure the normaliser's word order, not its reading of the expression, and would
weaken the baseline.

Change. scripts/e27_rule.py, mode s3n only: when the E17 parser cannot read a normalised line, a
line with exactly two "from <side> {<ordinal>}" clauses, one of them naming a row or column, is
rewritten with that clause first and parsed again by the unchanged E17 parser; such rows carry the
status "reordered" and are counted. Mode s3, the normaliser prompt, every program system and S1
are unchanged. The change can only help the baseline, so it is conservative for H1 to H5 and for
the undirected comparison with S3-N. The dev check is repeated with the amended reader (status
counts only) before the freeze.

### E27 result (2026-11-21)

Registered under e27-registered (24174fc); amendment 1 and the dev control committed before
e27-frozen; code for programs, S1 and the paraphrases unchanged between the two tags. Test jobs
33859 (C5-G Qwen, 30 min), 33860 (S1, 33 min), 33871 (C5-G DeepSeek, 53 min) and 33872 (normaliser,
1 min); S3 offline. Analysis scripts/e27_analyze.py, unchanged; output results/e27/e27_results.json;
tables results/tables/phase2b_e27.{md,tex} (scripts/make_e27_table.py).

Control C-E27 passed in every part. (a) Manifest regenerated identically. (b) S3 on P0 identical to
archived E17 S3 on 192 of 192 (75.00); C5-G Qwen P0 71.88 against 71.35 archived (E25); S1 P0 26.04
against 26.56 (E17). (c) Qwen parses 960 of 960 with no marker; DeepSeek 960 of 960 after
stripping (741 marked); the normaliser answered every row. (d) 960 execution records each, tau 0.40,
primitives grouping; execution errors 14 (Qwen) and 50 (DeepSeek).

F1, P0 / P1 / P2 / P3 / P4 / paraphrase mean (192 samples):
C5-G Qwen 71.88 / 66.15 / 46.88 / 44.79 / 58.85 / 54.17.
C5-G DeepSeek 43.47 / 38.54 / 38.72 / 42.71 / 46.88 / 41.71.
S1 Qwen3-VL-8B 26.04 / 45.83 / 45.83 / 29.17 / 46.88 / 41.93.
S3 75.00 / 0 / 0 / 0 / 0 / 0.
S3-N 75.00 / 75.00 / 74.48 / 74.48 / 72.40 / 74.09.
One-clause (41): C5-G Qwen 78.05 on P0 and on paraphrases. Two-clause (151): C5-G Qwen 70.20 to
47.68; S3-N 74.17 to 73.01; S1 21.19 to 34.27.

H1 holds: C5-G Qwen minus S3 on paraphrases +54.17 (48.70, 59.64).
H2 is falsified: C5-G Qwen paraphrase minus P0 -17.71 (-23.18, -12.37).
H3 holds: C5-G Qwen minus S1 on paraphrases +12.24 (5.73, 18.75).
H4 holds: S3 paraphrase minus P0 -75.00 (-81.25, -68.75).
H5 holds: C5-G DeepSeek minus S3 on paraphrases +41.71 (35.72, 48.09).
No direction predicted: C5-G Qwen minus S3-N on paraphrases -19.92 (-24.22, -15.76), on two-clause
paraphrases -25.33 (-30.46, -20.53); S3-N paraphrase minus P0 -0.91 (-2.47, +0.26). Descriptive:
S1 paraphrase minus P0 +15.89 (9.77, 22.14).
S3-N status: 12 of 768 paraphrase rows changed the noun (3 per variant) and were scored empty;
1 was unparsed; 257 were read after reordering (amendment 1).

Reading. The parity of C5-G with the rule in E25 is a property of the template: the rule reads no
paraphrase. The program keeps one-clause expressions intact and stays above the 2026 VLM on
paraphrases, but loses 22.5 points on two-clause paraphrases, most when the line clause comes first
(P2) or ordinals are digits (P3). The most robust system is S3-N, where the LLM fills a fixed
template that a decidable parser reads and a deterministic rule executes: it loses under one point.
For ordinal queries, constraining the LLM's output to a specified format is more robust than free
program generation. Qwen3-VL-8B gains 15.89 points when the template is replaced by natural
phrasing, so OpenRef's template understates the VLM on ordinals. S3-N covers only the ordinal
grammar; it cannot express multi-target or single-target queries.

## E28 - A decidable router between the specified-format path and the program (registered 2026-11-21, before any E28 job)

Question. E27 showed that on ordinal queries an LLM constrained to the E17 template, read by a
decidable parser and executed by the rule, is robust to phrasing (74.09 on paraphrases), while free
C5-G programs lose 17.71 points; the template path cannot express multi-target or single-target
queries, where programs lead the 2026 VLM (E17, E25). E28 asks whether one system that uses the
specified format where its output parses, and the program otherwise, keeps the best of both on all
of OpenRef. The route is decided from the normaliser's output alone: no label, category or answer
is used. E28 also removes the E27 caveat that S3 and S3-N used archived template-noun detections:
the template path here runs with live SAM 3 on the noun the normaliser wrote.

Position in 2026 work. Tool-using agents choose among tools by model judgement (VADAR, CVPR 2025;
Transductive Visual Programming, ICLR 2026; EvoSpatial, arXiv 2610.16679). OpenRef's own checker
(MCC, arXiv 2605.25706) post-processes VLM outputs. E28's route is a decidable check, the parse of a
specified format, in the Spec-Guard sense: it can be verified without the answer.

System (all parts frozen before this registration).
- Normaliser: scripts/e27_normalise.py with the frozen E27 prompt (prompts/e27_normalise.prompt),
  Qwen2.5-Coder-7B, greedy, 48 tokens, on every row.
- Route T: the line is read by the E17 parser, directly or with clauses in either order (E27
  amendment 1, scripts/e27_rule.read_normalised). Answer: a deterministic program written from
  the parsed template by scripts/e28_route.template_program (find(noun), group_lines, order_from;
  None where S3 selects nothing), executed by scripts/openref_execute.py with live SAM 3 at tau 0.40
  and the E25 primitives. No language model writes this program.
- Route P: otherwise. Answer: the frozen C5-G Qwen2.5-Coder-7B execution (E25 for template rows,
  E27 for paraphrase rows), reused unchanged.
DeepSeek is not part of E28.

Data. eval/sample_ids/openref_e28_test.jsonl (scripts/e28_manifest.py, SHA-256 prefix 12e5291abcbd):
the 1,681 OpenRef test samples in template phrasing (ordinal 195, multi 983, single 503) and the 768
E27 paraphrase rows (192 samples x P1 to P4). Dev: 310 rows (the 150 E25 dev rows and the 160 E27
dev paraphrase rows), control only.

Comparators on the same rows: C5-G Qwen alone; S1 Qwen3-VL-8B (E17 for template rows, E27 for
paraphrases); S3 (E17, template ordinals); S3-N (E27, offline, ordinals). Per-sample F1 at IoU 0.5;
paired bootstrap over samples (paraphrase F1 = mean over P1 to P4 of each sample), 10,000 draws,
seed 4.

Control C-E28, before any hypothesis; if any part fails, no hypothesis is evaluated.
(a) The manifest regenerates identically, and the template program equals S3 on every dev ordinal
    template with the archived detections (scripts/test_e28_template.py). Checked before
    registration: 776 of 776 (both empty on 143).
(b) Every reused file has the SHA-256 recorded when it was archived (results/e25/test_sha256.txt,
    results/e27/test_sha256.txt).
(c) The normaliser answered every row and every row has a route. Checked on dev first
    (scripts/e28_dev_check.py, no F1); a dev failure stops the test run until an amendment.
(d) Template execution: one record per route-T row, tau 0.40, primitives grouping, E28 manifest.
(e) The live template path reproduces S3: on template-phrased ordinal rows routed T whose parsed
    template equals the E17 template, F1 equals archived S3 on at least 95 percent of rows.

Hypotheses.
H1. Router minus C5-G on ordinal paraphrases: lower bound above zero.
H2. Router minus C5-G on multi-target and on single-target: not below -1 point each (point
    estimate); misrouting must not cost the program's strengths.
H3. Router minus S1 on ordinals, template (n 195) and paraphrase (n 192): both lower bounds above zero.
H4. Router minus S1 on multi-target: lower bound above zero.
H5. Router minus S1 on all 1,681 template rows: lower bound above zero.
Reported, no direction predicted: router minus S3-N on ordinal paraphrases (live against archived
detections); router minus S1 on single-target; router minus C5-G on template ordinals.
Descriptive: route-T share per category and variant; number and F1 of multi-target and
single-target rows routed T.

What a result means. If H1 to H5 hold, the paper's system is one decidable rule: a specified format
where the LLM's output satisfies it, a guarded program where it does not; it beats the 2026 VLM on
ordinal, multi-target and overall OpenRef F1 and is robust to phrasing. If H2 fails, the
normaliser routes non-ordinal queries into the template and the route needs a stricter check. If
single-target stays below S1, the paper states that the VLM remains best for single referents.

Not done. No change to any prompt, primitive, parser, executor or program; no DeepSeek; no
RefCOCO; no retraining.

Jobs. scripts/run_e28.sh dev, then scripts/e28_dev_check.py, the freeze tag e28-frozen, then
scripts/run_e28.sh test once, then scripts/e28_analyze.py. Estimated compute under 1 GPU-hour.

### E28 amendment 1 (2026-11-21, after the dev control, before the freeze and any test job; no F1 computed)

The dev control passed (job 33884), but the route-T share showed a design fault: the normaliser,
asked to write every expression in template form, wrote "from left {first} <noun>" for 29 of 50
multi-target and 26 of 50 single-target dev expressions that state no ordinal ("black car" ->
"from left {first} black car"). Such rows would be answered by a template program instead of the
program, which the registration anticipated under H2 ("the route needs a stricter check").

Change. Route T now also requires a decidable query-preservation check
(scripts/e28_route.preserved): every clause of the parsed template must be stated in the original
expression, namely its side word, its index (an ordinal word, misspelling or number read by the E17
ordinal_value, or, for index 1, a superlative such as "leftmost" or "top row"), and for a line
clause its unit word. The check uses the expression and the normaliser's line only; no label or
answer. Checked before the freeze on the archived E27 normaliser outputs (E27 rows are already
analysed): it keeps every one of the 200 dev lines, and of the 959 parsed test lines it rejects 9,
each of which states a different unit or index than the expression (for example "the third peach
from the top of the third column from the left" -> "from left {third} column from top {first}
peach"); those rows go to the program. Synthetic checks: "black car", "the man on the left" ->
rejected; "leftmost person", P0 templates with misspellings ("{nineth}") -> kept.

The amended router is primary for H1 to H5. The router as registered is scored on the same rows
from the same run (template programs are written for every row routed T as registered, a
superset) and reported with the same comparisons. Added descriptives: mean latency per row and an
oracle bound (upper bound, never an accuracy). No prompt, parser, primitive, executor or program
changes; the dev check is repeated with the amended routes before the freeze.

### E28 result (2026-11-21)

Registered under e28-registered (265c8c7); amendment 1 and the dev control committed before
e28-frozen (8640e05). Test job 33887 (32 min): 2,449 rows normalised, 1,787 template programs (every
row routed T as registered) executed with live SAM 3, 0 failed. Analysis scripts/e28_analyze.py,
unchanged; output results/e28/e28_results.json (stdout results/e28/analyze_stdout.txt); tables
results/tables/phase2b_e28.{md,tex} (scripts/make_e28_table.py).

Control C-E28 passed in every part: (a) manifest regenerated, template program equals S3 on 776 dev
templates; (b) reused C5-G, S1 and S3-N files match their archived SHA-256; (c) every row
normalised and routed; (d) one template execution per row routed T as registered (1,787; 952 routed
T after amendment 1); (e) the live template path equals archived S3 on 192 of 192 matching template
ordinals.

F1, router (amended) / C5-G Qwen / S1 Qwen3-VL-8B: ordinal template 74.87 / 71.28 / 26.67;
ordinal paraphrase 74.61 / 54.17 / 41.93; multi 58.30 / 58.40 / 38.22; single 69.11 / 69.11 / 74.49;
all 1,681 template rows 63.45 / 63.10 / 47.73. S3 ordinal template 73.85; S3-N paraphrase 74.09.
Router as registered: ordinal 75.38, paraphrase 74.74, multi 34.16, single 60.83, all 46.92.

H1 holds: router minus C5-G on ordinal paraphrases +20.44 (16.41, 24.61).
H2 holds: router minus C5-G on multi -0.10, on single 0.00.
H3 holds: router minus S1 on ordinals, template +48.21 (39.49, 56.41), paraphrase +32.68 (25.00, 40.23).
H4 holds: router minus S1 on multi +20.07 (17.68, 22.48).
H5 holds: router minus S1 on all template rows +15.72 (13.48, 17.93).
No direction predicted: router minus S3-N on paraphrases +0.52 (-0.26, +1.82); router minus S1 on
single -5.38 (-9.48, -1.20); router minus C5-G on template ordinals +3.59 (-1.03, +8.21).
As registered: minus C5-G on multi -24.24 (-26.30, -22.22), on single -8.28 (-11.12, -5.48);
minus S1 on all template rows -0.81 (-3.24, +1.63).

Descriptive. Route T after amendment 1: ordinal template 192 of 195; multi 2 of 983; single 0 of
503; paraphrases P1 186, P2 192, P3 192, P4 188 of 192 (as registered: multi 562 of 983, single 263
of 503). The 2 misrouted multi rows score 0.00 against 50.00 for the program. Oracle upper bound
(not an accuracy): all template rows 65.12, ordinal paraphrases 75.91. Mean latency per row
(archived timings, different jobs on a shared GPU): normaliser 0.132 s, template execution 0.870 s,
C5-G generation 1.232 s and execution 0.826 s, S1 2.493 s.

Reading. One decidable router, a specified format where the LLM's output states it and a guarded
program otherwise, keeps every strength found so far: the rule's accuracy on ordinals with
robustness to phrasing, and the program's accuracy on multi-target and single-target. It is 15.72
points above Qwen3-VL-8B on all OpenRef test rows and within 1.7 points of the oracle bound. The
query-preservation check of amendment 1 is necessary: without it the router loses 24.24 points on
multi-target and only equals the VLM overall. Qwen3-VL-8B remains best on single-target queries.

## E29 - The E28 router with a second program generator (registered 2026-11-21, before the analysis is run)

Question. E28 used one program generator (Qwen2.5-Coder-7B) on route P. Does the router's result
depend on that generator? E29 answers route-P rows with the frozen C5-G DeepSeek-Coder-V2-Lite
executions instead, keeping the E28 routes and template executions unchanged.

Design. Offline; no new run and no GPU. Inputs, all archived and hashed before this registration:
E28 test routes (amended, 952 rows routed T) and template executions; C5-G DeepSeek executions
(E25 for template rows, E27 for paraphrase rows, strip rule); S1 (E17, E27). The marginal F1 of
each input is known from E25, E27 and E28; E29 computes the combination and its paired intervals,
which have not been computed. Analysis scripts/e29_analyze.py, committed with this registration and
not run before the commit. Paired bootstrap over samples, 10,000 draws, seed 4.

Control C-E29. (a) Every input matches its archived SHA-256. (b) The routes are the E28 test routes
with 952 rows routed T. (c) Recomputing the E28 Qwen router from the same files gives 63.45 on all
template rows and 74.61 on ordinal paraphrases (to 0.01).

Hypotheses (DeepSeek router).
H1. Minus C5-G DeepSeek on ordinal paraphrases: lower bound above zero.
H2. Minus C5-G DeepSeek on multi-target and on single-target: not below -1 point each.
H3. Minus Qwen3-VL-8B on all 1,681 template rows: lower bound above zero.
H4. Minus Qwen3-VL-8B on multi-target: lower bound above zero.
Reported, no direction predicted: DeepSeek router minus Qwen router on all template rows and on
ordinal paraphrases.

What a result means. If H1 to H4 hold, the router's advantage does not depend on one generator.
If H3 fails, the overall gain over the VLM depends on the stronger program writer.

### E29 result (2026-11-21)

Registered at a872d10 (tag e29-registered); scripts/e29_analyze.py run once after the commit;
output results/e29/e29_results.json, stdout results/e29/e29_stdout.txt. Control C-E29 passed: input
hashes match; routes are the E28 test routes (952 routed T); the E28 Qwen router is reproduced
(63.45, 74.61).

F1, DeepSeek router / C5-G DeepSeek / Qwen router: ordinal template 74.36 / 45.18 / 74.87;
ordinal paraphrase 74.35 / 41.71 / 74.61; multi 60.30 / 60.37 / 58.30; single 66.24 / 66.24 / 69.11;
all 1,681 template rows 63.71 / 60.36 / 63.45 (Qwen3-VL-8B 47.73).
H1 holds: minus C5-G DeepSeek on ordinal paraphrases +32.64 (26.82, 38.54).
H2 holds: minus C5-G DeepSeek on multi -0.07, on single 0.00.
H3 holds: minus Qwen3-VL-8B on all template rows +15.97 (13.72, 18.26).
H4 holds: minus Qwen3-VL-8B on multi +22.07 (19.69, 24.51).
No direction: DeepSeek router minus Qwen router, all template rows +0.25 (-1.14, +1.61); ordinal
paraphrases -0.26 (-0.78, +0.26).

Reading. The router's result does not depend on the program writer. DeepSeek alone is 26 points
below Qwen on ordinals (45.18 against 71.28) because it binds ordinals to the wrong clause (D39);
inside the router the specified-format path answers those queries, and the two routers are not
distinguishable overall. The generator then matters only where the program path is used
(multi-target, where DeepSeek is higher, and single-target, where Qwen is higher).

## E30 and E31 - The registered systems on two 2026 comparison benchmarks (registered 2026-11-22, before any E30 or E31 job)

**Why.** The 2026 literature check (Table M4 of the progress report; docs/literature_watch.md) found
two benchmarks on which 2026 systems report numbers and on which this project can be scored on the
same samples with the same metric: gRefCOCO (GREC: zero, one or several targets), used by VGE
(arXiv 2611.22625, November 2026), and Ref-Adv-s (ICLR 2026: hard distractors and negation), used by
the Ref-Adv authors and by VIRO. Neither benchmark was used before; no system is tuned on them. D40.

**Systems (frozen, run through deploy/pipeline.py, the D1 code checked against the archived runs).**
E30: the E28 router as registered (Qwen2.5-Coder-7B normaliser, decidable route, template or C5-G
program, SAM 3 at 0.40, no fallback) and Qwen3-VL-8B with the frozen E17 S1 prompt (any number of
boxes, possibly none). E31: the E24 Spec-Guard as registered (C5 DeepSeek-Coder-V2-Lite program at SAM
3 0.30, whole-image rule, PropTest-style test, fallback to the corrected B0), its program alone, the
B0 alone, and Qwen3-VL-8B with the same S1 prompt (first box scored). Programs and tests are
regenerated (bf16 generation is not bit-reproducible across library versions, D28).

**Data (eval/sample_ids, scripts/e30_e31_manifest.py).** E30: gRefCOCO testA, 19,200 expressions
(4,448 no-target, 5,917 single-target, 8,835 multiple-target) and testB, 16,063 (4,673, 5,646,
5,744), every sentence of every reference, expression from the "sent" field, ground truth from
instances.json, COCO train2014 images. train and val are not touched. E31: all 1,142 released
Ref-Adv-s cases (259 COCO val2017, 883 Open Images), expression normal_caption, ground truth
solution (xyxy pixels, checked against normalized_solution).

**Metrics (scripts/e30_e31_analyze.py, written before any run).** E30: sample F1 with greedy
one-to-one matching at IoU 0.5 and an empty answer scoring 1 on a no-target row, exactly VGE's
definition (its Supplementary S3.4); exact-set accuracy (GREC Precision@(F1=1, IoU>=0.5)); no-target
accuracy (N-acc); each by target count. E31: Acc@0.5, 0.75 and 0.9 of the first answer box
(Ref-Adv's metric), by negation, distractor count and image source; Spec-Guard's fallback rate. A row
that raised or is missing scores as an empty answer. Intervals: paired bootstrap, 2,000 resamples,
seed 0, clustered by ref_id (E30) or row (E31).

**Hypotheses.** Each holds if the lower bound of its 95% interval is above zero.
- E30 H1: on gRefCOCO testA, the router's no-target accuracy is above Qwen3-VL-8B's. Basis: VGE
  reports zero-shot Qwen3.5-9B at 27.2 on no-target rows of testA, while SAM 3 has a presence check
  and an empty find() leads the program to an empty answer.
- E30 H2: on testA multiple-target rows, the router's sample F1 is above Qwen3-VL-8B's (the E28
  multi-target result on OpenRef).
- E30 H3: on all testA rows, the router's sample F1 is above Qwen3-VL-8B's.
- E30, reported without a prediction: single-target rows; every number on testB (secondary split,
  run after testA if the queue allows; same analysis).
- E31 H1: Spec-Guard's Acc@0.5 is above its program alone (E24 H2 on a new benchmark).
- E31 H2: Qwen3-VL-8B's Acc@0.5 is above Spec-Guard's (expected from the 24.5 to 40.7 point gap of
  E23; registered so that the opposite cannot be presented as a surprise).
- E31, reported without a prediction: Spec-Guard minus B0; every subgroup.

*Falsifiers.* E30 H1 fails if the router answers absent targets with boxes as often as the VLM (for
example because the program returns the whole image when find() is empty); this would be reported as
the main E30 result. E30 H2 or H3 failing means the E28 multi-target advantage does not transfer from
OpenRef to RefCOCO-style expressions.

**Comparison with published 2026 numbers (not same-run, reported as such).** E30 testA and testB
against VGE Table 1(a), original instructions, same splits and metric: VGE 80.6 and 72.8; Qwen3.5-9B
zero-shot 71.1 and 66.0, LoRA 79.2 and 76.6; Groma zero-shot 52.6 and 53.0. VGE's paraphrased and
context-augmented instructions are not released and are not reproduced. E31 against the Ref-Adv
repository table (Acc@0.5 on Ref-Adv-s): Qwen2.5-VL-72B 54.0, Qwen3-VL-32B-Thinking 65.6,
Qwen3.5-397B-A17B 68.0, human expert 90.3 (subset). No claim of superiority over a trained system
(VGE, LoRA baselines) is made from these numbers.

**Control C-E30/C-E31 (before analysis).** (a) Manifest counts equal the numbers above and every
image exists (printed by the manifest script). (b) Every manifest row has exactly one record; at most
1% of rows raised. (c) The metric passes its hand-made cases (self_test). (d) The pipeline's parity
with the archived E28 and E24 runs is the D1 bench (route 100 of 100, route-T boxes 50 of 50; E24
execution 50 of 50, B0 50 of 50). A smoke run of 5 rows per experiment checks the job end to end;
its outputs are written to *_smoke files, are not scored and are not reused.

**Cost.** About 1,142 x 13 s (E31) and 19,200 x 9 s (E30 testA, two shards) on H100 NVL shard
allocations; outputs are JSON lines (no images written except the 1,142 Ref-Adv-s images, about
0.2 GB).

**E30 and E31 status (2026-11-22).** Deferred by decision of the student before any job: no run was
made and no result exists. The manifest script stopped at its own check on Ref-Adv-s row 432
(solution and normalized_solution disagree), which was not investigated. The registration, the
scripts and the tag e30-e31-registered are kept unchanged; if the experiments are taken up later,
the row-432 question is answered by an amendment before any job.

**E30 resumed (2026-11-22, still before any E30 or E31 job).** The student resumed E30 on testA, as
registered; testB follows if the queue allows. E31 stays deferred until the Ref-Adv-s row-432 check
is answered by an amendment. Nothing in the E30 registration, scripts or manifests changes.

**E30 amendment 1 (2026-11-22, after the smoke run, before any full-run row was scored).** (a) The two
testA shards run at 47 GPU shards each, so both fit one 94-shard H100 NVL (the router with
Qwen3-VL-8B peaked at 40,950 MiB in the D1 bench); shard 0, started at 70, is cancelled and resubmitted
and resumes from its own file. (b) Because two processes now share one GPU, a CUDA out-of-memory or
CUDA error is an infrastructure failure, not an answer: the run script writes nothing for that row and
stops, and the watcher resubmits the shard, so the row is run again. Any other exception is recorded
and scored as an empty answer, as registered. (c) The watcher continues with testB (secondary split)
after testA is complete. Nothing about systems, data, metric or hypotheses changes.

**E30 amendment 1, correction (2026-11-22, 02:21).** Part (a) was not applied: the student kept shard
0 running at 70 GPU shards (job 33936) and shard 1 (job 33937, 70 shards) waits for it, so the testA
shards run one after the other. Parts (b) and (c) stand: the out-of-memory rule and the resume check
are in the run script from commits a757ac1 and 6677fe8 and apply to any shard started with it; testB
is run after testA by the updated watcher.

## E30 result (2026-11-23). H1 holds on testA and replicates on testB; H2 and H3 are falsified

Runs: testA shards 0 and 1 (jobs 33936 and 33937, 9,600 rows each, 22 November), testB shards 0 and
1 (jobs 33946 and 33948 and their resubmissions, 8,032 and 8,031 rows, finished 23 November 05:19),
all at code d5710b6 or later with the same systems. The testA analysis was run once, automatically,
when testA was complete (scripts/e30_after_testA.sh; stdout archived in
results/e30/e30_testA_analyze_stdout.txt); testB the same way by hand. Control passed on both splits:
every manifest row has exactly one record, 0 errors, 0 missing, metric self-test passed. Table:
results/tables/e30.md, generated from results/e30/e30_{testA,testB}_results.json.

testA (19,200 expressions), router against Qwen3-VL-8B (same run):
- sample F1, all rows: 43.14 against 53.08; H3 falsified, -9.94 (-11.14, -8.77).
- no-target accuracy: 30.69 against 0.72; H1 holds, +29.97 (+28.54, +31.44).
- multiple-target sample F1: 43.91 against 53.28; H2 falsified, -9.37 (-10.79, -7.95).
- single-target sample F1 (reported): 51.36 against 92.16, -40.80 (-42.38, -39.10).
- exact-set accuracy on multiple-target rows (registered metric, no hypothesis): 18.92 against 0.38.

testB (16,063 expressions; secondary split, every number reported without a prediction): sample F1
39.54 against 47.75 (-8.20; -9.70, -6.73); no-target accuracy 31.89 against 4.22 (+27.67; +26.22,
+29.07); multiple-target F1 44.08 against 49.23 (-5.15; -7.05, -3.22); single-target F1 41.27 against
82.26 (-41.00); exact-set on multiple-target rows 21.19 against 0.28. The testA pattern repeats.

Published numbers on the same splits and metric, not same-run (VGE Table 1(a), original
instructions): testA VGE 80.6, Qwen3.5-9B LoRA 79.2, Qwen3.5-9B zero-shot 71.1, Groma zero-shot 52.6;
testB 72.8, 76.6, 66.0, 53.0. The router is below every one of them on sample F1. Its no-target
accuracy (30.69 testA) is of the order of zero-shot Qwen3.5-9B in VGE (27.2) and far below trained VGE
(86.0).

Reading. The E28 router does not transfer to RefCOCO-style expressions as a whole: most gRefCOCO
expressions take the program route, and the program localises a single referent far worse than the
VLM (-41 points), which is the E23 gap again. What transfers is the property the decidable design
predicts: when nothing matches, the program returns an empty answer, while Qwen3-VL-8B with the S1
prompt answers with a box on 99.3 percent (testA) and 95.8 percent (testB) of no-target expressions.
On multiple-target expressions the router recovers the complete target set exactly about 50 (testA) and 76 (testB) times as
often as the VLM (18.92 against 0.38; 21.19 against 0.28), although the VLM's partial recovery gives
it the higher F1. No claim over VGE or any trained system is made. The registered falsifier of H1 (the
program returning the whole image when find() is empty) did not occur at a rate that removes the
effect; its frequency is not measured here.

## E31 amendment 1, E32 and E33 (registered 2026-11-23, before any E31, E32 or E33 job and before any E32 number was computed)

### E31 amendment 1 - the Ref-Adv-s ground truth
The manifest check stopped at row 432 because the pixel box (solution) and its 0-1000 copy
(normalized_solution) differ by more than 1.5 units. An inspection of all 1,142 rows, made before
any E31 job, found 91 rows with any deviation above 1.5, all with the image size equal to the
declared size and the pixel box inside the image up to float error (one row reaches
768.0000000000001 on a 768-pixel side); the deviations seen are 1.5 to 1.9 units, about 1 to 2
pixels, i.e. normalized_solution is a rounded copy made with a slightly different scale. Rule: the
ground truth is solution, as registered; the tolerance of the consistency check becomes 2.5 units
(the manifest stops if any row exceeds it and prints the largest deviation); boxes are clipped to the
image. Nothing else in E31 changes.

### E32 - decidable rejection over the VLM
**Why.** E30 found complementary failures on the same rows: the router rejects absent targets (no-target
accuracy 30.69 on testA) but localises single targets poorly (F1 51.36); Qwen3-VL-8B localises single
targets well (92.16) but almost never rejects (0.72). The project's method is a decidable check with a
fallback; E32 applies it with the VLM as the answer and the router's empty answer as the check.
**Rule (fixed, no parameter).** C = the empty answer if the E28 router's answer is empty; otherwise
Qwen3-VL-8B's answer (S1 prompt). Both answers come from one run of the E30 pipeline per row.
**Origin, stated plainly.** The rule was proposed after E30 testA and testB had been seen, so its values
on testA and testB are post hoc and are reported as such. Nothing about C has been computed on any
split before this registration.
**Confirmation sample.** 4,000 gRefCOCO train expressions (scripts/e32_manifests.py, seed 4): 1,040
no-target, 1,310 single-target, 1,650 multiple-target, the pooled testA and testB proportions; one
sentence per reference; no image shared with testA, testB or val (checked). Train is untouched data
here: every system is training-free and nothing was ever fitted or chosen on it. gRefCOCO val is not
used: it holds no single-target expression (8,905 no-target and 5,324 multiple-target, counted on
2026-11-23), so it cannot measure the cost of the rule.
**Hypotheses (confirmation sample; hold if the lower bound of the 95% paired interval, ref_id clusters,
is above zero).** H1: C's sample F1 on all rows is above Qwen3-VL-8B's. H2: C's sample F1 on all rows is
above the router's. Reported without a prediction: C minus Qwen3-VL-8B on target-present rows (the cost)
and on no-target rows (the gain); the router's empty-answer rate on target-present rows; exact-set
accuracy; the same numbers on testA and testB, labelled post hoc.
*Falsifier.* If the router's empty answers on target-present rows remove more correct VLM answers than
its empty answers on no-target rows add, H1 fails; this is reported as the main E32 result.

### E33 - is E30 H1 an artefact of the VLM prompt?
**Why.** The S1 prompt does not say that an empty answer is allowed. A reviewer can attribute E30 H1 to
the prompt. **Condition S1E.** S1 plus one sentence, checked in code to be the only difference: "If no
object in the image matches the description, answer with an empty list []." Same checkpoint, greedy
decoding, max_new_tokens, parser and scaling (scripts/e33_vlm_prompt.py). Run on all of gRefCOCO
testA (paired with E30) and on the E32 confirmation sample.
**Hypotheses (testA).** H1: the router's no-target accuracy is above Qwen3-VL-8B S1E's (E30 H1 survives
the prompt). H2: S1E's no-target accuracy is above S1's (the sentence has an effect). Reported without a
prediction: S1E minus S1 sample F1 on target-present rows; S1E under the VGE convention, where an
unparsable output scores 0 on every row (in E30 and here an unparsable output counts as no box); the E32
rule with S1E (C_e) against S1E, on testA and on the confirmation sample.
*Falsifier.* If S1E's no-target accuracy reaches the router's, E30 H1 was a prompt effect, and the paper
says so.

### Common to E31, E32 and E33
**Control (before any analysis).** Manifests: E32 confirmation counts exactly as above, 4,000 distinct
references, no image missing, no overlap (asserted); E31 largest deviation printed and at most 2.5.
Runs: every manifest row has exactly one record and at most 1% errors; E33 and E31 smoke runs (5 rows)
must have an answer and no error on every row before any full run is submitted (smoke outputs are never
scored). Metrics and intervals are those of E30 (scripts/e30_e31_analyze.py), imported unchanged.
**Execution.** scripts/e31_e33_watch.sh submits, in order, the E33 smoke, the E32 confirmation run
(router and Qwen3-VL-8B through deploy/pipeline.py, as E30), E33 on testA (two shards) and on the
confirmation sample, the E31 smoke and E31; at most two jobs; it runs each registered analysis once
when every job is complete, with stdout archived. The job scripts now pass "--limit 5" as one or two
arguments (argument handling only).
**Not done, by decision.** No threshold, prompt or rule is tuned on any split. gRefCOCO val is not run.
No comparison with VGE or another trained system is claimed; published numbers are shown as not
same-run, as in E30.

## E31, E32 and E33 results (2026-11-23). E32 H1 falsified on the confirmation sample; E33 H1 and H2 hold; E31 H1 and H2 hold

Runs (scripts/e31_e33_watch.sh, all at commit 7af3ad9 or later with the same systems): E33 smoke (job
33949), E32 confirmation run (33950, 4,000 rows), E33 testA (33951 cancelled at 1,410 rows to lend a
job slot, resumed as 33970; shard 1 33974), E33 confirmation sample (33975), E31 smoke (33977) and E31
(33978, 33986 and 33989 cancelled on node1 while a 90-shard job of the account's other user waited
for that node; sacct does not record who cancelled 33978 and 33986; 33989 was cancelled by the student;
resumed as 33990). Every resumption continued from the run file; no row was run twice. The watcher ran each
registered analysis once, at 21:27:51, with stdout archived in results/e32/ and results/e31/. Control
passed for every analysis: every manifest row has exactly one record; errors 0 in E32 and E33, 1 of
1,142 in E31 (within the 1% bound, scored as an empty answer); metric self-test passed. E31
amendment 1: the largest deviation between solution and normalized_solution over all 1,142 rows was
2.40 units (the amendment had quoted 1.5 to 1.9 from the first rows inspected); the 2.5 tolerance held.
Tables: results/tables/e32_e33.md and results/tables/e31.md, generated from the archived JSON.

### E32 (confirmation sample, 4,000 untouched gRefCOCO train expressions)
Sample F1, all rows: rule C 51.00, Qwen3-VL-8B (S1) 55.19, router 37.14.
- H1, C above Qwen3-VL-8B: -4.20 (-5.25, -3.17). Falsified.
- H2, C above the router: +13.85 (+12.60, +15.12). Holds.
- Gain on no-target rows: +17.88 (C 18.08 against 0.19). Cost on target-present rows: -11.95 (62.56
  against 74.52). The router returns an empty answer on 17.53% of target-present rows (8.24% of single,
  24.91% of multiple) and on only 17.98% of no-target rows, so its emptiness is a poor signal of absence
  here, and the registered falsifier occurred: its false rejections remove more correct VLM answers than
  its true rejections add.
- Post hoc (testA, testB; the rule was proposed after these were seen): -1.20 (-1.98, -0.35) on testA,
  +1.33 (+0.43, +2.21) on testB. Not evidence: the confirmation sample decides, and it says no.
- The router rejects less often on the confirmation sample (no-target accuracy 17.98) than on testA
  and testB (30.69, 31.89). The confirmation sample is drawn from train, whose no-target expressions
  may differ in kind from the test splits'; this is reported, not explained.

### E33 (testA, paired with E30; the confirmation sample is secondary)
- H1, router above Qwen3-VL-8B S1E on no-target accuracy: +17.63 (+16.11, +19.22) on testA (30.69 against
  13.06). Holds. Secondary, confirmation sample: +3.85 (+1.15, +6.54) (17.98 against 14.13).
- H2, S1E above S1 on no-target accuracy: +12.34 (+11.31, +13.37) on testA (13.06 against 0.72). Holds;
  confirmation sample +13.94 (+11.83, +16.06).
- S1E costs nothing where a target exists: target-present F1 +0.52 (+0.33, +0.72) on testA, -0.02 (-0.34,
  +0.33) on the confirmation sample. S1E sample F1 on all rows: 56.34 testA (S1 53.08), 58.81
  confirmation sample (S1 55.19).
- The VGE convention (an unparsable output scores 0) gives identical numbers: no unparsable S1E output
  fell on a no-target row, where the two conventions differ.
- The E32 rule with S1E is also below S1E: -3.05 (-3.76, -2.35) testA, -5.70 (-6.64, -4.77) confirmation
  sample.

### E31 (Ref-Adv-s, 1,142 cases, Acc@0.5)
Spec-Guard 32.31, program alone 25.48, corrected B0 29.68, Qwen3-VL-8B 57.09.
- H1, Spec-Guard above its program alone: +6.83 (+4.12, +9.63). Holds.
- H2, Qwen3-VL-8B above Spec-Guard: +24.78 (+21.54, +28.02). Holds (registered as expected).
- Reported: Spec-Guard minus B0 +2.63 (+1.40, +3.94). On negation expressions Spec-Guard 28.45, B0 22.10,
  program 26.70; Qwen3-VL-8B 59.30.
- Published, not same-run, same 1,142 cases and metric: Qwen2.5-VL-72B 54.0, Qwen3-VL-32B-Thinking 65.6,
  Qwen3.5-397B-A17B-FP8 68.0, human expert 90.3 (subset).

### Reading
1. The decidable rejection is real but not precise enough to sit in front of a 2026 VLM. The router's
   no-target advantage survives a VLM prompt that allows an empty answer (E33 H1, testA), so E30 H1 is
   not a prompt artefact; but the same empty answers also fall on 17.5% of rows where a target exists,
   and on the confirmation sample they cost the combined system 4.2 F1 points (E32 H1 falsified).
2. The cheapest improvement found is the prompt, not the program: one sentence allowing an empty answer
   raises Qwen3-VL-8B's no-target accuracy by 12 to 14 points at no cost on target-present rows. This
   is an observation about the baseline, reported because it changes the fair comparison: against S1E
   the router's no-target margin is 17.6 points on testA and 3.9 on the confirmation sample.
3. The Spec-Guard method (checks with fallback) improves on its own program on a fourth benchmark with
   adversarial distractors and negation (E31 H1, +6.8), and is above the detector-only answer there
   (+2.6), but stays about 25 points below an 8B VLM.
4. No system in this project beats the 2026 VLM baselines on these benchmarks. The claims that stand are
   the measured properties of decidable checks (rejection, complete-set recovery, improvement over the
   unchecked program), each with its cost stated.

## Post hoc analyses A1 and A2 (2026-11-23; descriptive, no hypothesis tested; decides whether E34 is registered)

scripts/a1_a2_analysis.py reads archived records only (E24, E30 to E33 at main de0897a) and writes
results/analysis/a1_a2.json. Every split used has been seen, so every threshold is in-sample unless
marked. Reproduction checks: A2's "both" variant equals the registered Spec-Guard values (RefCOCO
testB C5 DeepSeek 64.61 against B0 67.85, i.e. E24 H4 -3.24; RefCOCO+ 49.89 against 49.66, E24 H3
+0.22; Ref-Adv-s 32.31, E31).

A1, why the router answers empty when a target exists (gRefCOCO). On testA, 2,637 target-present rows
received an empty answer. In 99% of them the program returned no item; 26.2% are programs that raised
an error (testB 40.9%, confirmation sample 36.0%), against 7.9 to 10.2% among correct rejections of
absent targets; the output-contract check G1 fired on 18.7 to 25.1% of false rejections against 1.8 to
6.4% of correct ones. A large share of the false rejections are therefore broken programs, not
evidence of absence. 96% of all of them took the program route.

A1, can a signal available without a new model separate absent from present targets? AUROC for
no-target rows: router empty 0.50 to 0.57; VLM empty 0.52 to 0.57; disagreement between the router's
and the VLM's boxes 0.63 to 0.67. The rule "empty if the boxes disagree, else the VLM's answer" never
beats the VLM in-sample (best 50.07 against 56.34 on testA, 51.33 against 58.81 on the confirmation
sample); no threshold keeps the emptied share of target-present rows at or below 5% on either split,
so a conformal calibration at that level is impossible with this signal. A refined decidable signal
suggested by the breakdown, "clean empty" (no error, a list returned, G1 passed), flags 26.9% of no-target
and 9.9% of target-present rows on testA; the rule "empty if clean empty, else the VLM (S1E)" gives
56.23 against 56.34 on testA and 57.06 against 58.81 on the confirmation sample, in-sample. Against the
weaker S1 prompt on testB it gives 52.30 against 47.75, which only shows that the comparison depends on
the baseline prompt. The router with a fallback to the VLM when its program breaks gives 45.76 (testA).

Decision. E34 (a calibrated rejection rule over the VLM) is not registered: no signal available without
a new model is precise enough to improve on Qwen3-VL-8B with the S1E prompt even in-sample, so a
registered test would test a rule already known not to work. This is recorded as a negative finding.

A2, what each Spec-Guard check contributes (accuracy at IoU 0.5; coverage = share of programs accepted).
RefCOCO testB, C5 DeepSeek: program 48.62; whole-image rule only 55.13; property test only 63.67; both
64.61; B0 67.85. Accepted programs: 70.58% correct at 40.3% coverage (both checks), against 48.62% for all
programs. RefCOCO+ testB, C5 DeepSeek: 39.68, 46.64, 49.11, 49.89; B0 49.66; accepted 59.07% at 33.5%.
C5 Qwen gives the same ordering on both splits. Ref-Adv-s: program 25.48, whole-image only 30.21, test
only 31.44, both 32.31, B0 29.68; accepted programs 45.03% correct at 13.2% coverage. Both checks together
are above either alone in every C5 cell and on Ref-Adv-s; the property test carries most of the gain;
the whole-image rule adds 0.76 to 0.94 points on top of it. For C1 the program is never correct (D19) and every row is routed,
so Spec-Guard equals B0.

## E35 - Depth sign and depth ordering on ground-truth boxes, MiDaS against Depth Anything V2 (registered 2026-11-24, before any E35 job)

Purpose. The report's depth figure (Chapter 3) was a September measurement on the 2021-22 stack only (MiDaS,
ground-truth boxes). The 2026 stack's depth model was checked for sign on one image (job 32875) and Prediction 2
of the depth model verification (2026-10-29: Depth Anything V2 orders at least as well as MiDaS) was never
tested, because the earlier test 3 selected among detector candidates. E35 tests both on ground-truth boxes, with
no detector in the path. It changes no number already reported and decides no method choice. E34 remains the name
of the calibrated-rejection experiment that was not registered (A1), so this is E35.

Rows. Every RefCOCO testA and RefCOCO+ testA referent whose first expression contains exactly one of a nearness
word (closest, nearest, closer) or a farness word (farthest, furthest), and whose image holds at least two COCO
ground-truth annotations of the target's category, none smaller than 8 px on a side (the wrapper returns no depth
below that). Candidates are those annotations. Nothing is sampled.

Measure. For each model (Intel/dpt-hybrid-midas; depth-anything/Depth-Anything-V2-Large-hf), through the
unchanged wrapper (src/specguard/tools/legacy/depth.py, inversion included): the candidate chosen as nearest or
farthest (a) by compute_depth on the cropped patch, the API path, and (b) by depth_of_region on one whole-image
map; and the same with the sign flipped. Correct means the chosen annotation is the target. Chance is the mean of
1/n over rows. Intervals: row bootstrap, 2,000 draws, seed 0; the model difference is paired on the same rows.

Hypotheses (crop path primary).
- H1: for each model, accuracy is above chance (lower bound above the chance value).
- H2: for each model, accuracy with the sign flipped is below chance (upper bound below the chance value); with
  H1 this confirms the sign of the wrapper for both checkpoints.
- H3 (Prediction 2 of 2026-10-29): Depth Anything V2 is at least as accurate as MiDaS. Falsified if the upper
  bound of DA-V2 minus MiDaS is below zero.
The region path is reported descriptively.

Control (in scripts/e35_depth_gt.py, before any result is written): the same rows for both models; every crop is
non-empty; on the first image each model's raw map is larger in the lower third than in the upper third (the
convention of job 32875).

Run: sbatch --gres=shard:20 scripts/run_e35.sh -> results/e35/e35_depth_gt.json. Figure:
python scripts/make_report_figures.py depth -> results/figures/fig_report_depth.{pdf,png}.

### E35 result (recorded 2026-11-26 from results/e35/e35_depth_gt.json, committed dfbfe32 and 565a68c)

57 rows; control passed; device cuda:0. Chance (mean of 1/n) 23.77 percent. Values are percent, row bootstrap
2,000 draws, seed 0, [point, 2.5th, 97.5th].

| | MiDaS DPT-Hybrid | Depth Anything V2 Large |
|---|---|---|
| crop path (primary) | 36.84 [24.56, 49.12] | 50.88 [38.60, 63.16] |
| crop path, sign flipped | 17.54 [8.77, 28.07] | 14.04 [5.26, 22.81] |
| region path (descriptive) | 64.91 [52.63, 77.19] | 61.40 [49.12, 73.68] |
| region path, sign flipped (descriptive) | 7.02 [1.75, 14.04] | 12.28 [5.26, 21.05] |

H1 holds: both lower bounds on the crop path lie above chance (24.56 and 38.60 against 23.77); MiDaS clears it
by 0.79 points.
H2 is falsified: Depth Anything V2 flipped has its upper bound below chance (22.81), but MiDaS flipped does not
(28.07), so the sign of the wrapper is confirmed below chance for one checkpoint and not for the other. With H1,
the wrapper's sign is above chance for both and the flipped sign is not above chance for either.
H3 holds: Depth Anything V2 minus MiDaS on the crop path is +14.04 [+1.75, +28.07]; on the region path it is
-3.51 [-15.79, +8.77], descriptive.
Limit: 57 rows, so every interval is wide; the result fixes the sign for the 2026 checkpoint and supports, but
does not by itself establish below chance, the inversion for MiDaS.

## E36 - Is the whole-image return taught by the specification? C6 = C5 without the fallback idiom (registered 2026-11-27, before any E36 job)

Purpose. E20 traced 601 of 1,264 losses of C5 DeepSeek-Coder-V2-Lite on RefCOCO testA (2026 stack) to a returned
whole image, 580 of them after an empty find(). The idiom `if not <name>: return image_patch` does not occur in
the released specification (C1) and occurs 1, 5, 7 and 9 times in the worked examples of C2 to C5
(prompts/*.prompt). An external review asked whether the loss is therefore a specification artefact. E36 tests
this directly. It changes no number already reported.

Condition. C6 = C5 with exactly those nine example lines deleted and nothing else changed
(scripts/make_c6_prompt.py asserts both; prompts/api_depth_desc_nofb.prompt, 13,379 bytes against 13,789).

Configuration. Generators Qwen2.5-Coder-7B-Instruct and DeepSeek-Coder-V2-Lite-Instruct, chat template, greedy,
320 new tokens, the same generation code as C5 (vipergpt_repro.eval.codegen_analysis via scripts/run_grid_gen_v4.sh).
RefCOCO testA, 5,657 rows. Execution on the 2026 stack after D34, SAM 3 at 0.3 (scripts/run_e7.sh modern,
configs/e36_cells.txt). Comparison rows: the archived post-fix C5 records of the same generators
(results/e18_e7/records/e7_modern_d34_c5_{ds,q7}_refcoco_records.jsonl) and the corrected B0 (E14).

Measures, per generator, C6 against C5 on identical rows (scripts/e36_analyze.py): share of whole-image returns
(every coordinate within 1 px of the image box); share of no-patch results (error or non-patch kind); program
accuracy at IoU 0.5; accuracy with whole-image returns replaced by B0 (rule); accuracy with whole-image or no-patch
results replaced by B0 (full G4). Paired differences, referent cluster bootstrap, 10,000 draws, seed 4.

Control (run first; no hypothesis is read unless it passes). Both record files have 5,657 rows with identical index
sets; the C6 programs file has 5,657 programs; make_c6_prompt.py reproduces the C6 prompt byte for byte.

Hypotheses.
H1. For each generator, C6 returns the whole image on fewer rows than C5: the upper bound of the C6 - C5 interval
of the whole-image share lies below zero. Falsifier: the upper bound is at or above zero for either generator.
H2. For each generator, the share of no-patch results rises under C6: the lower bound of the C6 - C5 interval lies
above zero. Falsifier: the lower bound is at or below zero for either generator.
Reported without a prediction: program accuracy, rule accuracy and full-G4 accuracy, C6 - C5, with intervals.

Known confound, stated in advance. C5 programs were generated in an earlier job; C6 programs are generated fresh.
Generation at temperature zero is not deterministic (10 to 13 percent of programs differ across runs, 0.20 accuracy
points across three runs; D28), so every C6 - C5 difference contains that variation as well as the edit.

Cost estimate. Generation about 2.3 h (Qwen, batch 8) and 2.9 h (DeepSeek, batch 2) from the measured per-item
latency; execution about 1.2 h per cell. Outputs are program and record files of a few tens of MB.

### E36 status (2026-11-29): DeepSeek complete, Qwen incomplete; no verdict yet

DeepSeek-Coder-V2-Lite: control passed (5,657 C6 programs and records, same index set as C5). Results in
results/e36/e36_results.json (scripts/e36_analyze.py ds). For this generator H1 and H2 hold.
Qwen2.5-Coder-7B: generation job 34163 was cancelled after 9 minutes with 176 of 5,657 programs; the execution job
nevertheless ran on that file (scripts/run_e7.sh did not check the program count). The 176 records are kept as
results/e36/records/e36_c6_q7_refcoco_records_partial176.jsonl and are not evaluated. scripts/run_e7.sh now refuses
an incomplete programs file. H1 and H2 are stated for each generator, so E36 has no verdict until the Qwen cell is
regenerated, executed and passes the control.

## E38 - Does the router hold on natural ordinal expressions outside the OpenRef templates? (registered 2026-11-29, before any E38 job)

Purpose. The router of E28 (normaliser, decidable parser, query-preservation check, template program; otherwise
the C5-G program) is above every published system on OpenRef ordinal rows, but OpenRef ordinals are written in
one template and the four paraphrase variants of E27 were written by this project. E38 asks whether the frozen
router keeps its advantage on ordinal expressions written by annotators of other datasets.

Data. eval/sample_ids/e38_natural_ordinal.jsonl, built by scripts/e38_manifest.py from the expression text only:
the lower-cased expression contains an ordinal word (first to tenth, 1st to 10th) or a superlative side word
(leftmost, rightmost, topmost, bottommost) and a side word (left, right, top, bottom or the -most form). RefCOCO
testA 147 rows, RefCOCO val 421, RefCOCOg test 60; 628 rows, one ground-truth box each. RefCOCO+ forbids location
words and contributes no row; RefCOCO testB is excluded as the held-back split used once (E24). The router was
designed and frozen on OpenRef dev only; no part of it has been run on these splits.

Systems. Router: the E28 router unchanged (scripts/e28_route.py, prompts/e27_normalise.prompt, the amended
route), template programs executed with live SAM 3 at the frozen E28 threshold (results/e17/selection.json, 0.40)
and the E25 primitives on the COCO images; route-P rows answered by C5-G Qwen2.5-Coder-7B programs generated in
this experiment (prompts/api_depth_desc_c5g.prompt, greedy, chat template, 320 new tokens) and executed in the
same way. The router as registered in E28 (no preservation check) is scored as well. Comparators on every row:
C5-G Qwen (the router's own route P) and the corrected detector baseline B0 (E14, archived). Descriptive only, on
the RefCOCO testA and RefCOCOg rows: Qwen3-VL-8B (E9) and the post-fix C5 programs of both generators (archived).
Code changes, none of which alters an earlier run: scripts/openref_execute.py gains --image-root (default the
OpenRef image directory); scripts/e38_manifest.py, scripts/run_e38.sh and scripts/e38_analyze.py are new.

Metrics. Acc@0.5 of the first returned box, an empty answer scoring zero (primary); OpenRef per-sample F1
(scripts/openref_score.py) as secondary. Paired differences on identical rows; referent cluster bootstrap (split
and ref_id), 10,000 draws, seed 4.

Control (run first; no hypothesis is read unless every part passes; scripts/e38_analyze.py): (a) the manifest has
628 rows with the per-split counts above and unique ids; (b) the normaliser answered every row and every row has
a route; (c) one template execution record per row routed T as registered, tau 0.40, primitives grouping; (d) one
C5-G program and one execution per row; (e) B0 joins every row by index with the same query and ref_id.

Hypotheses.
H1. The router is more accurate than its own route-P program: the lower bound of the 95% interval of
Router - C5-G Qwen (Acc@0.5, all 628 rows) lies above zero. Falsifier: the lower bound is at or below zero.
H2. The router is more accurate than the detector baseline: the lower bound of Router - B0 (Acc@0.5, all rows) lies
above zero. Falsifier: the lower bound is at or below zero.
Reported without a prediction: route-T share per split, as amended and as registered; accuracy and F1 per split
and per route; the same paired differences on route-T and route-P rows; the descriptive archived systems.

Disclosure. The analysis script was tested on synthetic router and C5-G files before registration; that test
printed the archived B0, Qwen3-VL-8B and C5 accuracies on the selected RefCOCO testA and RefCOCOg rows. No router,
normaliser or C5-G output for these rows existed at registration.

Known limits, stated in advance. The 628 rows are a subset chosen by a word filter, so neither hypothesis says
anything about RefCOCO accuracy overall. The template program returns at most one box and returns None where the
parsed index exceeds the number of detections; RefCOCO ordinals often carry an attribute ("lady in black fourth from
left"), which the template passes to find() as part of the noun. The SAM 3 threshold is the router's frozen 0.40,
not the 0.30 of the archived RefCOCO runs; B0 takes the top detection unconditionally and does not depend on it.

Jobs. On the login node, specguard env: python scripts/e38_manifest.py (CPU), commit the manifest and its SHA-256.
Then sbatch --gres=shard:51 scripts/run_e38.sh, then python scripts/e38_analyze.py. Estimated compute under one
GPU-hour (628 normaliser lines, 628 C5-G programs, at most 1,256 executions).
### E38 result (2026-12-01)

Job 34460 (40 shards; registration named 51; no cancellation). Analysis scripts/e38_analyze.py, unchanged.
Control passed in every part: manifest 628 rows (RefCOCO testA 147, RefCOCO val 421, RefCOCOg test 60);
every row normalised and routed; 535 template executions (rows routed T as registered), tau 0.40;
628 C5-G programs and executions; B0 joined on every row.

Acc@0.5, all 628 rows: router 41.08, router as registered 41.40, C5-G Qwen 40.13, B0 45.86.
Route T 514 of 628 (as registered 535). On route-T rows: router 49.22, C5-G 48.05, B0 50.00.
On route-P rows (114): router and C5-G 4.39, B0 27.19.
H1 is falsified: router minus C5-G +0.96 (-2.05, +3.95).
H2 is falsified: router minus B0 -4.78 (-10.08, +0.65).
Descriptive (archived): Qwen3-VL-8B 86.39 on the RefCOCO testA rows and 90.00 on the RefCOCOg rows.
Per split, per-sample F1 equals Acc@0.5 except C5-G (one box per row is scored in both).

Reading. The router's OpenRef ordinal advantage does not transfer to ordinal expressions written by
annotators of RefCOCO and RefCOCOg: it is not above its own program or the detector baseline, and is far
below Qwen3-VL-8B on the rows where that model was run. Every OpenRef lead is reported with this result.
The low route-P accuracy is not explained here.
### E36 result (2026-12-01)

Qwen2.5-Coder-7B regenerated and executed after the cancelled job 34163 (run 20261201T023417); the 176-row
partial file is kept and not evaluated. Analysis scripts/e36_analyze.py ds q7, unchanged. Control passed for
both generators: 5,657 C6 rows with the C5 index set.

C6 minus C5, RefCOCO testA, referent cluster bootstrap:
DeepSeek: whole-image -20.45 (-21.61, -19.29); no-patch +18.26 (+17.13, +19.39); program -1.36 (-2.28, -0.48);
rule -11.60 (-12.78, -10.43); full G4 -1.27 (-2.07, -0.48).
Qwen: whole-image -17.39 (-18.48, -16.30); no-patch +15.70 (+14.53, +16.84); program +0.11 (-0.57, +0.80);
rule -8.31 (-9.33, -7.30); full G4 +0.32 (-0.30, +0.91).
H1 and H2 hold for both generators.

Reading. The whole-image return is taught by the fallback idiom of the worked examples. Removing it does not
remove the failure: the same programs return no patch, and program accuracy is unchanged (Qwen) or slightly
lower (DeepSeek). The whole-image rule alone loses its effect under C6; the full G4 check, which routes both
forms, is unchanged for Qwen and 1.27 points lower for DeepSeek. The gain of G4 does not depend on the idiom.
Every C6 - C5 difference includes generation variance (C6 generated fresh, D28).
## E39 - Yi-Coder-9B C3 and C4 on the 2026 stack, RefCOCO testA (registered 2026-12-12, before any job)

Why. Paper 1 Table I (submitted 06 December 2026) reports 2026-stack Yi-Coder-9B C3 49.73 and C4 49.83
on RefCOCO testA. No run, record or registration exists for these cells; D27 states they were not run.
A read of every archived Yi RefCOCO testA record on 2026-12-12 found neither value (legacy Phase 1 C3
40.39, C4 45.13; legacy post-D34 C3 41.77, C4 46.67; no modern C3 or C4 record). This experiment
produces the cells. Deviation D46.

Systems. The archived Phase 1 programs, executed once, no generation:
- C3: results/phase1_programs/20261016T040421__nogit__m1_refcoco_testA_Yi-Coder-9B-Chat_depth_greedy.jsonl
- C4: results/phase1_programs/20261016T110038__nogit__m1_refcoco_testA_Yi-Coder-9B-Chat_depth_cond_greedy.jsonl
Execution: scripts/run_e7.sh modern, SAM 3 at 0.3 (D33), 300 s timeout, current code (after D34 and D37),
config configs/e39_yi_modern.txt.

Metric. Acc@0.5 of the returned box over 5,657 rows, as in E7 and Table I.

Control C-E39 (read before C3 or C4). The archived C5 Yi programs
(20261016T224655__nogit__m1_refcoco_testA_Yi-Coder-9B-Chat_depth_desc_greedy.jsonl) are executed again under
the tag e39ctl_c5_yi_refcoco and compared row by row with
results/e18_e7/records/e7_modern_d34_c5_yi_refcoco_records.jsonl (52.98). The control passes if Acc@0.5 is
52.98 and at most 6 rows (0.1 percent) change hit status. If it fails, C3 and C4 are not read and the cause
is found first.

Prediction, no hypothesis. If C3 and C4 reproduce 49.73 and 49.83, Table I stands and only its provenance
is recorded. Otherwise the measured values replace them through camera-ready change CR-6, and the
dissertation and Paper 2 carry the measured values. Either outcome is reported.

## E40 - Bridging control: image results (SAM 3, Transformers) to video results (SAM 3.1, sam3 package) (registered 2026-12-14, before any E40 job)

Why. Every image result uses SAM 3 through the Transformers wrapper; Phase 4 video uses SAM 3.1 through the sam3
package, which has no SAM 3.1 image model. Two links, each changing one thing, measure what lies between them.
Deviation D49.

Link 1 - implementation (same SAM 3 weights, different code).
Systems: the Transformers wrapper as archived in E14 (corrected B0 records, not re-run) against
build_sam3_image_model() from sam3 e5c4f02 loading facebook/sam3 sam3.pt; same full referring expression,
score threshold 0.3 (D33), top-1 box.
Data: all 5,657 rows of RefCOCO testA (no sampling).
Measure: Acc@0.5 of each; paired difference; ref_id cluster bootstrap, 10,000 draws, seed 4.
Equivalence test, fixed now: two one-sided tests at alpha 0.05 (Schuirmann 1987), i.e. the 90 percent interval of
(sam3 package - Transformers) must lie inside [-1, +1] points. The margin is set below the smallest cross-module
effect the papers rely on (Spec-Guard minus B0 on Ref-Adv-s, +2.63).
Also reported: share of rows whose two top-1 boxes have IoU >= 0.9 with each other.
Control (read first): the E14 records reproduce the archived B0 accuracy on RefCOCO testA; the sam3-package image
model loads offline with no missing or unexpected checkpoint keys; every row has one output from each side.
If equivalence fails: the difference is reported with every Phase 4 comparison to an image result, and its cause is
examined before Paper 2 uses both.

Link 2 - checkpoint (same sam3 code, SAM 3 against SAM 3.1 weights), on video.
Systems: build_sam3_predictor(version="sam3") against build_sam3_predictor(version="sam3.1"), same session API,
frames on CPU, the D48 keyword filter applied wherever init_state needs it and recorded.
Data: 50 NExT-GQA test videos and 50 MEVA test clips (eval/sample_ids/svqa_meva_test_clips_v2.csv), each drawn with
seed 4; lists committed before the job.
Prompts: the queries Phase 4 will send, chosen by a deterministic rule fixed now: every COCO category name (80
names, singular and plural, whole-word, longest match first) found in the video's questions (NExT-GQA test
questions; SurveillanceVQA test questions for the clip), at most two per video, in order of first appearance;
a video with no match is replaced by the next draw.
Measures, per (video, prompt): (a) per-frame object counts; (b) frames where exactly one model finds an object;
(c) on frames where both find objects, mean IoU of one-to-one matched boxes (Hungarian on box IoU);
(d) temporal agreement: the "object present" timeline of each model, and the temporal IoU of the two timelines,
because NExT-GQA's grounding metric is temporal.
No tolerance: link 2 is reported, not judged, since the two checkpoints are documented to differ.
Technical rule: both models produce one output per frame on every video.
Resources: 34 GPU shards, GPU memory logged (smoke-test peak 27,716 MiB).

Later, not part of E40: an end-to-end bridge (a NExT-GQA subset through the full pipeline with each checkpoint,
Acc@GQA difference) once the video API exists; registered separately.

## E41 - Person-presence recall of SAM 3.1 on SurveillanceVQA MEVA clips (registered 2026-12-14, before any E41 job)

Why. On the smoke-test clip (job 34857) SAM 3.1 found no person on any of 300 frames, while the positive control
(job 34862) found up to 7 people. Whether SAM 3.1 misses small, distant surveillance figures bounds every
SurveillanceVQA result and must be known before any of them is read.

Data: every MEVA test clip (412) and its SurveillanceVQA test questions.
Labels (weak, from the questions, fixed now): a clip is person-positive if any of its questions contains, as a whole
word, one of: person, people, man, men, woman, women, pedestrian, pedestrians, individual, individuals, boy, girl,
child, someone, somebody; otherwise person-unlabelled. The labels come from LLM-generated questions and are not
verified ground truth.
System: SAM 3.1 (sam3 e5c4f02, D48), prompt "person", every frame, frames on CPU, 34 shards.
Measures: on person-positive clips, the share with at least one person detection on some frame (clip-level recall
proxy) and the share of frames with a detection; the same on person-unlabelled clips for contrast; Wilson 95 percent
intervals.
Manual check: 30 person-positive clips with no detection (or all, if fewer) and 30 with detections are looked at by
hand, and each is recorded as person visible or not, before the result is interpreted.
Decision rule, fixed now: if the clip-level recall proxy on person-positive clips is below 0.80, every SurveillanceVQA
result is reported with person-dependent questions separated and a perception-limit statement; at or above 0.80, the
result is reported as is. No hypothesis is tested.

**E40 and E41 amendment 1 (2026-12-14, before any job and before the sample script was run).** Clarification only;
no rule changes. (a) For a SurveillanceVQA clip, "its questions" means the Q field of every QA list in every test
JSON for that clip: test_datasets/MEVA_normal or MEVA_abnormal, and for the three abnormal clips also
test_datasets_add/MEVA_abnormal (12 categories for abnormal clips, 6 for normal); files in path order, lists in key
order, items in file order. Answers are not used. (b) NExT-GQA questions are read from
datasets/nextgqa/test.csv in file order. (c) The COCO names and their plural forms are fixed in
eval/sample_ids/e40_coco_names.json, committed with the samples. A colour word identical to a category name
("orange") is matched as written, a known limitation of the registered rule, and the number of such prompts is
reported. Script: scripts/dataprep/e40_e41_samples.py.

**E40 amendment 2 (2026-12-14, before any E40 job).** Correction of an error in the registration text. Link 1 says
"score threshold 0.3 (D33), top-1 box". That is wrong for B0: under E14 (D33) the corrected B0 is the detector's
top-scoring detection for the full expression taken unconditionally, with no threshold; 0.3 is the programs'
find() threshold. Link 1 therefore uses the E14 definition on both sides: the archived Transformers records give
top1_pred; the sam3-package side keeps every detection (confidence threshold 0) and takes the highest-scoring box.
The archived side's control is unchanged: B0 recomputed from the E14 modern RefCOCO testA records must equal
corrected_b0_acc_iou50 in their summary within 0.01. Nothing else changes.

**E40 amendment 3 (2026-12-14, before any link-1 row was run).** The link-1 smoke (job 34872) stopped at its
checkpoint-load control: missing 0, unexpected 22, all under backbone.vision_backbone.sam2_convs. In sam3 e5c4f02 that
module is built only when add_sam2_neck is true (sam3/model/necks.py lines 98-101; model_builder.py line 116 sets
add_sam2_neck from enable_inst_interactivity), and it produces a separate output used only by instance interactivity
(necks.py lines 114-124); text-prompted grounding goes through the main convs. The image model is built with
enable_inst_interactivity=False, so these weights have no destination and do not affect link 1. The control is
narrowed to exactly this case: missing keys 0, and unexpected keys either none or exactly 22, every one beginning
with backbone.vision_backbone.sam2_convs. Any other key still stops the run. Nothing else changes; no row had run.

**E40 and E41 amendment 4 (2026-12-15, before the runs are restarted).** (a) Link 1: the link-1 smoke (job 34881)
passed its load control but every row raised "mat1 and mat2 must have the same dtype, but got BFloat16 and Float", so
no row produced an output. The sam3 image notebooks run the processor with TF32 enabled and under
torch.autocast("cuda", dtype=torch.bfloat16); link 1 now does the same. The failed smoke file is kept as
results/e40/link1_sam3pkg_records_smoke_34881_dtype_error.jsonl. (b) Video: the full runs 34880 (SAM 3, 40 shards),
34882 (SAM 3.1, 60) and 34887 (E41, 60) were cancelled by the cluster at its per-job GPU memory limit (peaks 61,250,
60,910 and 61,012 MiB). In 34887 memory accumulated across clips (about 48 GB after some clips against 24.9 GB for a
single clip in a fresh process) before a final rise. Each video is therefore run in its own process (--index), and
each record stores its peak memory. SAM 3 also keeps its tracking state on CPU (offload_state_to_cpu=True, accepted by
its init_state); SAM 3.1 does not accept the option (D48). Video jobs use 72 shards. (c) Records: the 19 SAM 3.1 and 34
E41 records already written keep their settings and are kept. The 3 SAM 3 records, written without state offload,
are kept as results/e40/link2_sam3_records_partial_no_offload.jsonl and not used; SAM 3 is run again from the start so
that all its records share one setting. Nothing else changes; no analysis has been run.

**E40 and E41 amendment 5 (2026-12-15, before the remaining runs).** Jobs 34910 (link 2 SAM 3.1), 34916 (E41) and
34919 (link 2 SAM 3) were cancelled at the 72-shard limit (nvidia-smi peaks 74,202, 72,872 and 74,092 MiB) after 66,
64 and 66 records; link 2 has 135 (video, prompt) pairs. Memory grows with video length within one process: an E41
clip of 3,540 frames peaked at 67.73 GB, and 20 remaining MEVA clips exceed 3,500 frames (up to 9,007). In sam3
e5c4f02 the multiplex model stores every frame's object masks in cached_frame_outputs (sam3_multiplex_tracking.py
line 1239), and Sam3BasePredictor.propagate_in_video accepts evict_cached_frame_outputs (default False;
sam3_base_predictor.py lines 300-360), which removes each frame's cache entry after that frame's outputs are
produced. The remaining runs pass evict_cached_frame_outputs=True. Control, fixed before it runs: the first three
(video, prompt) records of link 2 SAM 3.1, link 2 SAM 3 and E41 are produced again with eviction into separate files
and must equal the existing records (object ids equal on every frame; boxes and probabilities within 1e-3; same
frame count; no error); and the longest E41 clip (9,007 frames) must complete with eviction. Only if both hold do the
remaining runs continue. Also recorded: propagate_in_video's default direction is "both"; with the prompt on frame 0
the backward pass yields no frame (log "propagate_in_video: 0it"), and all records, before and after this amendment,
use that default.

#### E40/E41 amendment 6 (2026-12-16, before any remaining run)

Finding. The amendment-5 control (job 34921) shows that evicting cached frame outputs leaves the outputs unchanged: on all seven pairs checked (link 2 SAM 3.1 four, SAM 3 three) object ids, boxes and probabilities are exactly equal to the original records. It does not, however, bound memory: on the same SAM 3 videos the peak fell only from 31.13 to 30.14 GB, 11.63 to 11.52 GB and 13.24 to 12.77 GB. Across the 143 no-evict records with a measured peak, SAM 3 peak memory follows frame count (peak = 5.75 + 12.14 x thousand frames + 2.42 x thousand object-frames GB, R2 0.972), and on E41 it follows object-frames (r 0.849). Code reading (sam3 e5c4f02, sam3_tracker_base.py from line 1045; video_tracking_multiplex.py from line 2518): each frame's pred_masks, pred_masks_high_res, maskmem_features and maskmem_pos_enc (and image_features in the multiplex model) stay on the GPU unless offload_output_to_cpu_for_eval is set; the builders set it False for the interactive demo. SAM 3.1 tracks at most 16 objects (max_num_objects=16, model_builder.py lines 1074 and 1253); E41 measures clip-level presence, which the cap does not change; per-frame person counts are capped and are reported as such.

Change. The remaining runs set offload_output_to_cpu_for_eval=True on every module that has the attribute (scripts/e40_video.py --offload-outputs), in addition to eviction. The option moves the same tensors to CPU memory; it does not alter values. trim_past_non_cond_mem_for_eval is not used: the code restricts it to evaluation where only the first frame receives prompts, which the detector-driven tracking here does not satisfy.

Control (fixed before it runs; scripts/run_e40_offload_check.sh, scripts/e40_identity_control.py). The first three records of link 2 SAM 3.1, link 2 SAM 3 and E41 are produced again with eviction and offload into separate files and must equal the original records (object ids equal on every frame; boxes and probabilities within 1e-3; same frame set; no error); the longest E41 clip must complete. Peak GPU memory and resident memory per video are recorded and compared with the evict-only peaks of the same videos. The resource request for the remaining runs is set from these measurements. No existing record is changed.
#### E40/E41 amendment 7 (2026-12-16, before any remaining run)

Outcome of amendment 6. The offload control (job 34925) was cancelled by the cluster on the longest E41 clip at frame 3,173 of 9,007 (GPU 74,464 MiB against a limit of 73,368 MiB). On the nine control pairs it ran, offload_output_to_cpu_for_eval changed nothing on SAM 3.1 (outputs and peak memory exactly equal to the evict-only runs, for example 54.01 GB on both) and failed on every SAM 3 pair with KeyError 'maskmem_features'. The option is withdrawn. Its records are kept with suffix _offloadctl and are not used.

Measurement (job 34928, CUDA allocation history; diagnostic, not a result). Live GPU memory at the end of a 2,643-frame SAM 3.1 video was 38.19 GB, of which the parts that grow with frames are the tracker's per-frame mask outputs (video_tracking_multiplex.py line 874, 7.08 GB), its memory-encoder features (video_tracking_multiplex_demo.py line 2919, 4.27 GB) and state copies made when objects are removed (same file, lines 3099 and 3128, 5.47 GB). Setting storage_device on the outer session state had no effect (peak 54.01 GB, unchanged): the per-object tracker states are created by init_state (video_tracking_multiplex_demo.py line 3224; for SAM 3, sam3_tracking_predictor.py line 57) whose offload_state_to_cpu defaults to False, and none of the six call sites passes it. The library documents the option as saving GPU memory at the cost of tracking speed. For SAM 3, 19.94 GB of 29.49 GB live after a 1,635-frame video is the decoded video itself: _construct_initial_input_batch copies every frame (3 x 1008 x 1008 float32, 12.19 MB) to the GPU when the session starts (sam3_video_inference.py lines 145 to 153), whatever offload_video_to_cpu says; 1,635 x 12.19 MB = 19.94 GB. The memory-history runs reproduced the original records exactly (SAM 3.1 and SAM 3, 0 frames differing). A further 14.6 GB in the SAM 3.1 backbone neck (necks.py lines 261 and 265) is not yet attributed; the guard below covers it.

Changes for the remaining runs.
1. --tracker-state-cpu: every module whose init_state takes cached_features and offload_state_to_cpu gets offload_state_to_cpu=True unless the caller passes a value (both models). --offload-outputs is not used. Eviction stays on.
2. Memory guard (all runs): the job's limit is read from /var/run/slurm-gpu-shards/<job>.limit (fallback: shards from scontrol x 1,019 MiB); GPU use is torch reserved memory plus the difference to nvidia-smi for this process, re-measured every 50 frames; a video that comes within 6,144 MiB of the limit stops with error MEM_GUARD, and the next video runs. Each record stores the largest value seen and the largest one-frame rise.
3. SAM 3 pre-check: a video whose frames alone (frames x 12.19 MB plus 8 GiB) would come within the margin of the limit is not started; each of its prompts gets an error record MEM_GUARD_PRECHECK. At 72 shards this is any video above about 5,000 frames; of the remaining SAM 3 work it is one MEVA clip of 8,154 frames.

Analysis rule, fixed now. Records with error MEM_GUARD or MEM_GUARD_PRECHECK are not used in any measure; they are listed with clip id and frame count. In E40 link 2 a (video, prompt) pair that lacks a valid record for either model is dropped for both models and listed. In E41 such clips leave the recall denominator and are reported with their number and frame lengths beside the result. No excluded video is rerun under other settings without a further amendment.

Control (fixed before it runs; scripts/run_e40_a7_check.sh). The first three records of link 2 SAM 3.1, link 2 SAM 3 and E41 are produced again with eviction and tracker state on CPU into separate files (suffix _a7ctl) and must equal the original records (object ids equal on every frame; boxes and probabilities within 1e-3; same frame set; no error); the longest E41 clip (9,007 frames) must complete without MEM_GUARD. Peak GPU memory, resident memory and the guard maxima are recorded beside the evict-only peaks of the same videos, and the resource request for the remaining runs is set from them.
#### E40/E41 amendment 8 (2026-12-16, before any remaining run)

Outcome of the amendment-7 control (job 34932, completed in 56 min). SAM 3 with tracker state on CPU reproduced the original records exactly on all four pairs (object ids, boxes and probabilities equal; 0 frames differing) and lowered peak GPU memory on every one of them: 30.14 to 25.83 GB (1,635 frames), 11.52 to 11.14 GB and 12.77 to 11.17 GB (433 frames), 56.20 to 38.26 GB (2,643 frames). SAM 3.1 with tracker state on CPU failed at the first frames of every video on which objects were tracked, with RuntimeError "Expected all tensors to be on the same device ... cuda:0 and cpu" (in torch.cat); the multiplex tracker does not support CPU state storage in sam3 e5c4f02. The one E41 control clip without tracked objects reproduced its record exactly. The job's GPU limit read by the guard was 73,728 MiB (1,024 MiB per shard), not 73,368 MiB as computed from the older prolog copy; the guard reads the limit file and is not affected; its fallback (1,019 MiB per shard) is lower and therefore safe.

Change. Tracker state on CPU is used for SAM 3 only. SAM 3.1 runs with eviction and the memory guard, the setting whose outputs equal the original records exactly (amendment-5 control: link 2 SAM 3.1 four pairs, E41 three clips; the guard only stops a video, it does not change outputs). The amendment-7 requirement that the longest E41 clip complete is withdrawn for SAM 3.1: with eviction alone that clip reached frame 3,155 of 9,007 at the 72-shard limit (job 34921). Under the amendment-7 analysis rule, E41 clips stopped by the guard leave the recall denominator and are reported with their number and frame lengths; in link 2 a pair without a valid record for either model is dropped for both.

Further work allowed by this amendment, before any E40 link 2 or E41 measure is computed: the cause of the SAM 3.1 device error may be located, and a SAM 3.1 setting that keeps tracker state on CPU may be added only if it passes the same identity control (object ids equal on every frame; boxes and probabilities within 1e-3) on the amendment-7 control videos; with such a setting, and only then, guard-stopped SAM 3.1 clips are run again, all of them, and the rerun records replace the guard records. Nothing else is rerun.

Resources, from measurement. Link 2 SAM 3 (remaining MEVA pairs up to 1,737 frames; 2,643 frames measured at 38.26 GB with tracker state on CPU): 40 shards. Link 2 SAM 3.1 and E41: 70 shards (the largest single-node request available at submission; guard threshold 65,536 MiB). Memory 192 GB for link 2 and 256 GB for E41 (job 34921 MaxRSS 161 GB on the longest E41 clip). Finite time limits so that the backfill scheduler can start the jobs (12 h link 2, 72 h E41).
#### E40/E41 amendment 9 (2026-12-18, before any E41 measure is computed)

Status. E41 records are complete for all 412 clips (jobs 34957 and 34969; 27 clips of 34957 crashed with CUDA out-of-memory while another user's whole-GPU job shared the device, and were rerun unchanged in 34969). Sixteen clips were stopped by the memory guard, all person-positive and long. One clip, 2018-03-10_15_38_6 (index 70, 573 frames), ended at frame 384 with RuntimeError "No points are provided; please add points first", which is not a guard stop.

Cause of the SAM 3.1 failure with tracker state on CPU (job 35007, full tracebacks). Two module-level helpers in sam3/model/video_tracking_multiplex.py combine a stored tensor, on the CPU when offload_state_to_cpu is set, with a new GPU tensor without moving it: _append (line 2815, torch.cat, reached when new objects are added) and _merge (line 2834, index assignment, reached when masklets are reconditioned).

Change. With --tracker-state-cpu on SAM 3.1, these two helpers are replaced by the same functions with the new tensor moved to the stored tensor's device first (scripts/e40_video.py, DEVICE_HELPERS_PATCHED in the log). When both tensors are on the same device the move returns the tensor unchanged, so the GPU path is unaltered. The library files are not edited.

Control (fixed before it runs; scripts/run_e40_a9_check.sh). The first three records of link 2 SAM 3.1, link 2 SAM 3 and E41 are produced again with eviction, tracker state on CPU and the helper fix (suffix _a9ctl) and must equal the original records (object ids equal on every frame; boxes and probabilities within 1e-3; same frame set; no error); the longest E41 clip (9,007 frames) must complete without a guard stop. Peak GPU memory and resident memory are recorded beside the evict-only peaks of the same videos. If any condition fails, the setting is not used and the 16 guard-stopped clips stay excluded under the amendment-7 rule.

Use if the control passes (fixed now). All 16 guard-stopped E41 clips are run again with this setting into a separate file (suffix _a9rerun); for each, the rerun record replaces the guard record in the E41 analysis, whatever it contains. A clip stopped again by the guard stays excluded. No other clip is rerun.

Clip 2018-03-10_15_38_6 (fixed now). In the same job it is run again with the registered setting (eviction only; suffix _repro70). If the same error recurs, the clip is excluded as a reproducible library failure and listed with the guard exclusions. If the rerun completes, its record replaces the failed one. The E41 analysis script is changed to read these replacements and this exclusion before any E41 measure is computed.
