# Phase 2B Handover - Spec-Guard, compositional queries, and the Week 8 gate

**Date:** 2026-11-18   **Chat:** Phase 2B   **Repository tag:** `phase2b-final` (to be created at the commit that adds this file)

Supersedes the Phase 2A handover of 2026-11-13 as the latest handover. Phase 3 (Paper 1) starts in a new chat.

---

## 1. What was done

Phase 2B set out to build Spec-Guard and answer the roadmap's two exit questions: does Spec-Guard reach or beat the detector baseline B0, and do programs beat Qwen3-VL-8B on ordinal and multi-target queries. Early in the phase a crop defect was found (D34) and every archived program was re-executed. The rest of the phase traced where programs lose to their detector, tested the resulting rule on unseen data, and compared it with a PropTest-style baseline.

| Experiment | What it measured | Outcome |
|---|---|---|
| E17 | Programs against Qwen3-VL-8B (S1), a fixed rule (S3) and the detector on OpenRef test: ordinal, multi-target, single-target | Complete; programs win multi-target, lose ordinal |
| D34 and E18 | Crop rows flipped to the bottom-left origin; every archived program re-executed on both stacks | Complete; all cells re-measured |
| Spec-Guard offline after D34 | G1 and G2 routing against the corrected baseline on post-D34 records | Complete; below B0 in every cell |
| E19 | Whether specification repairs ordinal composition; error taxonomy of failures | Complete; one-clause improved, two-clause not repaired |
| E6 | Qwen3-VL-8B behind find() and exists() (D35) | Stopped at calibration; stop rule triggered on both arms |
| Latency | Execution per stack; code generation amortized and single-request | Complete |
| E20 | Trace of C5-DeepSeek losses to B0, modern RefCOCO testA; counterfactual whole-image rule | Complete; whole-image fallback is the largest cause |
| E21 | G4's whole-image clause on unseen val splits, fresh programs, registered before execution | Complete; H1 and H3 hold, H2 falsified |
| G4 full | All G4 clauses (whole image, error, non-patch) on the E21 programs | Complete; descriptive |
| E22 | PropTest-style baseline with the same fallback (D36) | Complete; H1 holds, H2 and H3 falsified |

Every experiment was pre-registered in `docs/experiments.md` before its run. Job IDs are in the research log entries named below.

---

## 2. Final results

Accuracy at IoU 0.5 unless stated. Intervals are 95 percent cluster bootstrap with ref_id as the unit, 10,000 draws, seed 4. Tables generated from archived JSON: `results/tables/phase2b_main`, `phase2b_fallback`, `phase2b_openref`, `phase2b_val` (.md and .tex).

### 2.1 Programs against their own detector, after D34 (E18, test splits)

Modern stack, threshold 0.3, corrected B0 (D33).

| | RefCOCO testA | RefCOCO+ testA | RefCOCOg test |
|---|---|---|---|
| Corrected B0, SAM 3 | 69.70 | 58.35 | 71.12 |
| C5 DeepSeek-Coder-V2-Lite | 54.98 | 49.53 | 56.08 |
| C5 Qwen2.5-Coder-7B | 53.07 | 47.29 | 48.68 |
| Spec-Guard G1 and G2, best cell (offline) | 67.40 | 55.29 | 70.26 |

Modern C5 programs trail corrected B0 by 8.82 to 22.44 points in all seven re-measured cells. The best guarded cell is 2.30, 3.06 and 0.86 points below B0. Legacy: C5-DeepSeek 50.15, 47.05, 42.05 against GLIP B0 53.28, 48.93, 52.73. The principal finding survives D34: C5 minus C2 rescue rate on Qwen3-VL-8B's errors is positive in 12 of 12 cells, with intervals excluding zero in 10 before and 9 after the fix. Research log: E18 entries; report B.4.

### 2.2 Compositional queries (E17, OpenRef test, 1,681 samples)

Programs beat Qwen3-VL-8B on multi-target by +20.41 F1 (+18.13, +22.75), 58.63 against 38.22, and beat their own detector by +2.21 (+0.03, +4.44). On ordinal queries they trail Qwen3-VL-8B by -12.82 (-20.00, -5.64) and a fixed rule by 60.00 points. Research log: E17 entries; report B.3.

### 2.3 Ordinal specification and error taxonomy (E19)

Specification improved one-clause ordinal queries and did not repair two-clause ones. Taxonomy of 40 sampled failures per generator, first applicable code in the order E, N, A, G, D, B, P:

| Generator | G | E | D | N | A | P |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder-7B | 16 | 15 | 7 | 1 | 1 | 0 |
| DeepSeek-Coder-V2-Lite | 22 | 3 | 4 | 9 | 2 | 0 |

DeepSeek read the ordinal word as a fraction in 16 of 40 programs. Codes were proposed by the assistant and confirmed by the student, with no independent second coder (amendment 4). Files: `results/e19/taxonomy/`.

### 2.4 A VLM behind find() (E6, D35)

C-mod passed 100 of 100. C-E6 failed as registered (66.67 percent identical against 80); diagnosed as bf16 coordinate variation with identical pixels, wrapper correct. Stop rule triggered on both arms: on OpenRef 76.5 percent of calls returned one box, noun recall 48 percent against 90 for SAM 3, dev S3 two-clause 30 against 60; on RefCOCO 103 of 103 calls returned one box, first-call referent 71 against 78. Closed at calibration.

### 2.5 Latency (B.4b)

Execution per program 0.52 s legacy, 0.77 s modern. Code generation, amortized: Qwen 1.45 to 1.48 s at batch 8, DeepSeek 1.70 to 1.86 s at batch 2. Single request at batch 1: Qwen 1.41 s (15.2 GB), DeepSeek 2.08 s (30.7 GB). End to end about 2.0 to 2.6 s per query, against a median of 1.15 to 1.54 s for Qwen3-VL-8B answering directly. The two halves come from different datasets, so the sum is an estimate.

### 2.6 Where programs lose (E20, modern RefCOCO testA)

Population of C5-DeepSeek losses: 1,264; control 0 mismatches. Codes: F 601 (47.55 percent; 580 after an empty find at 0.3), R 590, W 43, X 30. The registered prediction "W largest" is falsified. Manual sample of 20: F 7, S 11, V 1, W 1; S above V holds. Counterfactual (post hoc on test): replacing whole-image returns by the B0 box gives 65.23, 60.32, 65.94 for C5-DeepSeek against B0 69.70, 58.35, 71.12.

### 2.7 Unseen val splits (E21, G4 full, E22)

| Split | Program | G4 whole-image rule | G4 full | PropTest-style | Rule and PropTest | Corrected B0 |
|---|---|---|---|---|---|---|
| RefCOCO val (10,834) | 52.21 | 60.94 | 61.69 | 65.49 | 67.07 | 68.52 |
| RefCOCO+ val (10,758) | 44.51 | 53.48 | 54.12 | 53.35 | 54.90 | 53.46 |

| Split | Rule - program | Rule - B0 | G4 full - B0 | PropTest - B0 | Rule - PropTest | Both - B0 |
|---|---|---|---|---|---|---|
| RefCOCO val | +8.73 (+8.13, +9.34) | -7.58 (-8.56, -6.60) | -6.83 (-7.79, -5.87) | -3.03 (-3.69, -2.36) | -4.55 (-5.35, -3.77) | -1.45 (-2.06, -0.83) |
| RefCOCO+ val | +8.97 (+8.34, +9.60) | +0.02 (-0.80, +0.83) | +0.66 (-0.15, +1.45) | -0.11 (-0.71, +0.49) | +0.13 (-0.55, +0.81) | +1.44 (+0.91, +1.98) |

E21: H1 (rule raises accuracy on both) holds; H2 (RefCOCO+ above B0) falsified, the +1.97 on test did not replicate; H3 (RefCOCO below B0) holds. E22: H1 (PropTest raises accuracy on both) holds; H2 (most whole-image returns pass their test) falsified, 15.40 and 19.58 percent pass; H3 (rule beats PropTest on both) falsified. G4 full and the combination are pre-specified and descriptive. PropTest routes 5,731 and 6,267 samples to B0; the rule about one in five. Research log: 2026-11-18 E21 and E22 entries. Jobs 33624, 33625, 33643, 33653 (E21); 33676, 33677 (E22 execution).

### 2.8 Answers to the exit questions

| Roadmap exit question | Answer |
|---|---|
| Does Spec-Guard reach or beat B0? | On RefCOCO+ it reaches B0 only through fallback; on RefCOCO it stays below B0 under every check. Program-only accuracy is below B0 on both |
| Do programs beat Qwen3-VL-8B on ordinal and multi-target queries? | Multi-target yes, +20.41 F1; ordinal no, -12.82 |
| Is program-only accuracy reported? | Yes, for every program number |

---

## 3. Decisions made, and why

Copied to `docs/decisions.md` on 2026-11-18, with a note that entries from 29 October to 17 November had not been copied at the time.

1. **D34 fixed and archived programs re-executed, not regenerated.** Generation is nondeterministic; re-execution isolates the fix.
2. **OpenRef for compositional queries**, restricted to ordinal, multi-target and single-target, with S1 reproduced within 5 points before any comparison.
3. **E6 closed at calibration** when its stop rule triggered on both arms.
4. **G4's whole-image clause operationalised at 1 px tolerance** (spec amendment 2026-11-18) and tested on unseen val with rule and hypotheses fixed before execution (commit 24936b6), because it was found post hoc on test.
5. **PropTest-style baseline as a labelled reimplementation** with the same fallback (D36).
6. **Dropped for Paper 1:** G3, G2's regeneration action, a learned router, the perception-model ablation, Qwen3.6-27B.
7. **Week 8 gate (proposed, supervisor confirmation pending).** The primary row is not met. RefCOCO+ meets the middle row's first condition; RefCOCO meets the backup row; compositional queries split. Paper 1 is a diagnostic paper with a compositional result. The roadmap Section 8 headline "Spec-Guard fixes this" is not supported and will not be claimed.
8. **All research-log and registration text appended by scripted patches with asserts**, after three nano pastes were silently lost.

---

## 4. Deviations added

| D | Summary |
|---|---|
| D34 | ImagePatch crop rows flipped to match the bottom-left origin; all program numbers before 13 November affected; re-executed under E18 |
| D35 | Third tool stack `vlm`: Qwen3-VL-8B behind find() and exists() for E6, frozen S1 prompt and parser, shared locked disk cache |
| D36 | E22 PropTest-style reimplementation: DeepSeek writes tests from a prompt with 10 own examples; API exists, verify_property, best_text_match; fallback to corrected B0 |
| D37 | `execute_refcoco` scores a returned object with non-numeric bounds as the error InvalidPatch; one RefCOCO val sample |

Next deviation number: D38.

---

## 5. Problems found and how they were diagnosed

| Problem | How it was found | Resolution |
|---|---|---|
| Crop rows inverted (D34) | E17 programs cropping the wrong region; synthetic test against the reference implementation | Fixed; E18 re-execution |
| Research log overwritten with a duplicate (commit 726338e) | nano saved to `docs/research_log.md]`, then `cat >>` appended the whole log | Repaired in 1cb7ef2 by keeping the tail after the original line count |
| Three nano pastes never reached their files (E20 entry, D35/D37 headers, E21 pre-registration) | Content checks before commit | Re-added by append patches with notes; scripted patches adopted |
| Commit 20eef0b names a log entry it did not contain | Diff review | Entry committed in 6fa5503 with a note |
| Importing `eval/bare_noun.py` ran its CLI (job 33619) | Job output | Function loaded through the AST |
| Counterfactual crash on two RefCOCOg records with no top-1 prediction | Traceback | Treated as a miss |
| Harness TypeError on a None bound | E21 RefCOCO val job crash | D37 guard; split re-run (33653) |
| `scripts/e6_calibrate.py` never committed | Repository audit | Committed with E22 |
| E15's claim "no decidable rule recovers the headroom" too broad | E20 found the whole-image return outside E15's nine features | Claim scope-limited; 2 November log wording withdrawn |
| `decisions.md` names SAM 3.1 and Depth Anything 3 (2026-10-28) though D25 and D26 record facebook/sam3 and Depth Anything V2 Large | Cross-reading the Phase 2A handover at phase close | Superseding note appended; paper uses the D25 and D26 names |

Guard code equivalence: `src/specguard/guard/checks.py` against `specguard_offline.py`, 38 files, 249,949 programs, 0 differences.

---

## 6. Open items

1. **Supervisor confirmation of the Week 8 gate decision** and the standing questions: final submission date; whether this is the official dissertation; D28 option B; target venue.
2. **Cost of the rule against PropTest.** The rule's advantage is stated as cost (no second generation call). Test-generation time must be read from the E22 generation metadata or measured before the paper states it as a number.
3. **Deployment D1 (`deploy/app.py`) not started.** Roadmap Section 16.7 lists it as a Phase 2B deliverable. Not met.
4. **The combination of rule and PropTest on RefCOCO+** (+1.44, interval above B0) is descriptive. A registered confirmation on RefCOCO+ testA would be needed before any claim.
5. **E19 coding has a single coder.** An independent second coding of the 80 failures would let the paper report agreement.
6. **Modern Yi-Coder cells.** Seven cells never run on the modern stack (about 8 GPU hours). Optional.
7. **Literature check (roadmap Section 18)** before submission. `literature_watch.md` exists both at the repository root and in `docs/`; consolidate.
8. **Progress report.** The Claude Doc is still named "Spec-Guard Phase 2A Progress Report"; its content covers Phase 2B through 18 November.
9. **Project knowledge.** Add this handover; remove `claude/Phase2A_Handover.md` and the duplicate `claude/phase1_handover.md` if still present (roadmap Section 17.2).

---

## 7. Entry conditions for the next phase (Phase 3, Paper 1)

| Condition (roadmap Section 10) | Status |
|---|---|
| Gate decision recorded | Recorded as proposed in `docs/decisions.md`; supervisor confirmation **not met** |
| All tables final and traceable | Met: `results/tables/phase2b_*`, generated from archived JSON with cross-checks |
| Phase 2B deliverables: Spec-Guard code, main, ablation and fallback-rate tables, 20-example error analysis | Met, except the component ablation (offline only) |
| Deployment D1 on images with latency table | Latency met; D1 **not met** |

Phase 3 can start on the paper's analysis sections now. The framing should be confirmed with the supervisor before the introduction is written.

---

## 8. Files changed or created

**Source:** `src/specguard/tools/modern/qwen3vl_find.py` (new), `src/specguard/api/vision_bus.py` (`vlm` stack), `src/specguard/guard/checks.py` (G1, G2, `g4_fires`), `src/specguard/eval/execute_refcoco.py` (VLM cache, D37 guard), image patch crop (D34).

**Scripts:** `openref_execute.py` (`--stack`, `--vlm-cache`), `openref_vlm_pass.py`, `e6_modern_control.py`, `e6_calibrate.py`, `e6_refcoco_calibrate.py`, `test_e6_vlm_find.py`, `latency_profile.py`, `codegen_latency_summary.py`, `codegen_latency_b1.py`, `e20_trace.py`, `e20_fallback_counterfactual.py`, `e21_analyze.py`, `e21_g4full.py`, `proptest_extract.py`, `test_proptest_extract.py`, `proptest_gen.py`, `proptest_exec.py`, `e22_analyze.py`, `test_guard_equivalence.py`, `make_phase2b_tables.py`, `make_phase2b_val_tables.py`; shell: `run_e6_vlm_pass.sh`, `run_e6_refcoco_calib.sh`, `run_e20_trace.sh`, `e21_watch.sh`, `e21b_watch.sh`, `run_e22_gen.sh`, `run_e22_exec.sh`, `run_e7.sh` (vlm env), `run_e17_gen.sh` (batch and outdir), `run_grid_gen_v4.sh` (val counts).

**Configs and prompts:** `configs/e21_cells.txt`, `prompts/proptest_refcoco.prompt`.

**Results:** `results/e6/`, `results/e19/taxonomy/`, `results/e20/`, `results/e21/` (with records), `results/e22/`, `results/latency/`, `results/tables/phase2b_{main,fallback,openref,val}.{md,tex}`.

**Docs:** `docs/experiments.md` (E19 amendments 2 to 4, E6 amendments 2 and 3, E20, E21, E22), `docs/deviations.md` (D34 to D37), `docs/specguard_spec.md` (amendment 2026-11-18), `docs/research_log.md`, `docs/decisions.md` (Phase 2B decisions, Week 8 gate, superseding note), `docs/phase2b_handover.md` (this file).

**Tags in this phase:** `e17-s2s3-frozen`, `e17-s4-frozen`, `d34-fixed`, `e18-registered`, `e19-frozen`; `phase2b-final` to be created.

**Professor-facing report:** Claude Doc, updated 2026-11-18 (B.4d E21, B.4e E22, status, gate).

---

## Addendum, 2026-11-18: cost of the PropTest-style check

Open item 2 is answered from `results/e22/tests_{refcoco,refcoco+}_val_meta.json`. Writing the tests with DeepSeek-Coder-V2-Lite at batch 2 took 10,287.5 s for 10,834 RefCOCO val queries and 14,063.0 s for 10,758 RefCOCO+ val queries: 0.95 and 1.31 s per query, peak 30,268 MiB. Generating the program itself takes 1.70 to 1.86 s per query at batch 2 (OpenRef, B.4b), so the tests add about 51 to 77 percent to generation time; the whole-image rule adds no model call. Caveats: the field is `elapsed_s_this_run`, so a resumed job would undercount; the two timings come from different datasets; the GPU is shared. Research log: 2026-11-18 entry on E22 test-generation cost.

---

## Addendum, 2026-11-19: E23 and the comparison with 2026 systems

E23 (registered 2026-11-18, tag `e23-registered`; result tag `e23-final`, commit 0635589) applied the E22 design to the archived E18 C5-DeepSeek programs on RefCOCO testA (5,657) and RefCOCO+ testA (5,726), the samples of E9, E14 and E20. Control C-E23 passed on both splits; no sample lacked a test. All four hypotheses hold: PropTest - program +11.72 (+10.50, +12.99) and +8.66 (+7.51, +9.82); RefCOCO rule - PropTest -1.47 (-2.55, -0.39); RefCOCO+ both - B0 +2.17 (+1.50, +2.84); RefCOCO both - B0 -0.83 (-1.63, -0.04). The rule was found on testA (E20), as stated at registration, so H3 is a replication with that limitation. The roadmap Section 18 table is `results/tables/phase2b_t7.{md,tex}`: Qwen3-VL-8B end to end is 24.52 to 40.74 points above every program condition on the same samples (the research log's first statement of this range was corrected on 2026-11-19). Gate reading unchanged.

New open items: qualitative figure from archived records with a pre-specified selection rule; independent second coding of the E19 taxonomy by the student, with agreement reported; figures and the study-overview figure committed after the student's visual check.

---

## Addendum, 2026-11-19: E19 second coding and the open items

E19 second coding (amendments 5 and 6; commits 7261e08, ad34676). The assistant that proposed the recorded codes re-coded the 80 coded programs from the blind package. It did not open the recorded codes or the key. This is intra-coder reliability, not inter-coder agreement. Agreement, raw / Cohen's kappa (95 percent bootstrap interval):

- All 80: 73.75 / 0.661 (0.542, 0.776).
- Qwen: 100.0 / 1.0.
- DeepSeek: 47.5 / 0.343 (0.182, 0.506).

All 21 disagreements are DeepSeek. In 17 of them, the recorded code G became N; all 17 are count-slice programs. The disagreement is systematic at the N/G boundary: the definitions do not say whether a single count-based slice is N or G.

Consequence for Paper 1: report N and G jointly for DeepSeek, and state the ambiguity. The finding that DeepSeek replaces grouping by count-based slicing holds under both codings. The recorded codes are unchanged (amendment 5). Research log: 2026-11-19 entry on E19 second coding.

Status of the open items added on 2026-11-19:

- Qualitative figure: committed (selection rule 7cbbbc2, figure d16c4aa).
- Paper figures, study-overview figure and latency table: committed (8bd4e50).
- E19 second coding: done, as an intra-coder check.

Still open: an independent second coder for E19, to be decided with the supervisor. Also open: the supervisor's confirmation of the Week 8 gate, the submission date and the venue.

---

## Addendum, 2026-11-21: E24, the confirmation on untouched testB

E24 was registered on 2026-11-19 (commit b022387, tag e24-registered) before any job. It used RefCOCO testB (5,095) and RefCOCO+ testB (4,889), which no earlier experiment had used (D38). The pipeline was frozen. Three program cells were each scored under four checks. Control C-E24 passed in full. Result: tag e24-final (commit 5a5f4d0). Table: results/tables/phase2b_e24.{md,tex}.

| Condition (C5 DeepSeek) | RefCOCO testB | RefCOCO+ testB |
|---|---|---|
| Program alone | 48.62 | 39.68 |
| Whole-image rule | 55.13 | 46.64 |
| PropTest-style check | 63.67 | 49.11 |
| Spec-Guard (rule and check) | 64.61 | 49.89 |
| Corrected B0 | 67.85 | 49.66 |

Hypotheses:

- H1 (Spec-Guard above PropTest) holds: +0.94 (0.66, 1.25) and +0.78 (0.51, 1.07).
- H2 (above program alone) holds.
- H3 (RefCOCO+ above B0) is falsified: +0.22 (-0.60, +1.07).
- H4 (RefCOCO below B0) holds: -3.24.
- H6 (H1 with Qwen2.5-Coder-7B) holds: +0.77 and +0.90.
- H7 (accepted programs above all programs) holds: +21.96 and +19.39.
- H8 (accepted program above B0 on RefCOCO+) is falsified.
- H5 is degenerate. DeepSeek C1 produced no correct program (D19), so E24 gives no ablation of the specification. This should have been caught when the design was written.

Reading. The method claim holds once, on untouched data, with two generators. The gain over the PropTest-style check is small: 0.8 to 0.9 points. Spec-Guard reaches B0 on RefCOCO+ and does not beat the detector anywhere. Under the registered decision rule, Paper 1 is proposed as diagnosis plus method (docs/decisions.md, 2026-11-21; supervisor confirmation pending).

Operational. Root cancelled jobs 33779, 33783 and 33793 (Qwen generation, 25 shards, each at programs 729 to 736) and job 33821 (execution). The watcher (scripts/e24_watch.sh, v3 at 51 shards, commit bb137bc) reran them without any change in content. The cause is to be asked of the HPC administrators.

Open after E24:

- E25, the grouping primitive for ordinal composition, is drafted and not registered. It would give the paper a second method contribution.
- An independent second coder for E19.
- Supervisor decisions: gate, venue (ACL 2027 ARR proposed against the roadmap's workshop or ICVGIP), date and topic.
- Deployment D1.
- The Section 18 literature check, including arXiv 2606.13156, read before citing.

## Addendum, 2026-11-21: E25 (grouping primitive), D39 and E27 (robustness to phrasing)

**Date:** 2026-11-21   **Chat:** Phase 2B continuation   **Repository tags:** e25-registered, e25-frozen, e25-final, e27-registered, e27-frozen, e27-final (HEAD e6439a5)

### 1. What was done
- E25 registered (e5e08a0), dev control (ead1803, tag e25-frozen), test run once, closed (4d43183, tag e25-final). New API module src/specguard/api/grouping.py (group_lines, order_from), prompt C5-G (prompts/api_depth_desc_c5g.prompt, sha256 prefix 99679822490b), executor flag --primitives grouping (default unchanged).
- D39: post hoc, descriptive stratification of E25 two-clause samples by grid regularity, template type and index binding (scripts/e25_stratify.py, results/e25/d39_stratification.json).
- E27 registered (24174fc), dev control and amendment 1 (606fcff, tag e27-frozen), test run once, closed (e6439a5, tag e27-final). Deterministic paraphrase grammar (scripts/e27_paraphrase.py), new baseline S3-N (prompts/e27_normalise.prompt, scripts/e27_normalise.py, scripts/e27_rule.py), option --manifest for openref_codegen.py, openref_execute.py and openref_qwen3vl.py (defaults unchanged).
- Progress report (Claude Docs) extended: B.4i, B.4j, Master comparison (Tables M1 to M5, published 2026 rows from OpenRef arXiv 2605.25706 and EGM arXiv 2601.13633), Contribution register (R1 to R8, K-7).

### 2. Final results
E25 (OpenRef test, 1,681 samples; paired bootstrap over samples, 10,000 draws, seed 4; jobs 33849, 33850). Control C-E25 passed.
- Qwen2.5-Coder-7B, C5-G against C5-O: two-clause 69.54 against 4.64, +64.90 (56.95, 72.85); ordinal 71.28, +44.62 (35.90, 53.33) over Qwen3-VL-8B (S1), -2.56 (-7.18, +2.05) against the rule S3; multi -1.01; single +2.19 (0.91, 3.57).
- DeepSeek-Coder-V2-Lite: two-clause 38.48 against 6.62, +31.85 (23.85, 40.02); single -2.43 (-3.61, -1.40).
- H1 to H4 and H6 hold; H5 falsified (program not distinguishable from the rule).
- D39: regular grids, Qwen 89.42 against 92.31 for S3; irregular, 36.00 against 48.00. Qwen groups rows first on column templates (transposed reading, exact only on regular grids); DeepSeek binds indices to the wrong clause in 119 of 123 column programs.

E27 (192 OpenRef test ordinal samples x template P0 and paraphrases P1 to P4; unit the sample; jobs 33859, 33860, 33871, 33872). Control C-E27 passed.
- Paraphrase F1 (P0): C5-G Qwen 54.17 (71.88); C5-G DeepSeek 41.71 (43.47); S1 41.93 (26.04); S3 0.00 (75.00); S3-N 74.09 (75.00).
- H1 holds +54.17 (48.70, 59.64); H2 falsified -17.71 (-23.18, -12.37); H3 holds +12.24 (5.73, 18.75); H4 holds; H5 holds +41.71.
- No direction predicted: C5-G Qwen minus S3-N on paraphrases -19.92 (-24.22, -15.76); S3-N paraphrase minus P0 -0.91 (-2.47, +0.26). Descriptive: S1 paraphrase minus P0 +15.89 (9.77, 22.14).
- The program's loss is all on two-clause expressions (70.20 to 47.68); one-clause unchanged (78.05).
Research log entries 2026-11-21 (E25, E27); docs/experiments.md (E25 result, E27 result, E27 amendment 1); tables results/tables/phase2b_e25.{md,tex}, phase2b_e27.{md,tex}.

### 3. Decisions made, and why
- E25 design: one primitive chosen from the registered E19 taxonomy, implementing S3's grouping with E17 dev settings (alpha 0.3, duplicate IoU 0.5); nothing tuned for E25. Reason: a causal test of the diagnosis, in contrast to tool libraries grown by agent search (VADAR CVPR 2025; Transductive Visual Programming ICLR 2026; EvoSpatial arXiv 2610.16679).
- E25 dev outcome (Qwen 12 of 20 side matches) did not change the prompt: tuning on dev after seeing mechanism counts would weaken the test.
- E27 baseline S3-N added at registration so that the comparison is against the strongest fair alternative; the normaliser is told the target format, the program is not (favours the baseline).
- E27 amendment 1 (before the freeze): S3-N reads clauses in either order, because dev lines had correct content in the paraphrase's order. Conservative for every hypothesis.
- Reading recorded: for ordinal queries, an LLM constrained to a specified format with a decidable parser is more robust than free program generation; programs keep their advantage on multi-target and over the VLM. Paper 1 framing proposed: specification-constrained parsing where a format exists, guarded programs where it does not (to be confirmed by E28 and the supervisor).

### 4. Deviations added
- D39: E25 post hoc stratification (descriptive only; no registered outcome changed). Next free number: D40.

### 5. Problems found and how they were diagnosed
- E25 registered descriptive "first group_lines side matches" gave 27 of 150 for Qwen with high F1. A regex defect was suspected and rejected by inspecting program text: Qwen transposes the decomposition on column templates. Recorded as D39.
- A progress-report line quoted 37.04 as Qwen's row-template F1; it was the F1 of side-matching programs. Corrected to 35.71 from the D39 file.
- E27 analysis was first started before job 33871 finished; it stopped at the missing file before writing anything; its control (a) regenerated the manifest identically. Re-run after all jobs.
- E27 dev: the normaliser's clause order made 14 of 40 P1 and 30 of 40 P3 lines unreadable by the E17 parser; fixed by amendment 1 before the freeze.
- Upload paths: packages landed in the repository root; duplicate copies were moved to ~/e25close/stray_copies, nothing deleted.

### 6. Open items
- E28 (proposed, not registered): decidable router. If the normaliser's line parses (E17 parser with amendment 1 reading), execute a deterministic program built from the template (group_lines, order_from) with live SAM 3; otherwise run the C5-G program. Evaluate on all 1,681 OpenRef test samples (template phrasing) and the 960 E27 rows. Removes the E27 caveat that S3 and S3-N used archived template-noun candidates. Reuses frozen C5-G outputs where the route is the program. Hypotheses to write before any job: router not below C5-G in any category; router above Qwen3-VL-8B on ordinal and multi-target; report router against S3-N on ordinals.
- Independent second coder for the E19 taxonomy.
- Supervisor confirmation of the gate (diagnosis plus method) and of the reframing above; venue proposal ACL 2027 ARR (4 January 2027) unchanged.
- Section 18 literature check before Phase 3, including arXiv 2606.13156; deployment D1; ask the HPC administrators about root cancellations during E24.

### 7. Entry conditions for the next step
E28 registration: met (all inputs archived and tagged; next deviation D40). Phase 3 (Paper 1): evidence sufficient for a method paper once E28 is run or explicitly deferred; supervisor decision pending.

### 8. Files changed or created
src/specguard/api/grouping.py; prompts/api_depth_desc_c5g.prompt, prompts/e27_normalise.prompt; scripts/test_e25_grouping.py, make_c5g_prompt.py, e25_analyze.py, run_e25.sh, e25_dev_check.py, e25_stratify.py, make_e25_table.py, e27_paraphrase.py, e27_normalise.py, e27_rule.py, e27_dev_check.py, e27_analyze.py, run_e27.sh, make_e27_table.py; modified scripts/openref_execute.py (--primitives, --manifest), openref_codegen.py and openref_qwen3vl.py (--manifest); eval/sample_ids/openref_e27_{dev,test}.jsonl; results/e25/*, results/e27/*, results/tables/phase2b_e25.*, phase2b_e27.*; docs/experiments.md, deviations.md (D39), research_log.md, phase2b_handover.md (this addendum).

## Addendum, 2026-11-21 (evening): E28, the decidable router

**Date:** 2026-11-21   **Chat:** Phase 2B continuation   **Repository tags:** e28-registered (265c8c7), e28-frozen (8640e05), e28-final (3b0e5c2)

### 1. What was done
E28 registered before any job; dev control (job 33884); amendment 1 before the freeze; test run once (job 33887); closed. New scripts e28_manifest.py, e28_route.py (route and template programs, query-preservation check), test_e28_template.py, run_e28.sh, e28_dev_check.py, e28_analyze.py, make_e28_table.py. Manifests eval/sample_ids/openref_e28_{dev,test}.jsonl.

### 2. Final results (OpenRef test; paired bootstrap over samples, 10,000 draws, seed 4)
Control C-E28 passed in every part (live template path equals archived S3 on 192 of 192).
F1, router / C5-G Qwen / Qwen3-VL-8B: ordinal 74.87 / 71.28 / 26.67; paraphrased ordinal 74.61 / 54.17 / 41.93; multi 58.30 / 58.40 / 38.22; single 69.11 / 69.11 / 74.49; all 1,681 rows 63.45 / 63.10 / 47.73.
H1 +20.44 (16.41, 24.61); H2 -0.10 and 0.00; H3 +48.21 (39.49, 56.41) and +32.68 (25.00, 40.23); H4 +20.07 (17.68, 22.48); H5 +15.72 (13.48, 17.93): all hold.
No direction: router minus S3-N +0.52 (-0.26, +1.82); router minus Qwen3-VL-8B on single -5.38 (-9.48, -1.20).
Router as registered (no query-preservation check): multi -24.24 and single -8.28 against C5-G; overall -0.81 against Qwen3-VL-8B.
Oracle upper bound (not an accuracy): 65.12 overall, 75.91 on paraphrased ordinals. Latency per row (descriptive): normaliser 0.132 s, template 0.870 s, C5-G 1.232 + 0.826 s, Qwen3-VL-8B 2.493 s.
Research log 2026-11-21 (E28); docs/experiments.md (E28 registration, amendment 1, result); tables results/tables/phase2b_e28.{md,tex}.

### 3. Decisions made, and why
- Route decided only from the normaliser's output, so it is decidable without the answer.
- Amendment 1 (before the freeze): query-preservation check, because the dev control showed the normaliser inventing "from left {first}" for 29 of 50 multi and 26 of 50 single expressions. The router as registered is still scored and reported; it doubles as an ablation of the check.
- Proposed Paper 1 framing (supervisor to confirm): diagnosis; decidable checks confirmed against a published method (E24); specification-constrained parsing with a query-preservation check, else a guarded program, as one decidable router (E28).

### 4. Deviations added
None. E28 amendment 1 is recorded in docs/experiments.md. Next deviation number: D40.

### 5. Problems found and how they were diagnosed
- Normaliser misroutes on dev (above); fixed by amendment 1.
- The first test analysis was interrupted by hand during the bootstrap (pure Python, about 4 minutes), before anything was written; re-run in the background with stdout archived.

### 6. Open items
Independent second coder for the E19 taxonomy; Section 18 literature check before Phase 3 (including arXiv 2606.13156); supervisor confirmation of the gate and framing; deployment D1 (the router uses the same src/specguard code and can serve the demo); HPC administrators on the E24 root cancellations. Optional strengthening for Paper 1: DeepSeek as a second program generator in the router, and a second compositional benchmark.

### 7. Entry conditions for Phase 3 (Paper 1)
Evidence: met for a method paper, pending the supervisor's decision and the literature check.

### 8. Files changed or created
scripts/e28_manifest.py, e28_route.py, test_e28_template.py, run_e28.sh, e28_dev_check.py, e28_analyze.py, make_e28_table.py; eval/sample_ids/openref_e28_{dev,test}.jsonl; results/e28/*; results/tables/phase2b_e28.*; docs/experiments.md, docs/research_log.md, docs/phase2b_handover.md (this addendum).

---

## Phase 2B Final Handover - E29, deployment D1, literature check, E30 to E33, analyses A1 and A2, Phase 2B close

**Date:** 2026-11-23   **Chat:** Phase 2B continuation and D1   **Repository:** `main` de0897a (E31 to E33 results); branch `d1-ui` 89a9dd0 (analyses A1, A2, figures; to be merged into `main`)   **Tags:** e29-registered, d1-live (57ddcee), e30-e31-registered, e30-final, e31-e33-registered, e31-final, e32-final, e33-final; phase2b-final to be created on `main` after the merge

### 1. What was done
- E29: the E28 router with DeepSeek-Coder-V2-Lite on route P (offline, archived inputs); registered a872d10, result 5f43d47.
- Deployment D1 (roadmap Section 16): FastAPI service with a custom interface, live on the cluster through an SSH tunnel; same `src/specguard` code as the experiments; start-up reproduction controls; RefCOCO and OpenRef parity and latency benches; public static showcase on GitHub Pages (mdhumayun7/spec-guard-demo) and a Hugging Face Space (humayunrahi739/spec-guard) with 48 runs recorded from the live service.
- D25 revision: every modern-stack run used facebook/sam3, not facebook/sam3.1 (eee08f7); facebook/sam3 licence recorded (61e3d24).
- Literature check (roadmap Section 18), 22 November: arXiv 2606.13156, VisualCoding (2610.14403), PROVE (2610.32440), VGE (2611.22625, read in full); docs/literature_watch.md; Table M4 of the progress report.
- E30 to E33 and E31 amendment 1: two 2026 comparison benchmarks (gRefCOCO, Ref-Adv-s), a combination rule, and a prompt control; D40.
- Post hoc analyses A1 and A2 (descriptive) and three paper figures from archived JSON.
- Cluster housekeeping: 43 loose files of this project moved from the home folder into Dessertation/archive_home_2026-11-22/; nothing deleted.

### 2. Final results (95% intervals; details in docs/experiments.md and docs/research_log.md)
- E29: router with DeepSeek on route P 63.71 against 63.45 with Qwen (not distinguishable) and 47.73 for Qwen3-VL-8B, all OpenRef template rows. H1 to H4 hold.
- D1 controls: 77 of 77 start-up reproductions; RefCOCO parity (job 33913) execution 50 of 50, B0 50 of 50, regenerated programs 38 of 50 and decisions 47 of 50 (D28); OpenRef bench (code 726f184) route 100 of 100, route-T boxes 50 of 50, normaliser 92 of 100; latency 2,957 / 2,114 ms mean / median; peak 40,950 MiB.
- E30, gRefCOCO testA (19,200; jobs 33936, 33937), router against Qwen3-VL-8B (S1): sample F1 43.14 against 53.08 (H3 falsified, -9.94); no-target accuracy 30.69 against 0.72 (H1 holds, +29.97, +28.54 to +31.44); multiple-target F1 43.91 against 53.28 (H2 falsified). testB (16,063; jobs 33946, 33948) repeats the pattern (no-target +27.67).
- E32, confirmation sample of 4,000 untouched gRefCOCO train expressions (job 33950): rule C 51.00 against Qwen3-VL-8B 55.19; H1 falsified (-4.20, -5.25 to -3.17); H2 holds (+13.85 over the router).
- E33, prompt allowing an empty answer (S1E; jobs 33951/33970, 33974, 33975): on testA the router stays above S1E on no-target accuracy (H1, +17.63, +16.11 to +19.22); S1E rejects more than S1 (H2, +12.34) at no cost where a target exists (+0.52 target-present F1). S1E is the strongest same-run system: F1 56.34 (testA), 58.81 (confirmation sample).
- E31, Ref-Adv-s (1,142; jobs 33978, 33986, 33989, 33990): Spec-Guard 32.31, program 25.48, B0 29.68, Qwen3-VL-8B 57.09 (Acc@0.5). H1 holds (+6.83, +4.12 to +9.63); H2 holds (+24.78, expected); Spec-Guard minus B0 +2.63 (+1.40 to +3.94).
- A1 (post hoc): 26 to 41% of the router's false rejections are programs that raised an error; no signal available without a new model beats S1E even in-sample (disagreement AUROC 0.63 to 0.67; "clean empty" rule 56.23 against 56.34 on testA). A2: programs accepted by both Spec-Guard checks are correct 70.58% (RefCOCO testB, 40.3% coverage), 59.07% (RefCOCO+ testB, 33.5%) and 45.03% (Ref-Adv-s, 13.2%), against 48.62, 39.68 and 25.48 for all programs.

### 3. Decisions made (copied to docs/decisions.md)
- E32 confirmed on a train sample, not on gRefCOCO val, because val holds no single-target expression.
- E34 (a calibrated rejection rule over the VLM) not registered, because A1 showed no available signal improves on S1E even in-sample.
- S1E becomes the main VLM baseline of Paper 1 (strongest same-run system).
- Paper 1 framing proposed: diagnosis plus decidable checks, with selective prediction (accepted-program accuracy) as the central figure and no claim of beating 2026 VLMs; supervisor confirmation pending.

### 4. Deviations added
- D40: gRefCOCO and Ref-Adv-s beyond the roadmap (E30, E31). D25 revision (2026-11-22). Next deviation: D41.

### 5. Problems found and how they were diagnosed
- docs/deviations.md D25 named SAM 3.1 although every run used facebook/sam3: checked against the wrapper's first commit, the job scripts and the E8 record; revision appended.
- Ref-Adv-s manifest check stopped at row 432: pixel box and 0-1000 copy differ by up to 2.40 units through rounding; amendment 1 (tolerance 2.5, clip) before any job.
- gRefCOCO val has no single-target expression: found by counting before E32 was registered; confirmation moved to a train sample.
- A watcher restarted under a new job-name scheme submitted a duplicate shard (33940); cancelled while pending, nothing written. E31 jobs cancelled on node1 while the other user of the account waited for the node; resumed from their files.
- A rebase of already-pushed `main` commits made `main` diverge; repaired by resetting to origin/main and merging (no history rewritten). Standing rule: merge origin/d1-ui into main, never rebase.
- The first public export was 1.4 GB (full-size images); reduced copies fixed it.

### 6. Open items
- Supervisor confirmation of the gate, the framing and the venue (ACL 2027 ARR, 4 January 2027, proposed).
- Paper figures still to make: study overview, cost against accuracy, qualitative examples chosen by a rule fixed in advance.
- Backup screen recording of one live walkthrough (roadmap 16.7: demo video for Paper 1 supplementary material).
- Merge d1-ui into main (A1, A2, figures) and tag phase2b-final.
- Disk: 490 of 500 GB used on the shared account; any cleanup per roadmap 15.4 and agreed with the other user.
- Project knowledge: add this handover; remove claude/Phase2A_Handover.md and the duplicate claude/phase1_handover.md (roadmap 17.2).
- Calibrated rejection remains an open research gap (A1); a new signal would need its own registration and development data.

### 7. Entry conditions for Phase 3 (Paper 1)
| Condition | Status |
|---|---|
| All tables final and traceable to archived JSON | Met |
| Deployment D1 on images with latency table | Met |
| Literature check (Section 18) before writing | Met (22 November; re-run before submission) |
| Comparison with 2026 systems on the same samples (Section 18) | Met: Qwen3-VL-8B with S1 and S1E on every benchmark; published 2026 numbers labelled not same-run |
| Gate decision and framing confirmed by the supervisor | Not met |

### 8. Files changed or created (since the 21 November addendum)
deploy/ (app, pipeline, refcoco, results, bench, static interface, export_static.py, record_runs.py, pages/); configs/deploy.yaml, configs/recorded_runs.yaml; scripts/e30_e31_manifest.py, e30_e31_run.py, e30_e31_analyze.py, run_e30_e31.sh, e30_watch.sh, e30_after_testA.sh, make_e30_table.py, e32_manifests.py, e33_vlm_prompt.py, run_e33.sh, e32_e33_analyze.py, e31_e33_watch.sh, make_e31_e33_tables.py, a1_a2_analysis.py, make_paper_figures.py; eval/sample_ids/e30_grefcoco_{testA,testB,val}.jsonl, e31_refadv_s.jsonl, e32_grefcoco_conf.jsonl; results/deploy/, results/e30 to e33/, results/analysis/a1_a2.json, results/figures/, results/tables/{d1_latency,d1_refcoco_parity,e30,e31,e32_e33}.md; docs/experiments.md, deviations.md (D25 revision, D40), licences.md, literature_watch.md, decisions.md, research_log.md, phase2b_handover.md (this section).

## Addendum, 2026-11-23 (night): paper material, limits L8 to L10, merge and tag

**Repository:** `main` = `d1-ui` (fast-forward on the cluster; e8a8f4d, qualitative figure v2 rendered). **Tag:** `phase2b-complete` on the final Phase 2B commit. The earlier tag `phase2b-final` (732123f) marks the first Phase 2B close, before E25 to E33, and is kept unchanged.

- Paper checklist (ten items) checked against the record; the separate doc "Spec-Guard Paper 1 writing checklist" holds the status and pointers.
- Consolidated: docs/paper_setup.md (setup; one dataset table, 95,415 test, validation and confirmation rows across six benchmarks; reproducibility map from every table and figure to its script and source).
- Figures: fig_router (router half of the study overview), fig_cost_accuracy (descriptive, post hoc), fig_qualitative_v2 (rule committed first, 31589b5; selection then render on the cluster; S1E drawn dashed after the first render so that an identical S1 box stays visible, selection unchanged).
- Reproducibility gap closed: the script for fig_gap, fig_rescue, fig_val, fig_openref and the latency table had been overwritten in 89a9dd0; restored from 8bd4e50 as scripts/make_paper_figures_e23.py (62 cross-checks pass; tables and captions byte-identical).
- New limits in docs/paper1_evidence.md:
  - L8: not cheaper per query than an 8B VLM. Median s per query on the same rows: router 1.84 against Qwen3-VL-8B 1.10 (gRefCOCO testA); Spec-Guard 7.25 against 1.42, B0 0.60 (Ref-Adv-s). Claim 12 narrowed to "training-free, one GPU, cost measured".
  - L9 (Note A, with claim 5): on RefCOCO testB, B0 is 78.62% on the rows whose program the checks accept, against 70.58% for those programs, -8.04 (-10.15, -5.91); RefCOCO+ +0.67 (-1.79, 3.26). The checks select easier rows.
  - L10 (Note B, with claim 10): router over S1E on no-target accuracy +17.63 on testA but +3.85 (1.15, 6.54) on the untouched confirmation sample.

Open items now: supervisor confirmation (framing, gate, venue ACL 2027 ARR, 4 January 2027); licences of gRefCOCO, Ref-Adv-s and REFER annotations; literature search repeated before submission; backup walkthrough video; disk cleanup with the other user; project knowledge cleanup (claude/Phase2A_Handover.md, claude/phase1_handover.md).

Entry conditions for Phase 3: all met except the supervisor's confirmation.

## Addendum, 2026-11-23 (late night): walkthrough figures and the figure audit

- Pipeline walkthrough figures (fig_walkthrough_router, fig_walkthrough_specguard): four cases fixed by a rule
  committed before the run (0fe8aa1); job 33992 logged every perception call; route and answer equal the
  archived runs on all four; grouping recomputed from the log returns the recorded answer. Illustrative only.
- Figure audit (docs/figure_audit.md): Type 3 fonts removed; every figure sized for the ACL page with text of
  about 6 pt or more; risk-coverage redrawn as operating points; qualitative figures resized and re-rendered on
  the cluster. Two errors found and fixed while building the walkthrough figures (a character dropped by code
  wrapping; grey placeholder panels in the first cluster render), each now guarded by a check.
- Open for Phase 3: redesign fig_architecture (predates the router) as the paper's overview figure.
- Repository: main = d1-ui at 5ae3128. Tag phase2b-complete stays on 6c3a9b4 (close of the research work).

## Addendum, 2026-11-24: demo site and the three deployments

- Findings page (9e73624): a four-step walkthrough of three real runs (route T, Spec-Guard accepts, Spec-Guard
  falls back) from results/walkthrough/walkthrough.json; gRefCOCO by number of targets; Ref-Adv-s by subset and
  IoU threshold; acceptance against coverage with Note A; cost; the 16 registered hypotheses with post hoc
  flags; the limits; the public paper figures. Every number is read from archived JSON by
  results.phase2b_summary(). Published 2026 numbers (VGE arXiv 2611.22625 Table 1(a); Ref-Adv repository
  table, ICLR 2026) are drawn on the all-rows group only and labelled as other runs. Figures showing gRefCOCO
  or Ref-Adv-s images are not published (D40).
- About page (71745cb): researcher (MD Humayun, P25IS016) and supervisor (Prof. Mukesh A. Zaveri, details from
  svnit.ac.in/maz, no phone number) with photographs; credit line on the Overview; full institute name in the
  footer. Horizontal overflow at phone width fixed on the Results and About pages.
- Deployed from 71745cb: static export (8948 files, 857 MiB); GitHub Pages, spec-guard-demo commit 0449e40;
  Hugging Face Space humayunrahi739/spec-guard (upload_folder with a fine-grained write token passed for the
  one command; the token stored on the shared account is read-only). Live service started on node1 and
  stopped; it is started again for the evaluation (deploy/README.md, presenting order).
- Research log entry: f01af7d.
- Open: check both public URLs in a browser; supervisor to see the About page; delete the one-off HF token;
  rehearse the live demo.
