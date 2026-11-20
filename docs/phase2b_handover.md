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
