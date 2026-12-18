
# Decisions

Append-only. Each entry gives the date, the decision, its basis and its status.

## 2026-10-13 - Yi-Coder-9B full C1 to C5 grid on RefCOCO and RefCOCO+ testA
Decision: run Yi-Coder-9B-Chat under all five conditions on both testA splits (nine cells added to the existing C4 RefCOCO+ cell).
Basis: a third generator for the generator-dependence analysis, with the same prompts and the same 320-token limit as Qwen2.5-Coder-7B and DeepSeek-Coder-V2-Lite.
Status: done. Generation jobs 32327 and 32414, execution jobs 32722 and 32724.

## 2026-10-24 - Shared-node runs accepted
Decision: two jobs of the same kind may share a node when their shards fit. The gpumem peaks of such jobs are combined by the pgrep-based logger and are not used for sizing.
Jobs affected: 32722 with 32724 (execution, node2); 32733 with 32736 (generation, node2, from 2026-10-25 15:24 onward). The shard monitor cancelled none of them.
Follow-up: per-job logger (scontrol listpids) before Phase 2A.

## 2026-10-25 - Best generator: DeepSeek-Coder-V2-Lite
Basis: C5 cross-generator paired statistics with ref_id cluster confidence intervals. RefCOCO: DeepSeek minus Qwen +2.85 (1.68, 4.01), DeepSeek minus Yi +3.43 (2.26, 4.58). RefCOCO+: none of the three pairs is significant. Files: results/phase1_stats/*_c5_vs_*_c5_*.json.
Status: recorded.

## 2026-10-25 - testB omitted and RefCOCOg on a reduced grid
See deviation D23.
Status: recommended; supervisor confirmation pending.

## 2026-10-25 - RefCOCOg annotation source
See deviation D24.
Status: done and validated.

## 2026-10-25 - Bare-noun statistic definition
Decision: count find() calls whose first argument is a string literal, using the AST of programs that parse; report the single-word share and the mean number of words.
Basis: this reproduces the logged single-word shares for C4 RefCOCO+ (Yi 94.5, Qwen 96.3, DeepSeek 85.9). The call count differs from the logged 6698 for Yi (AST 6644); the method behind the earlier count was not archived. Files: eval/bare_noun.py, results/phase1_stats/bare_noun.json.

## 2026-10-25 - Spatial partition source
Decision: subset accuracy uses the codegen_analysis lexicon applied to the query text (validated under D22). RefCOCOg test: 3453 of 9602 queries are spatial. The exp/make_programs.py flag (bare "next") differs on 4 RefCOCOg queries, so B0 summary files report 3457.

## 2026-10-25 - Edge-device target
Decision recommended: replace the edge-device target by measured latency and peak memory on the server GPU.
Status: supervisor confirmation pending.

## 2026-10-27 - No repair of unparseable programs
Decision: programs that fail to parse are scored as invalid under the pre-registered rule; no automatic repair is applied. The categories of the DeepSeek C2 RefCOCOg parse failures (unclosed fence, helper stub, incomplete code after preamble removal) are recorded in the research log and the D19 addendum.

## 2026-10-27 - Working decisions adopted
D23 (testB omitted, reduced RefCOCOg grid) and the replacement of the edge-device target by measured latency and peak memory on the server GPU are adopted as working decisions. The supervisor is informed by email; open questions to the supervisor: final submission date and official dissertation topic.

## 2026-10-28 - Modern detector: SAM 3.1 rather than SAM 3
Decision: use SAM 3.1 (facebook/sam3.1) as the modern-stack detector throughout, including the video track if it runs. Recorded as D25.
Basis: SAM 3.1 was released on 2026-03-27 as a drop-in replacement for SAM 3, after the roadmap was written. Its reported gains are on video throughput rather than image accuracy, so no image-side advantage is claimed, but adopting it now avoids repeating E7 on a second detector in Phase 3. Gated access was requested and granted on 2026-10-28. Licence: SAM License, 19 November 2025, verified from the LICENSE file in the downloaded repository; not an OSI licence.

## 2026-10-28 - Modern depth model: Depth Anything 3 Mono Large
Decision: use DA3MONO-LARGE in place of Depth Anything V2. Recorded as D26.
Basis: Depth Anything 3 (arXiv:2511.10647, 2025-11-14) reports outperforming Depth Anything V2 on monocular depth and predicts depth directly rather than disparity, which removes the class of sign-convention error that required a correction for MiDaS in the legacy stack. Same size class (0.3B) and declared Apache 2.0. Affects C3, C4 and C5 only.

## 2026-10-28 - E7 generator coverage
Decision: on the modern stack, run Qwen2.5-Coder-7B and DeepSeek-Coder-V2-Lite on the full C1 to C5 and B0 grid across all three datasets, and Yi-Coder-9B on C1, C2 and C5 on RefCOCO testA only. Recorded as D27.
Basis: Yi was the only Phase 1 generator with a non-zero C1 on testA and had the smallest C4 to C5 gains, so those cells are where a generator-dependent effect would show. Retaining three conditions preserves the cross-generator check at about 15 percent extra compute, which the two-job queue limit makes material. Yi weights are kept until E7 is archived, then removed under the roadmap Section 15.4 rule.

## 2026-10-28 - Storage cleanup scope
Decision: in the shared hf_cache, remove only models belonging to this project. OpenCoder-8B-Instruct was removed (15 GB); models not in the Phase 1 inventory are left untouched regardless of apparent relevance.
Basis: the cache is shared with another student on the same account. OpenCoder was never run in Phase 1 and is required by no remaining phase. Yi-Coder, CLIP ViT-L/14 and MiDaS are retained until E7 is archived, since E7 is itself the legacy-stack run.

## 2026-11-18 - Note on missing entries
Decisions taken between 29 October and 17 November were recorded in the research log, the deviation
register and the Phase 2A handover, but were not copied here at the time. The Phase 2B decisions are
copied below at the close of the phase. Earlier entries are unchanged.

## 2026-11-18 - Phase 2B decisions (recorded at phase close)
- Crop defect fixed to match the reference implementation and all archived programs re-executed rather
  than regenerated (D34, E18). Basis: generation is nondeterministic; re-execution isolates the fix.
- Spec-Guard evaluated offline against the corrected baseline before any online build (B0 per D33).
- OpenRef chosen for compositional queries, restricted to ordinal, multi-target and single-target; S1
  reproduced within 5 points before any comparison (E17 control).
- E6 run with Qwen3-VL-8B behind find() and exists() and closed at calibration when its stop rule
  triggered on both arms (D35).
- G4's whole-image clause operationalised at 1 px tolerance (spec amendment 2026-11-18) and tested on
  unseen val splits with the rule and hypotheses fixed before execution (E21, commit 24936b6). Basis:
  the rule was found post hoc on test in E20.
- PropTest-style baseline implemented as a labelled reimplementation with the same fallback to
  corrected B0 (E22, D36). Returned objects with non-numeric bounds are scored as errors (D37).
- Dropped for Paper 1: G3, G2's regeneration action, a learned router, the perception-model ablation
  and Qwen3.6-27B. Basis: none can change the gate outcome, or the model does not fit the quota.

## 2026-11-18 - Week 8 gate
Question (roadmap Section 10): does Spec-Guard reach or beat B0 on RefCOCO and RefCOCO+, and do
programs beat Qwen3-VL-8B on ordinal and multi-target queries?
Evidence, unseen val splits (E21 and E22, registered; results/tables/phase2b_val.md):
- Program alone is below B0 on both splits: 52.21 against 68.52, 44.51 against 53.46.
- G4 whole-image rule - B0: -7.58 (-8.56, -6.60) on RefCOCO, +0.02 (-0.80, +0.83) on RefCOCO+.
  Full G4 - B0: -6.83 (-7.79, -5.87) and +0.66 (-0.15, +1.45).
- PropTest-style with the same fallback - B0: -3.03 (-3.69, -2.36) and -0.11 (-0.71, +0.49).
  Rule and PropTest combined (descriptive): -1.45 (-2.06, -0.83) and +1.44 (+0.91, +1.98).
- OpenRef test (E17): programs beat Qwen3-VL-8B on multi-target by +20.41 (+18.13, +22.75) and
  trail it on ordinal by -12.82 (-20.00, -5.64); specification did not repair two-clause ordinal
  queries (E19).
Outcome against the roadmap table: the primary row is not met. On RefCOCO+ the middle row's first
condition holds (B0 is reached only through fallback); on RefCOCO the backup row holds (below B0
under every check). On compositional queries programs win on multi-target and lose on ordinal.
Decision (proposed): Paper 1 is a diagnostic paper with a compositional result. Its claims: programs
lose to the detector they call; on the modern stack most of that loss is the whole-image fallback,
which a one-line rule or a PropTest-style test recovers by about 9 to 13 points without exceeding
the detector on RefCOCO; specification helps where a 2026 VLM fails; programs win on multi-target
and fail on ordinal composition; a 2026 VLM is not a drop-in find(). The roadmap Section 8 headline
"Spec-Guard fixes this" is not supported and will not be claimed.
Status: proposed; supervisor confirmation pending.

## 2026-11-18 - Superseded entries of 2026-10-28
The entries "Modern detector: SAM 3.1 rather than SAM 3" and "Modern depth model: Depth Anything 3
Mono Large" were superseded by deviations D25 and D26: the models used in every run are
facebook/sam3 and Depth Anything V2 Large (docs/deviations.md). The original entries are kept
unchanged. Papers and reports use the D25 and D26 names.

## 2026-11-21 - Week 8 gate, updated after E24
Question: does the method claim hold on data the whole-image rule was not derived from?
Evidence, from E24 (registered 2026-11-19 before any job; untouched RefCOCO and RefCOCO+ testB;
results/tables/phase2b_e24.md). Control C-E24 passed.
- Spec-Guard - PropTest-style check: +0.94 (0.66, 1.25) and +0.78 (0.51, 1.07) with DeepSeek, and
  +0.77 (0.49, 1.06) and +0.90 (0.59, 1.21) with Qwen2.5-Coder-7B (H1, H6).
- Spec-Guard - program alone: +16.00 and +10.21 (H2).
- Spec-Guard - B0: -3.24 (-4.13, -2.38) on RefCOCO (H4) and +0.22 (-0.60, +1.07) on RefCOCO+ (H3
  falsified).
- The checks select better programs: accepted minus all programs, +21.96 and +19.39 (H7). On the
  accepted samples, the program does not beat B0 (H8 falsified).
- E24 gives no ablation of the specification: DeepSeek C1 produced no correct program (H5 degenerate).
Decision (proposed): Paper 1 is diagnosis plus method. It makes four claims:
1. Programs lose to the detector they call.
2. On the modern stack, most of that loss is the whole-image fallback.
3. Spec-Guard (C5 program, whole-image rule and PropTest-style test, with fallback to corrected B0)
   adds a small, consistent gain over the PropTest-style check on untouched data, with two
   generators, and reaches B0 on RefCOCO+.
4. Programs win on multi-target and fail on ordinal composition.
Not claimed:
- that Spec-Guard beats the detector or Qwen3-VL-8B (24.52 to 40.74 points behind on testA, T7);
- that the specification's effect is measured by E24;
- that the method's gain is large.
This entry updates the Paper 1 framing of 2026-11-18, which stays unchanged.
Status: proposed; supervisor confirmation pending.

## 2026-11-23 - Phase 2B close: decisions after E30 to E33 and analyses A1, A2
- E32 is confirmed on 4,000 untouched gRefCOCO train expressions, not on gRefCOCO val: val holds no single-target expression (8,905 no-target, 5,324 multiple-target), so it would show the rule's gain and hide its cost.
- E34 (a calibrated rejection rule over the VLM) is not registered: A1 showed that no signal available without a new model improves on Qwen3-VL-8B with the S1E prompt even in-sample.
- S1E (the S1 prompt plus one sentence allowing an empty answer) is the main VLM baseline of Paper 1: it is the strongest same-run system on gRefCOCO.
- Paper 1 framing (proposed, supervisor confirmation pending): diagnosis plus decidable checks. Claimed: programs lose to their own detector, and why; decidable checks with fallback improve on the unchecked program on every benchmark tested, and the programs they accept are far more precise (selective prediction, A2); decidable programs reject absent referents far more often than a 2026 VLM, even one allowed to answer empty (E30, E33). Not claimed: beating 2026 VLMs or trained 2026 systems on any benchmark; a combination that improves on the VLM (E32 falsified).
## 2026-12-12 - Phase 3 decisions, recorded late (taken 2026-11-27 to 2026-12-06)

Recorded from the Phase 3 handover; the decisions were taken when the report and Paper 1 were written and
are logged here because this register had no entry after 2026-11-23.

- Venue INDIACom-2027, not ICVGIP or NCVPRIPG as the roadmap carried, and not ACL 2027 ARR as the Phase 2B
  handover proposed: the deadline fitted the semester and the venue is Scopus indexed.
- Eight pages kept against a six-page base limit and the over-length charge paid: cutting to six would have
  cost either the diagnosis or the method.
- Six contributions retained against the supervisor's query on the count. Author's decision.
- The report was written before the paper, because a dissertation report was due the same semester and its
  verified numbers then fed the paper.
- No number enters the report or the paper without an archived source; a claim with no source is removed.
- Published 2026 figures are quoted for scale only and never ranked against same-run columns.
- Video and surveillance appear only as planned future work, because Phase 4 had not run.
- Qwen3-VL is described as a 2026 model in the paper text on the author's instruction, although its technical
  report is dated 2025.
- A longer related-work review was withdrawn on the author's instruction, leaving a one-sentence lead-in.
- No running header, because no written rule requires one.
- The qualitative figure was removed for space and kept commented in results.tex.
- The error-taxonomy codes are credited to the author in the report, replacing three sentences that credited
  an AI assistant. Counts, kappa values, amendment references and the test-retest reading are unchanged.
## 2026-12-12 - Published Pr rows admitted as Tier 2, and the rejection claim narrowed

The published GREC Pr and N-acc rows are admitted as Tier 2 evidence: their own column, no paired interval,
never ranked against a same-run value, source and split named per row. The convention was confirmed against
the GREC definition (arXiv 2308.16182) and the official evaluation code, and against this project's own
scorer. The one difference that could have mattered, generalized IoU against plain IoU, was measured rather
than argued: at most 0.20 points on any all-rows exact-set and exactly 0.00 on every no-target column
(results/e30/giou_sensitivity.json). The published figures are computed under the stricter matching rule and
with a scorer-side score filter this project does not apply, so they are not flattered relative to this
project's.

The claim recorded on 2026-11-23, that decidable programs reject absent referents far more often than a 2026
VLM even one allowed to answer empty, is narrowed. It holds for Qwen3-VL-8B under this project's S1 and S1E
prompts, under this project's scorer: no-target accuracy 0.72 (S1) and 13.06 (S1E) on gRefCOCO testA against
the router's 28.91 recomputed. It does not hold as a statement about zero-shot 2026 vision-language models in
general: a published evaluation reports Qwen3-VL-4B-Instruct at N-acc 70.2 on the same split without
training, and rejection is not monotone in scale, since the 235B checkpoint of the same family scores below
the 4B on every split in both metrics. The earlier entry is not rewritten; this entry narrows it. What
remains open for training-free methods is calibrated rejection with a stated error rate, not rejection
itself.

The E38 result of 01 December 2026 bounds a second claim. The router's OpenRef ordinal advantage does not
transfer to ordinal expressions written by the annotators of RefCOCO and RefCOCOg: on 628 such expressions
it reaches Acc@0.5 41.08 against 40.13 for its own program and 45.86 for the detector baseline, and both
registered hypotheses are falsified. Every statement of the OpenRef ordinal lead, in the paper and in the
report, is to carry this bound.

## 2026-12-18 - Remove Qwen2.5-Coder-7B-Instruct weights before Paper 1 acceptance
Options: keep until Paper 1 acceptance (roadmap 15.4) or remove now and re-download when needed.
Decision (his): remove now to make room for the D54 primary judge (google/gemma-4-12b-it, 23.92 GB); quota was 484 of 500 GB.
Evidence: results that use it are archived and pushed (results/e28, results/e38, Phase 2B figures); no running or planned job uses it before Paper 1 camera-ready.
Re-download, exact revision: Qwen/Qwen2.5-Coder-7B-Instruct at c03e6d358207e414f1eca0bb1891e29f1db0e242 (login node), so any rerun uses the same weights.

## 2026-12-18 - Remove legacy model weights from ~/.cache/huggingface (Humayun's earlier work only)
Decision (his): remove weights used only by his ViperGPT reproduction, viper_official, VisProg (Dessertation/visual_pro) and BASIC IMPLEMENTATION; none is used by Spec-Guard. Checks: model names searched in his folders and in every other folder under hpc-prog (no match for these six); last access of every blob between 2026-07-12 and 2026-08-03 (/home mounted relatime); no open file under ~/.cache/huggingface; the old projects set no HF_HOME. Kept: openai/clip-vit-base-patch32 and bert-base-uncased (GLIP stack, roadmap 15.4 Keep); facebook/vggt-1b (not his); runwayml/stable-diffusion-inpainting and Salesforce/blip-vqa-base (named in a repository in another user's folder, cloned 2026-08-31, never read after; kept until that user agrees). Code and results of the earlier work are kept.
Re-download revisions:
- Salesforce/blip2-flan-t5-xxl at 847ce5bfa5c6b374da8f3216c50c64e2142edbed (46G)
- facebook/sam-vit-base at 70c1a07f894ebb5b307fd9eaaee97b9dfc16068f (1.3G)
- microsoft/git-base-vqav2 at a1847946b7f6bd5aa92d1326714d50dd7b11aad0 (1.4G)
- google/owlvit-base-patch32 at cbc355fb364588351c5d51c7f74465e8e7ec6f72 (1.2G)
- dandelin/vilt-b32-finetuned-vqa at d0a1f6ab88522427a7ae76ceb6e1e1e7b68a1d08 (450M)
- meta-llama/Llama-3.1-8B-Instruct at 0e9e39f249a16976918f6564b8830bc894c89659 (8.8M)

## 2026-12-18 - Pre-download Phase 4 assets within a quota reserve
Decision (his): download now what Phase 4 will certainly need, so the freed space is used for the project: google/gemma-4-12b-it (D54 primary judge, revision 43c9d01) and UDVideoQA set tars and annotations from Set_01 upward (revision pinned at start, recorded per file in data/udvideoqa/udvideoqa_fetch_manifest.csv), stopping while 15 GB of quota stays free for the UCF fetcher, NWPU and working space. Videos_Q_Gen is not downloaded. This changes the 2026-12-12 order for UDVideoQA only in when sets are downloaded: tars are kept unextracted, evaluation stays one set at a time with the split defined first, and a set's tar and extracted videos are removed after its evaluation as planned. Not downloaded (not certainly needed): Qwen3.5-9B, SigLIP 2 SO400M-16, CLIP ViT-L/14, MiDaS, Qwen3-VL-32B.

