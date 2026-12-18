# Deviation Register

Continues from mdhumayun7/Vipergpt docs/deviations.md (D1–D19).
Next deviation number: D55.

---

## D20 — Repository path differs from roadmap
**Paper/roadmap setting:** `~/research/spec-guard`
**Used instead:** `/home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard`
**Reason:** Consistency with existing project directory structure on SVNIT HPC.
**Effect:** None on results. All absolute paths in job scripts must use the actual path.
**Date:** 2026-09-26


## D21 - Spatial subset labelling differs between exp/make_programs.py and codegen_analysis.py
**Paper / official configuration:** Handover appendix section B defines the spatial lexicon as a whole-word, case-insensitive match against a fixed list that includes the phrase "next to" (not bare "next").
**Used instead:** exp/make_programs.py labels queries with a token-based test (any token in its SPATIAL list, which contains bare "next"). codegen_analysis.py labels the same queries with its own is_spatial function. On full testA the two disagree on 1 RefCOCO query (index 3592, "man waiting to take next base") and 2 RefCOCO+ queries (indices 1842 "next man in red shirt" and 2637 "next woman"). All three contain the word "next". The B0 programs carry the make_programs.py label; the generated programs carry the codegen_analysis.py label.
**Reason:** Not deliberate. Found on 2026-09-28 while checking that DeepSeek programs join to B0 programs by index. The definition inside codegen_analysis.py (_REL, line 29) had not yet been read when this entry was written.
**Effect on results:** Overall accuracy is unaffected. Spatial and non-spatial subset figures in results/phase1_summaries/b0_*_testA_full.json (RefCOCO 44.71 / 63.32, RefCOCO+ 30.54 / 51.15) were computed with the make_programs.py label and are not to be quoted. Subset accuracy will be recomputed from results/phase1_records/*.jsonl using one label source for every condition. Size of the change in subset accuracy: unmeasured.

## D22 - Full testA evaluated in file order, not the seed-4 shuffle
**Paper / official configuration:** Roadmap section 14.0.5 records the paper protocol as a seeded shuffle (np.random.seed(4)) over full testA. Roadmap Phase 1 step 1 planned seeded sample-ID lists in eval/sample_ids/.
**Used instead:** Every Phase 1 full-split run (B0, b0attr, and the DeepSeek and Qwen generation cells) uses the complete testA set in the file order of codegen_analysis.load_queries: 5657 queries for RefCOCO and 5726 for RefCOCO+. The query order of the B0 programs and of the DeepSeek programs was checked equal, sample by sample. The first version of eval/sample_ids/ contained only the integers 0..n-1 (a script error) and has been renamed *.INDEXONLY_not_a_manifest.txt. The real manifests are eval/sample_ids/refcoco_testA_full_fileorder.tsv and eval/sample_ids/refcocop_testA_full_fileorder.tsv (index, ref_id, query).
**Reason:** Not deliberate; the generation loader does not shuffle, and this was found on 2026-09-28.
**Effect on results:** No subsampling is involved, so the sample set is the same as the paper protocol and full-split accuracy is expected to be order-independent. Not re-run under the shuffled order.

**Validated 2026-09-28:** codegen_analysis._REL was printed and compared with the handover appendix section B list. The pattern is the whole-word regex \b(left|right|behind|in\ front|front|above|below|under|underneath|on\ top|top|beneath|next\ to|beside|near|nearest|closest|farthest|closer|between|around|middle|center|corner|side|back|far|facing|over|across)\b and contains the same 30 entries as the handover list. It returns False for "man waiting to take next base", "next man in red shirt" and "next woman", and True for "man next to woman". The codegen_analysis.py label therefore follows the official lexicon and the exp/make_programs.py label (bare "next") is the one that deviates, on 3 queries in total. Subset accuracy for every condition, B0 included, will be recomputed by applying this regex to the query text, not by reading the is_spatial field of any program file.


## D19 - addendum 2026-09-30 (measured effect of the 320-token limit)

Token counts of the archived programs (generator tokenizers) show programs at the limit (at least 315 tokens, maximum 320):
DeepSeek RefCOCO+ C1 5718 of 5726 (8 parse); DeepSeek RefCOCO C1 5644 of 5657 (13 parse); DeepSeek RefCOCO C2 513 of 5657; DeepSeek RefCOCO+ C2 564 of 5726;
DeepSeek C4 8 (RefCOCO) and 25 (RefCOCO+); DeepSeek C5 2 and 2; Qwen-7B cells 0 to 32.
DeepSeek results for C1 and C2 are therefore reported with the qualification "length limit not excluded"; DeepSeek C4 and C5 and all Qwen-7B cells are barely affected.
A control with max_new_tokens=512 is pre-registered in docs/research_log.md (2026-09-30) and has not been run.


## D19 - addendum 2026-10-01 (control with max_new_tokens=512)
A control (job 31708, DeepSeek C1, RefCOCO+ testA first 500 samples, 512 tokens) gave 103 of 500 parsing programs against 3 of 500 at 320. The limit is therefore a partial cause of the DeepSeek C1 failure; other causes remain. The control was not executed for accuracy. Full-split results keep the qualification "length limit not excluded".
### D19 addendum (2026-10-25): Yi-Coder-9B token-limit measurement

Measured with eval/truncation_check.py (Yi-Coder-9B-Chat tokenizer, threshold 315 tokens, max_new_tokens 320); output results/phase1_stats/yi_truncation.json. Accuracy recomputed from archived records matches the logged value for all 10 cells.
- C1 RefCOCO: 247 of 5657 programs at the limit; 225 of 313 parse failures are at the limit. Accuracy 0.00 at the limit, 4.21 below it.
- C1 RefCOCO+: 322 of 5726 at the limit; 297 of 354 parse failures are at the limit. Accuracy 0.00 at the limit, 0.43 below it.
- C3: 21 (RefCOCO) and 19 (RefCOCO+) at the limit. C2, C4, C5: 0 to 1 at the limit.
Conclusion: truncation explains most Yi C1 parse failures but not the low C1 accuracy, which stays below 5 percent on programs below the limit. The Yi C1 to C2 effect is therefore not a length-limit artefact. The limit is unchanged (320) for comparability.
## D23 - Scope reduction: testB not run; RefCOCOg on a reduced grid
**Paper / official configuration:** Roadmap Phase 1 (Section 10) specifies the full RefCOCO, RefCOCO+ and RefCOCOg test splits.
**Used instead:** RefCOCO and RefCOCO+ testA only, for B0, b0attr, b0clip and for Qwen2.5-Coder-7B, DeepSeek-Coder-V2-Lite and Yi-Coder-9B under C1 to C5. testB is not run. RefCOCOg UMD test (9602 expressions) is run for B0 and for Qwen2.5-Coder-7B and DeepSeek-Coder-V2-Lite under C2, C4 and C5 only; C1, C3 and Yi-Coder-9B are not run on RefCOCOg.
**Reason:** The closest visual-programming baseline, PropTest (Koo et al., Findings of EMNLP 2024), evaluates grounding on the testA split of RefCOCO and RefCOCO+ only, so testA is the comparable protocol. RefCOCOg is kept because its expressions are longer (8.43 words on average, against 3.61 for RefCOCO and 3.53 for RefCOCO+), which is where specification loss is expected to matter most. C1 scored 0.00 for Qwen and DeepSeek on testA, C3 is an additional diagnostic condition, and DeepSeek-Coder-V2-Lite is the best generator at C5 on RefCOCO (results/phase1_stats/*_c5_vs_*_c5_*.json). Estimated saving: two to three weeks of GPU time.
**Effect on results:** No claim is made about testB. RefCOCOg results cover B0, C2, C4 and C5 for two generators. Decision recommended on 2026-10-25; supervisor confirmation pending.

## D24 - RefCOCOg annotations from a Hugging Face mirror, rebuilt in REFER format
**Paper / official configuration:** REFER annotation files (refs(umd).p, instances.json) from the UNC download server (bvisionweb1.cs.unc.edu).
**Used instead:** The UNC server did not respond on 2026-10-25. The UMD test split was taken from the Hugging Face dataset jxu124/refcocog (test parquet) and rebuilt into data/refcoco/refcocog/refs(umd).p and instances.json by eval/build_refcocog.py (test split only; COCO categories copied from the local RefCOCO instances.json).
**Reason:** Original source unavailable.
**Effect on results:** Validated by eval/verify_hf_refs.py. The same uploader's RefCOCO test split equals the local RefCOCO UNC testA in ref_ids, all 5657 sentences and all 1975 boxes (the mirror stores boxes as xyxy). The RefCOCOg test split has 5023 refs, 9602 sentences and 2600 images, matching the published UMD test statistics, and every image exists in the local COCO train2014 folder. codegen_analysis.load_queries returns 9602 queries. The mirror's dataset card states no licence; see docs/licences.md.

### D19 addendum (2026-10-28): RefCOCOg UMD test (9602 expressions)
Measured with eval/truncation_check.py on the saved programs (threshold 315 tokens); for every cell the accuracy recomputed from the archived records matches the logged value. Files: results/phase1_stats/q7_refcocog_truncation.json, ds_refcocog_truncation_programs_only.json, ds_refcocog_c2_truncation.json, ds_refcocog_c4c5_truncation.json.
- Qwen2.5-Coder-7B: at the limit C2 210, C4 90, C5 28; parse failures 583, 126, 74 (148, 48, 12 of them at the limit); accuracy below the limit 25.97, 34.60, 36.20 against 25.48, 34.31, 36.14 overall.
- DeepSeek-Coder-V2-Lite: at the limit C2 359, C4 272, C5 39; parse failures 1504, 153, 22 (343, 150, 22 at the limit); accuracy at the limit 0.84, 4.78, 0.00; below the limit 27.67, 39.50, 41.69.
- The count on saved programs is a lower bound: extract() keeps the text from def execute_command onward, so tokens generated before the function (imports, helper definitions, prose) are not counted. Of the DeepSeek C2 parse failures, 317 start with an unclosed code fence and contain no execute_command, 73 end with a helper function whose body is only a comment, and 1113 are incomplete at the last line.
- 512-token controls on the first 500 queries, same model and prompt (scripts/run_d19_control_v2.sh; generation jobs 32786 and 32805, execution jobs 32797 and 32809): DeepSeek C2 parses rise from 428 to 491 of 500 and accuracy from 26.20 to 31.00 (131 to 155 correct; 19 correct only at 320 tokens, 43 only at 512). DeepSeek C4 parses rise from 494 to 500 and accuracy from 39.00 to 39.40 (195 to 197; 15 and 17). Point estimates without confidence intervals.
- Consequence: on RefCOCOg the limit depresses DeepSeek C2 by about 4.8 points on the first 500 queries, so the DeepSeek C2 to C4 gain (+11.84, cluster CI 10.72 to 12.94) contains a truncation component of roughly 4.4 points; the lower bound of the gain stays well above it. C4 to C5 and B0 against C5 are not materially affected (C4 control +0.40; 39 C5 programs at the limit). For Qwen, if all 583 C2 parse failures became valid programs at the C2 accuracy, C2 would rise by about 1.6 points, below the lower bound of the Qwen C2 to C4 gain (7.75); no Qwen control was run.
- The limit stays at 320 tokens for comparability with testA.

## D25 - Detector: SAM 3.1 instead of SAM 3
**Paper / official configuration:** Roadmap Section 2.6 and Section 10 (Phase 2A) specify SAM 3 (Carion et al., arXiv:2511.16719, November 2025) as the modern-stack detector.
**Used instead:** SAM 3.1 (facebook/sam3.1), downloaded 2026-10-28, 3.3 GB, checkpoint sam3.1_multiplex.pt.
**Reason:** SAM 3.1 was released on 2026-03-27, after the roadmap was written, as a drop-in replacement for SAM 3. It introduces object multiplexing and global reasoning, which improve video throughput without a reported loss of accuracy. Adopting it now avoids repeating E7 on a second detector when the video track (Phase 3) begins. Access to the SAM 3 gating group was requested and granted on 2026-10-28.
**Effect on results:** The modern stack is SAM 3.1 throughout. Published gains over SAM 3 are on video efficiency, not image-level accuracy, so no image-side advantage is claimed over SAM 3. Licence: SAM License, Last Updated November 19, 2025, verified from the LICENSE file in the downloaded repository. This is not an OSI licence; see docs/licences.md.

## D26 - Depth: Depth Anything 3 Mono Large instead of Depth Anything V2
**Paper / official configuration:** Roadmap Section 2.7 and Section 10 (Phase 2A) specify Depth Anything V2 as the modern-stack depth model.
**Used instead:** DA3MONO-LARGE (depth-anything/DA3MONO-LARGE), 0.3B parameters, downloaded 2026-10-28, 1.3 GB.
**Reason:** Depth Anything 3 (ByteDance Seed, arXiv:2511.10647, released 2025-11-14) was published after the roadmap was written and reports outperforming Depth Anything V2 on monocular depth estimation. Unlike disparity-based models including Depth Anything V2, DA3Mono predicts depth directly, which removes the class of sign-convention error that required a correction for MiDaS in the legacy stack.
**Effect on results:** Affects conditions C3, C4 and C5 only, through the depth primitive. Licence: the Hugging Face model card metadata declares apache-2.0; the repository contains no LICENSE file. A third-party MLX conversion of the same weights states CC-BY-NC-4.0, which is not supported by the primary source and is recorded as unresolved in docs/licences.md.

## D27 - E7: Yi-Coder-9B-Chat run on a reduced grid
**Paper / official configuration:** Roadmap Section 10 (Phase 2A) specifies experiment E7 as C1 to C5 and B0 on both the legacy and the modern stack.
**Used instead:** On the modern stack, Qwen2.5-Coder-7B-Instruct and DeepSeek-Coder-V2-Lite-Instruct are run on the full C1 to C5 and B0 grid across RefCOCO testA, RefCOCO+ testA and RefCOCOg test. Yi-Coder-9B-Chat is run on C1, C2 and C5 on RefCOCO testA only.
**Reason:** Yi-Coder-9B behaved differently from the other two generators in Phase 1: it was the only generator with a non-zero C1 on testA, and it had the smallest C4 to C5 gains. Those are the cells where a generator-dependent effect would appear, so they are retained as a cross-generator robustness check. Running the full grid for a third generator was judged not to justify the queue time under the two-job limit.
**Effect on results:** Cross-generator claims on the modern stack rest on two generators at full coverage and a third at three conditions on one dataset. No modern-stack claim is made for Yi-Coder-9B on RefCOCO+ or RefCOCOg, or for C3 and C4.

### D26 revision (2026-10-28): Depth Anything 3 rejected, Depth Anything V2 adopted
DA3MONO-LARGE was downloaded and then rejected before any wrapper was written.
The depth_anything_3 package cannot be installed into glip_env, the execution
environment. A pip dry-run against that environment resolved torch 2.14.1,
torchvision 0.29.1, triton 3.8.0, xformers 0.0.35 and the full nvidia cu13
stack, alongside open3d, pycolmap, Flask, dash, moviepy and roughly a hundred
further packages serving 3D reconstruction and demo interfaces rather than
monocular depth. glip_env is pinned at torch 2.1.2+cu121 because the GLIP fork
requires it, so this installation would break the legacy detector and with it
the ability to reproduce the Phase 1 results that E7 compares against.

Three options were considered. Running DA3 in a separate environment as its own
process would require either inter-process communication or pre-computed depth
maps, which changes the execution architecture and risks the experiment code
and the demo code diverging, against roadmap Section 16. Loading the DA3
weights without the package would mean reimplementing a custom RoPE DINOv2
backbone against an older torch, where an incorrect load would produce plausible
numbers rather than an error. Neither affects any claim the paper makes, since
depth enters only through the C3, C4 and C5 primitives.

Adopted instead: Depth Anything V2, the model named in roadmap Section 2.7.
It loads through transformers AutoModelForDepthEstimation, the same interface
the MiDaS wrapper already uses, so the existing sign handling, resampling,
centre statistic and box indexing are unchanged and no new dependency enters
glip_env.

The DA3MONO-LARGE weights (1.3 GB) are retained for now in case the depth
primitive is revisited; they are listed for removal once E7 is archived.

The sign convention of Depth Anything V2 will be established empirically with
verify_depth.py against ground-truth boxes, as was done for MiDaS, and not
assumed from the model documentation. A synthetic scene previously gave the
wrong answer to exactly this question.

## D28 - Repository migration, provenance of Phase 1 numbers, and the generation variance protocol
**Paper / official configuration:** Roadmap Section 16 requires one codebase,
src/specguard, for both the experiments and the demo. Roadmap Section 10 treats
the Phase 1 results table as the reference against which the Phase 2A legacy
stack is compared.

**Used instead:** Three linked changes.

(a) Phase 1 is executed by the package vipergpt_repro in
~/hpc-prog/humayun/vipergpt. The tree spec-guard/src/specguard is scaffolding
that imports vipergpt_repro and is not itself importable. The migration to a
single specguard package is adopted, with the modern wrappers written after it.

(b) The archived Phase 1 tables are kept as the Phase 1 record and are not
regenerated. E7 is made self-contained: the legacy and the modern stack are
both run under today's code, in the same period, under the same protocol, and
the legacy-versus-modern comparison in Paper 1 rests on those runs rather than
on agreement with the August 2026 tables. Every Phase 1 number carried into the
paper is labelled with the code version that produced it.

(c) Every condition reported in E7 and in Phase 2B is run at least three times,
and the full range across runs is reported alongside the point estimate. No gap
smaller than that range is claimed as an effect.

**Reason:** Two measurements on 2026-10-28, both pre-registered in
docs/experiments.md.

Generation is not deterministic at temperature 0. Across three runs of the same
prompt, model, decoding settings and shard count on the same day, 51 to 65 of
500 programs differ. This follows He and Thinking Machines Lab, "Defeating
Nondeterminism in LLM Inference" (September 2025): kernels that are not
batch-invariant make one element's result depend on the rest of the batch, and
temperature 0 removes sampling randomness only. Batch-invariant kernels exist
as a vLLM proof of concept and are unavailable in the HuggingFace generate path
used here, so bitwise reproduction of generation is not attainable and is not
pursued.

The effect does not propagate to accuracy. Executing the three runs under
identical conditions gives C4 RefCOCO+ overall 36.80, 36.80 and 37.00, a range
of 0.20 points; per-sample IoU differs on 14 of 500. The pipeline is therefore
not bitwise reproducible but is semantically stable, the distinction drawn in
arXiv:2601.07239 (2026), which argues that bitwise determinism should not be
the default objective for LLM inference.

Execution is deterministic. The August 2026 C4 RefCOCO+ programs re-executed
unchanged give 47 / 21.28, 453 / 39.29, overall 37.60, bit-identical across two
jobs on two nodes. The archived August execution of the same programs gave
47 / 19.15, 453 / 37.09, overall 35.40. That 2.20 point difference is eleven
times the measured generation range, so it is a change in the executor and not
noise; the depth API, GLIP score and D12 work all postdate August.

Regenerating the Phase 1 tables under today's code would not produce a
canonical reference, since any re-run draws a fresh sample from the generation
distribution. The comparison that Paper 1 claims is legacy against modern, and
that comparison is sound when both arms are run together under one code
version.

**Effect on results:** The Phase 1 tables stand as the August 2026 record. The
legacy-versus-modern comparison in Paper 1 comes from E7 under one code
version. Reported gaps carry a measured range, and claims smaller than that
range are not made. A reproducibility subsection in Paper 1 states the
generation variance, the execution determinism and the code-version provenance
of every number. Adopted as a working decision; the supervisor is informed.

### D25 revision (2026-11-22): the checkpoint used is facebook/sam3, not facebook/sam3.1
The entry above records SAM 3.1 as the modern-stack detector. No run used it.
Every modern-stack run, from E7 to E29 and the deployment D1, used SAM 3
(facebook/sam3; Carion et al., arXiv:2511.16719), the model the roadmap
specified in Sections 2.6 and 10.

Evidence, each checked on 2026-11-22:
- facebook/sam3.1 is the video checkpoint (sam3.1_multiplex.pt) and carries no
  transformers weights file, so it cannot be loaded by the image wrapper; this
  was found during Phase 2A and recorded in docs/phase2a_handover.md.
- src/specguard/tools/modern/sam3.py sets DEFAULT_CHECKPOINT = "facebook/sam3"
  from its first commit (8c56b72, 2026-10-29), before the first E7 job, and no
  run script, configuration file or environment variable overrides it.
- scripts/run_e17_sam3.sh refuses to start unless facebook/sam3 is in the cache;
  the E8 result file results/phase2a_e8/e8_sam3.json records the checkpoint
  "facebook/sam3".

Effect on results: none on any number. The deviation from the roadmap that D25
describes did not take effect for images; facebook/sam3.1 is held only for a
possible video track. Mentions of SAM 3.1 written before this revision as the
detector of a run (D29 table and its last paragraph, the E7 registration in
docs/experiments.md, docs/licences.md, docs/phase2a_handover.md and the
2026-10-28 entries of docs/research_log.md) refer to facebook/sam3 and are kept
as written; docs/decisions.md recorded the supersession on 2026-11-18.
Licence: the licence recorded for SAM 3.1 was read from the facebook/sam3.1
repository. The LICENSE file of facebook/sam3 in the cluster cache, read the
same day, is the same SAM License (Last Updated November 19, 2025); recorded in
docs/licences.md.

## D29 - The legacy and the modern stack run in separate conda environments
**Paper / official configuration:** Roadmap Section 16 requires one codebase for the experiments and the demo. The roadmap assumes a single execution environment.

**Used instead:** Two environments, one package.

| | glip_env | specguard |
|---|---|---|
| Stack | legacy: GLIP-L, CLIP ViT-L/14, MiDaS | modern: SAM 3.1, SigLIP 2, Depth Anything V2 |
| torch | 2.1.2+cu121 | 2.11.0+cu128 |
| transformers | 4.36.2 | 5.17.0 |

The specguard package is installed into both, editable, from the same working tree. The code is identical; only the interpreter and the model libraries differ.

**Reason:** glip_env is pinned at torch 2.1.2 and transformers 4.36.2 because the GLIP fork requires them. The modern models need a newer transformers: depth_anything, sam3, siglip2 and qwen3_vl are all registered architectures in transformers 5.17.0 and none of them exists in 4.36.2, where loading Depth Anything V2 raises KeyError: 'depth_anything'. Upgrading glip_env would break the legacy detector and with it the ability to reproduce the Phase 1 results that E7 compares against. The environment is also shared with another user of this account, so changing it has effects outside this project.

A further consequence is that the sam3 pip package is not required: SAM 3.1 loads through the transformers auto classes in the specguard environment.

**Effect on results:** No code difference between the two arms of E7. The depth path was cross-checked across environments: MiDaS on the same image gives a bottom-third mean of 1773.56 in specguard against 1773.60 in glip_env, and a top-third mean of 831.99 against 832.24, agreeing to four significant figures. Every E7 result records the environment it was produced in, and the papers state that the legacy and the modern stack were executed under different library versions, with this cross-check as evidence that the shared code path is unaffected.

## D30 - Tokenizer padding differs between the legacy and the modern attribute model
**Paper / official configuration:** The attribute calls verify_property, best_text_match and best_image_match score image-text pairs through one encoder. The legacy wrapper tokenises with padding=True, the HuggingFace default for a batch of prompts, and every Phase 1 number was produced that way.

**Used instead:** The legacy wrapper keeps padding=True. The modern wrapper sets padding="max_length", which pads to the text tower's full 64-token context. The setting is read from cfg as text_padding and defaults to True, so the legacy path is byte-for-byte what it was.

**Reason:** Measured, not assumed. Job 32905, a ground-truth person crop from RefCOCO testA, SigLIP 2 So400m scoring three captions:

| caption | padding=True | padding="max_length" |
|---|---|---|
| a photo of a person | -13.674 | -10.226 |
| a photo of a zebra | -14.006 | -15.430 |
| a photo of a fire hydrant | -11.587 | -19.376 |

Under dynamic padding SigLIP ranks "a photo of a fire hydrant" above "a photo of a person" on a crop of a person. Nothing is raised; the ordering is simply wrong. Under full padding the correct caption wins by five logits and the distractors separate cleanly. SigLIP's text tower is trained on fixed-length padded sequences, which CLIP's is not.

Had this been left at the default, verify_property and best_image_match would have scored on a broken text embedding throughout E7, and the modern stack would have appeared worse than the legacy one for a reason that has nothing to do with either encoder.

**Effect on results:** Each stack runs its encoder in the configuration that encoder was trained for, which is the fair comparison. The legacy path is unchanged, so the Phase 1 numbers and the migration control are unaffected. Both settings are recorded with every run. The papers state the difference and the measurement above, since a reader comparing CLIP with SigLIP would otherwise reasonably assume one tokenisation setting throughout.

## D31 - Qwen3-VL box coordinates are normalised to 0-1000
**Paper / official configuration:** The roadmap names Qwen3-VL-8B-Instruct as the end-to-end baseline (Sections 2.5 and 5.1) without specifying how its box output is interpreted. Published documentation is inconsistent: one third-party write-up states normalised 0-1000, while the official fine-tuning example shows bbox_2d [135, 114, 1016, 672], whose 1016 cannot be a 0-1000 value.

**Used instead:** Coordinates are read as normalised to 0-1000 and scaled by the original image width and height, not by the processor-resized dimensions.

**Reason:** Measured, not assumed. Job 32995, 100 RefCOCO testA samples: absolute-on-original 0.0, absolute-on-resized 0.0, normalised-0-1000 95.0 accuracy at IoU 0.5. The three readings are not close; the decision is unambiguous.

**Effect on results:** Every Qwen3-VL figure in the papers uses this scaling. The full-split runs archive the raw model text for each sample, so the scaling can be re-applied or revisited offline without re-running the model. Prompt: "Locate <expression>. Report bbox coordinates in JSON format."; the model returns a fenced JSON list of objects with bbox_2d and label, parsed on 100 of 100 samples.

## D32 - Four RefCOCOg prompts carried CSV quoting from the file-order manifest
**Paper / official configuration:** The Qwen3-VL baseline sends one prompt per sample, "Locate <expression>. Report bbox coordinates in JSON format.", where <expression> is the referring expression exactly as the dataset gives it and exactly as the E7 runs scored it.

**Used instead:** For four of the 9602 RefCOCOg samples the expression carried CSV quoting, that is an enclosing pair of double quotes with every internal double quote doubled. The prompt sent to the model for index 1907 was: Locate "a yellow bus with the words "" yellow buses "" displayed in white above its door". Report bbox coordinates in JSON format. The affected indices are 1907, 2343, 2949 and 4659. All four expressions contain a literal double quote; no sample in RefCOCO testA or RefCOCO+ testA does.

**Reason:** scripts/qwen3vl_baseline.py read the Phase 1 file-order manifest with split("\t") rather than the csv module, so the quoting the manifest writer had applied was never undone. The reader now uses csv.reader with a tab delimiter. scripts/check_manifest_queries.py is the control: across all 20985 rows of the three manifests, csv parsing reproduces the query text in the archived E7 records exactly, and the old parsing differs on exactly these four rows.

**Effect on results:** None on any reported number. The four samples were re-run with the corrected prompt in job 33011, behind two controls that run on the CPU before the model is loaded: iou is re-derived from pred_xyxy and gt_xyxy, and parse_box with the D31 scaling is re-applied to the stored raw model text, over 399 existing records, and both must reproduce the stored values exactly. All four samples were hits before and after, at IoU 0.9869 to 0.9869, 0.6254 to 0.6254, 0.9702 to 0.9702 and 0.7375 to 0.7373. RefCOCOg overall accuracy, both subset accuracies and the unparsed count are unchanged at 88.74, 86.49, 90.01 and 11. The replacement records are archived as qwen3vl_refcocog_d32_rerun.jsonl and applied by scripts/apply_d32_patch.py, which records the patched indices in the summary. The pre-patch records and summary remain in git at commit af6c76b.
## D33 - The no-program baseline takes the top detection unconditionally, and the modern programs are evaluated at 0.3
**Paper / official configuration:** B0 runs find(full query) and returns the first match, falling back to the whole image when the detector returns nothing. Both stacks use one detection threshold per detector: GLIP at 0.2 (D8), SAM 3 at the transformers default of 0.3.

**Used instead:** B0 returns the detector's top-scoring detection unconditionally. The program conditions keep the archived runs at the detector's existing threshold: GLIP 0.2, SAM 3 0.3.

**Reason:** Measured. With the fallback, SAM 3 at 0.3 returned the whole image on 32.58, 32.36 percent of RefCOCO and RefCOCO+ testA against 2.32 and 2.79 for GLIP, which made the modern baseline appear level with the legacy one. Without it the modern baseline is 69.70, 58.35 and 71.12 against 53.28, 48.93 and 52.73 (E14). For the programs the threshold was tested in both directions: at 0.00 SAM 3 returns 200 candidates and the first program cell fell from mean IoU 0.3524 to 0.147 (E13, withdrawn); at 0.05, chosen to match GLIP's mean candidate-list length, three RefCOCOg cells fell by 2.78, 10.31 and 8.80 points with 0 to 7 timeouts (E16). 0.3 is the most favourable of the three settings measured for the programs, so it is kept.

**Effect on results:** The baseline every program is compared against rises by up to 17.22 points on the modern stack and falls by at most 0.12 on the legacy stack. Every modern program-against-baseline comparison in E7 is superseded. The complementarity results are unaffected, since they compare programs against the Qwen3-VL baseline and B0 does not enter them. The program side of every comparison is evaluated at the threshold most favourable to it among those measured, so the gap to the baseline is a conservative figure.

## D34 - ImagePatch cropped the vertically mirrored region (2026-11-13)

**What.** ImagePatch takes coordinates in the bottom-left origin used throughout ViperGPT
(left, lower, right, upper) but sliced the image as image[:, lower:upper, left:right],
treating lower and upper as top-origin row indices. The pixels of every child patch came
from the region mirrored about the image's horizontal midline. The reference
implementation (cvlab-columbia/viper, image_patch.py, line 92 of the local clone) slices
image[:, H - upper : H - lower, left:right]. The error was present in the original
vipergpt repository and was copied into spec-guard at its first commit (1f8dd47).

**How it was found.** E17 execution errors "zero-size array to reduction operation maximum"
inside verify_property led to the crop code (job 33425). Confirmed by a synthetic test:
a box over the red top rows of an image produced a crop with mean red 0.0
(scripts/test_d34_crop.py fails on the old code, passes on the fix).

**What it affects.** Every primitive that reads crop pixels: verify_property,
best_text_match, simple_query, compute_depth, best_image_match, the depth helpers, crop,
and find on a non-root patch. Reported box coordinates were always correct.
Unaffected: B0 and corrected B0 (E14), every find()-only program, coordinate sorts, the
E17 S1 (Qwen3-VL) and S3 (rule) systems, and the Qwen3-VL baseline E9.
Affected, by static audit of archived programs (results/d34/impact_audit.json): 15 to 99.9
percent of programs per cell read crop pixels; C5 cells 19 to 46 percent.

**Status of earlier results.** Every program-condition accuracy in Phase 1, Phase 2A (E7,
E12, E16, complementarity of program conditions, Spec-Guard offline G1/G2) and E17 S4 was
produced with mirrored crops and is provisional until re-executed. Programs are archived
and execution is deterministic (E11), so re-execution needs no regeneration.

**Fix.** Slice rows H - upper .. H - lower, with indices clamped to the image. Reported
coordinates unchanged. Same code serves experiments and the demo.

**Also observed.** "zero-size array" crashes in verify_property (8,422 of 238,204 archived
modern records). Whether these persist after D34 is measured on the re-executed runs before
any further change.
## D35 - E6: find() answered by Qwen3-VL-8B (stack "vlm"), and an OpenRef arm (2026-11-17)

What. A third stack value, "vlm", registers the modern stack and replaces find() and
exists() with Qwen3-VL-8B-Instruct (src/specguard/tools/modern/qwen3vl_find.py). E6 gains an
OpenRef arm (docs/experiments.md, E6 amendment 2).
Why. E6 as registered requires a VLM-backed find(); the OpenRef arm tests the E19 taxonomy
finding that no failure lies in the detections.
Differences from SAM 3 find(). No confidence: the model's output order is the rank and
1/(1+i) the score of the i-th box; boxes are clipped to the image, reversed corners are
ordered, boxes under one pixel are dropped. Prompt, parser and decoding are imported from the
frozen S1 script, not copied.
Scope. Only runs with stack "vlm". The legacy and modern paths are unchanged and the default
stack stays legacy; a control re-executes archived modern programs and must reproduce them.
## D36 - PropTest reimplemented with a restricted test API and our own in-context examples (2026-11-17)

What. E22 reimplements PropTest (Koo et al., Findings of EMNLP 2024). Test generator:
DeepSeek-Coder-V2-Lite instead of CodeLlama or Llama 3. Test API: exists, verify_property,
best_text_match; simple_query is not available in this stack (D10). In-context examples: 10
written by us (prompts/proptest_refcoco.prompt), since the paper does not publish its own.
Fallback: corrected B0 (E14) instead of GLIP.
Why. To compare a published test-and-fallback method with the E21 rule on the same programs.
Effect. Numbers are a PropTest-style baseline, not a reproduction of the paper's figures.
## D37 - execute_refcoco scores a returned object with non-numeric bounds as an error (2026-11-18)

What. A program may return an object that has left and upper attributes, so classify() calls it
a patch, while one of its bounds is None. Converting it to a box raised TypeError and stopped the
whole cell: E21 RefCOCO val (job 33643) died on one sample. The conversion is now guarded: such
a return is scored as kind "error" with error "InvalidPatch", IoU 0.
Effect. Only samples that previously crashed the harness change. Every archived run completed,
so none of them ever reached this path and no reported number changes. E21 RefCOCO+ val ran
before the patch and completed; RefCOCO val is re-run with it.
## D38 - testB used once, as the E24 confirmation split (2026-11-19)

What. D23 omitted RefCOCO and RefCOCO+ testB. E24 uses both testB splits for the first time, for
the confirmation of Spec-Guard only. It runs corrected B0, three program cells (C5 DeepSeek, C1
DeepSeek, C5 Qwen2.5-Coder-7B) and the PropTest-style tests.
Why. The whole-image rule was found on testA (E20), and the combination of rule and test was
examined on val and testA. An untouched split is the only independent test (E23 registration).
Code changes, split support only. scripts/e14_detector_pass.py accepts --splits testB, writes the
testB file-order manifest, and labels each summary with its split. scripts/run_grid_gen_v4.sh knows
the testB counts (RefCOCO 5095, RefCOCO+ 4889). scripts/proptest_exec.py takes --outdir; its
default is unchanged.
Effect. No earlier number changes. testB numbers are reported only for the E24 cells; D23
otherwise stands.

## D39 - E25 post hoc stratification by grid regularity, template type and index binding (2026-11-21)

What. After the E25 test result, the registered descriptive "first group_lines side matches the
query's first clause" (27 of 150 for Qwen) was inspected. Qwen groups rows first on column
templates and indexes the transposed positions. scripts/e25_stratify.py stratifies the 151
two-clause test samples by template type (row or column), by grid regularity (whether the literal
and transposed readings select the same box among the SAM 3 candidates S3 uses, at the E17 tau,
alpha and duplicate threshold) and classifies each C5-G program's side and indices.
Why. The registered descriptive could not distinguish a wrong decomposition from an equivalent
transposed one; the stratification shows where the E25 gain depends on layout.
Effect. Descriptive only. No registered hypothesis, number or verdict of E25 changes. Output
results/e25/d39_stratification.json.

## D40 - Two benchmarks beyond the roadmap: gRefCOCO and Ref-Adv-s (E30, E31; 2026-11-22)
**Paper / official configuration:** The roadmap evaluates on RefCOCO, RefCOCO+, RefCOCOg and OpenRef.
**Used instead:** In addition, gRefCOCO testA and testB (generalised REC) and the 1,142 released Ref-Adv-s cases.
**Reason:** The 22 November literature check found 2026 systems reporting on these benchmarks (VGE on gRefCOCO; the Ref-Adv authors and VIRO on Ref-Adv), so they are the only places where the registered systems can be compared with 2026 work on the same samples and metric. No system is tuned on them.
**Effect on results:** No earlier result changes. New results are reported as E30 and E31 with the published 2026 numbers labelled as not same-run. Licences: gRefCOCO states none on its repository page; Ref-Adv-s is "under its own license" on Hugging Face; both are recorded as unresolved in docs/licences.md and used for research evaluation only.

## D41 - E35 may run on CPU (2026-11-24)
**Paper / official configuration:** Every job of this project runs on a GPU shard and asserts that a GPU is visible before it starts (roadmap Section 14.0.4).
**Used instead:** E35 (depth on ground-truth boxes) has a CPU variant, scripts/run_e35_cpu.sh, which requests no GPU and sets E35_DEVICE=cpu; the GPU assertion is replaced by a printed device line. scripts/run_e35.sh, the GPU variant, is unchanged.
**Reason:** No GPU shard was free on 2026-11-24 and E35 needs only two depth models in inference. The models, checkpoints, wrapper, rows and analysis are identical; only the device differs.
**Effect on results:** Expected none beyond floating-point differences between CPU and GPU kernels, which can change a choice only where two candidates have near-equal depth. The device is written into results/e35/e35_depth_gt.json ("device"). Unmeasured; if a GPU run is made later, both are reported.

**D34 correction (appended 2026-11-26).** The C5 range in the D34 entry, "C5 cells 19 to 46 percent", does not
match its own source. results/d34/impact_audit.json gives 19.75 to 49.21 percent for the eight C5 cells of the
RefCOCO family (lowest DeepSeek-Coder-V2-Lite RefCOCO testA, highest Qwen2.5-Coder-7B RefCOCOg test), and 14.93 to
99.89 percent over all 42 audited files. The entry above is left as written; reports quote the JSON values.

## D42 - The specification is delivered through each generator's chat template (recorded 2026-11-27)

**Published configuration:** ViperGPT sent its specification to Codex (code-davinci-002) as a completion prompt.
**Used instead:** every condition, C1 included, is sent to an instruction-tuned checkpoint (Qwen2.5-Coder-7B-Instruct,
DeepSeek-Coder-V2-Lite-Instruct, Yi-Coder-9B-Chat) as one user message wrapped by the model's own chat template with
the generation prompt appended (vipergpt_repro/models/codegen.py lines 73-76; vipergpt_repro/eval/codegen_analysis.py
line 170). The text of the specification is unchanged.
**Why:** the checkpoints available are instruction-tuned; Codex is withdrawn.
**Effect:** not measured. C1's 0.00 for two generators could be partly a format effect and not only a content
effect; the documented causes (string returns, markdown fences) are consistent with either. A completion-format
control on C1 would measure it. Found while answering an external review; recorded before any such control.
**Next-number correction (appended 2026-12-03).** The header of this register read "Next deviation number: D38"
while D38, D39, D40, D41 and D42 were already recorded below it. The header now reads D43. No deviation is
renumbered and no entry is altered; only the counter line is corrected, and this note records what it said before.

## D43 - Detector area filter off (recorded 2026-12-01)
**Official configuration:** cvlab-columbia/viper configs/benchmarks/refcoco.yaml sets
ratio_box_area_to_image_area: 0.03 (local clone, commit 09fe3465).
**Used instead:** 0.0 in every run (src/specguard/eval/execute_refcoco.py line 134; both stacks).
**Reason:** not deliberate; found while checking C1 provenance.
**Effect:** not measured. Detections smaller than 3 percent of the image are kept as candidates.

**D13 note (2026-12-01).** The same official RefCOCO configuration sets crop_larger_margin: False, as
execute_refcoco.py does. For RefCOCO, D13 is therefore not a departure from the official configuration.

## D44 - C1 is the project's base specification, not a released ViperGPT prompt (recorded 2026-12-01)
**Official configuration:** ViperGPT's RefCOCO configuration uses prompts/benchmarks/refcoco.prompt
(16,985 bytes, md5 9af580a6...), whose worked examples return ImagePatch, in completion format.
**Used instead:** prompts/api.prompt (7,645 bytes, md5 acd4c4fe...), added in vipergpt commit a4bfc5e
(2026-08-10). It matches no version of the official api.prompt or chatapi.prompt in the full history of
the local clone (not shallow, commit 09fe3465).
**Effect:** C1 results measure the project's base specification. Statements that C1 is the released or
unmodified prompt are withdrawn. The official RefCOCO prompt is tested in E37.
## D45 - E38 route shares differ from the registration (recorded 2026-12-12)
**Registered:** 535 of 628 rows take the template route T (RefCOCO testA 130, RefCOCO val 346, RefCOCOg test 59).
**Observed in job 34460:** 514 of 628 (RefCOCO testA 126, RefCOCO val 332, RefCOCOg test 56).
**Reason:** not deliberate; found when the result was read against the registration.
**Effect:** 21 rows took the program route instead of the template route, so the route-T and route-P
subsets are not the sets the registration named. The all-rows figures are unaffected in their definition;
the per-route figures (route T: router 49.22, C5-G 48.05, B0 50.00; route P: router and C5-G 4.39, B0 27.19)
are reported for the observed routes, not the registered ones. Both hypotheses are falsified either way.
**Next-number correction (appended 2026-12-12).** The header of this clone read "Next deviation number: D38"
while D38 to D44 were recorded below it. Pull request 1, merged on GitHub on 03 December 2026, had corrected
the counter to D43 but had not been pulled into this clone, so this file predated that change; nothing was
reverted. With D45 now recorded the header reads D46. No deviation is renumbered and no entry is altered.

## D46 - E39: Yi-Coder-9B C3 and C4 run on the 2026 stack after Paper 1 was submitted
**Paper / official configuration:** D27 reduced the 2026-stack Yi-Coder-9B grid to C1, C2 and C5 on RefCOCO testA.
**Used instead:** C3 and C4 on RefCOCO testA are added on 2026-12-12 as E39, executing the archived Phase 1 programs, with a re-execution of C5 as the control.
**Reason:** Paper 1 Table I printed values for these two cells that have no run, record or registration behind them (Open_Items A1). The cells are run so that the table rests on a measurement.
**Effect on results:** D27's statement that no 2026-stack claim is made for Yi C3 and C4 is superseded for RefCOCO testA only. If the measured values differ from Table I, the table is corrected (CR-6).

## D47 - NExT-GQA videos from an unofficial mirror
**Paper / official configuration:** NExT-QA raw videos from the authors' distribution.
**Used instead:** the Hugging Face mirror shuzhig/nextgqa (6.2 GB).
**Reason:** the official route was not reachable in this setting; the mirror was verified against the official files.
**Effect on results:** five annotation files match the official SHA-256; no test video missing; 1,557 of 1,557 videos match the official frame count (within 1) and resolution. No effect expected.

## D48 - SAM 3.1 session start through a keyword filter
**Paper / official configuration:** the sam3 package's start_session as released (commit e5c4f02, latest as of 2026-12-13).
**Used instead:** the multiplex model's init_state is wrapped at run time so that keyword arguments it does not accept are dropped and recorded; the package is not edited.
**Reason:** Sam3BasePredictor.start_session passes offload_state_to_cpu, which the SAM 3.1 multiplex init_state does not accept, so every SAM 3.1 session fails as released (job 34849).
**Effect on results:** the dropped argument had the value False, its default, so behaviour is unchanged; the positive control (job 34862) passed with the filter in place.

## D49 - Image results on SAM 3 (Transformers), video results on SAM 3.1 (sam3 package)
**Paper / official configuration:** roadmap Phase 4 names SAM 3 in video mode.
**Used instead:** SAM 3.1 for all video; SAM 3 stays for all image results.
**Reason:** SAM 3.1 is the current video release (27 March 2026) and has no image model.
**Effect on results:** measured by E40; every Phase 4 statement that compares with an image result carries E40's figures.

## D50 - Two MEVA segments end beyond their source video
**Paper / official configuration:** SurveillanceVQA segment boundaries as annotated.
**Used instead:** the two segments whose annotated end exceeds the source duration are cut at the source's last frame (end_beyond_source in eval/sample_ids/svqa_meva_test_clips_v2.csv).
**Reason:** no frames exist past the end of the source.
**Effect on results:** two of 412 clips are shorter than annotated; their questions are kept and flagged.

Note 2026-12-14: the counter was set to D51 in 2d27dc0 before these four entries were written (the nano edits were not saved); the entries are added here, and the tag e40-e41-registered, first placed on 2d27dc0, was removed and set on the commit that carries the registration text.

## D51 — UCF clip check uses decoded frames, not container duration; cutter retry fix
**Official configuration:** SurveillanceVQA-589K gives UCF clip segments as [start, end] in seconds (UCF_qwen_category.json); no frame-count check is specified. The project cutter (scripts/dataprep/svqa_cut_ucf.py, commit 78972c5) expected round((min(end, container_duration) - start) * fps) frames.
**Used instead:** expected frames = round((min(end, decoded_frames / fps) - start) * fps), with the decoded frame count of each source taken once with ffprobe -count_frames and recorded in data/surveillancevqa/manifests/ucf_source_probe.csv. Cutting (method zip-member-trim-no-seek-v2) is unchanged; only the check changed. In the same patch: a source retained after a failed check is not retried within the same --watch run, and the last manifest row of each clip_id is authoritative (the manifest stays append-only).
**Reason:** the container duration can exceed the decoded video stream. Measured 2026-12-18: Arrest004_x264 container 120.318 s, 3,603 decoded frames (120.1 s); Arrest017_x264 container 114.566 s, 3,432 frames (114.4 s). Their final clips (Arrest004_x264_12, 930 frames; Arrest017_x264_8, 3,432 frames) contained every decodable frame but failed the old check (expected 936 and 3,435). Separately, the old --watch loop re-cut retained sources every poll and appended duplicate rows: 24 extra rows for 8 clips of these two sources (249 rows, 225 clips), not deleted.
**Effect on results:** no clip content changed; the two clips were re-validated without re-cutting and pass (930/930, 3,432/3,432), and both sources were then removed. The number of sources with container duration above decoded duration is measured from ucf_source_probe.csv when cutting completes. Patch tested on a mock source (container 4.3 s, 120 decoded frames) before use; file SHA-256 prefix ac8f654151fc966a before, 9a79e93f9c265ca1 after.

## D52 — MSAD videos for SurveillanceVQA mapped to the official release by an inferred order (provisional)
**Official configuration:** SurveillanceVQA-589K names MSAD videos with a global number (e.g. MSAD_anomaly_videos_Explosion_16; anomaly 1-240, normal testing 241-360, normal training 361-720) and does not publish the original videos or a key-to-file list; its README says to contact the authors for the original videos. Its captioning code takes the name from the file name (4_llava_video_get_caption/process_video.py), so the authors used an MSAD copy with these names. The official MSAD release (Hugging Face Liyun1009/MSAD, gated, revision 3a314ef8d9f152b7a3c4e8df9ae5da1a7df6152d) names files per class or scenario (e.g. MSAD_anomaly/Explosion/Explosion_1.mp4).
**Used instead:** within each class or scenario, SurveillanceVQA keys in ascending global number are paired with the release files in lexicographic order of file name (scripts/dataprep/msad_map.py --force-order lexicographic), after two release naming quirks are normalised (xlsx 'restaurant&bar' = files 'restaurant'; files 'perdestrian' = 'pedestrian'). All 720 keys map one to one; the 269 test-split sources map with none missing (3.34 GB). The mapping CSV stays in data/msad (licence: no redistribution) and is not committed.
**Reason:** three independent checks, run before any video was downloaded, favour lexicographic over numeric order. (1) Duration: the last SurveillanceVQA segment end against frame_num / fps from the release's video_msad_all_720.xlsx; with lexicographic order no segment exceeds the video by more than 0.5 s in 17 of 29 groups (numeric: exceedances in every group); the remaining groups are not decisive because SurveillanceVQA timestamps are imprecise (e.g. five office videos end at 25.0-25.5 s against 20-21 s). (2) Scenario keywords in SurveillanceVQA captions against the xlsx scenario: anomaly videos 182/240 (lexicographic) against 127/240 (numeric); normal testing 44 against 52 (keyword test weak; the duration check is decisive there: 0 against 37 exceedances). (3) Temporal IoU between SurveillanceVQA non-normal segments and the anomaly interval in the release's anomaly_annotation.csv: 0.512 against 0.258 over 240 videos, lexicographic higher in 11 of 11 classes (decision rule fixed before this check was run). Scripts: msad_map.py, msad_scenario_check.py, msad_anomaly_check.py.
**Effect on results:** unmeasured. The mapping is provisional until the SurveillanceVQA authors confirm it; a request is to be sent. If they supply a different mapping, the MSAD clips are re-cut and every MSAD result is recomputed.

## D53 — Two MSAD clips cut across a gap in the source video's timestamps; kept as cut
**Official configuration:** SurveillanceVQA-589K states that clips were split from the original videos according to the "timestamps" field; its cutting code is not published, so whether the times are presentation timestamps or frame index / fps is not documented.
**Used instead:** all MSAD clips are cut by presentation timestamp (scripts/dataprep/svqa_cut_msad.py, the same method as the MEVA and UCF clips). Two clips span a gap in the source: MSAD_normal_testing_videos_358_1 (release file MSAD_normal_testing_97.mp4, segment 0.7-7.4 s) and MSAD_normal_testing_videos_359_1 (MSAD_normal_testing_98.mp4, segment 1.0-7.5 s). Both sources are 30 fps (r_frame_rate = avg_frame_rate = 30/1), start at 1.4 s, and have no frames for 1.000 s and 1.033 s after frame 60 (1.967 to 2.967 s and 1.967 to 3.000 s after the first frame). The clips hold every frame present in their segments (172 and 165 frames against 201 and 195 expected for continuous frames). They are kept, with manifest status ok_source_gap (appended rows; the earlier rows read short).
**Reason:** the clips are complete with respect to the source; a frame-index reading of the timestamps would select a span about 1 s later in these two clips only and cannot be confirmed without the authors' cutting code. The other 356 MSAD clips have no gap inside their segments, so the two readings coincide for them.
**Effect on results:** unmeasured. MSAD results are to be reported with and without these two clips (sensitivity check).

### D52 follow-up (2026-12-18): content check registered before the run
A fourth check of the D52 mapping compares video content with the SurveillanceVQA captions (scripts/dataprep/msad_content_check.py, run on the cluster with Qwen3-VL-8B-Instruct revision 0c351dd; no frame leaves the cluster). For each of the 263 test keys whose file differs between lexicographic and numeric order (83 anomaly), the caption is scored against 8 uniformly sampled frames (longest side 448 px; frames decoded by the ffmpeg of env media) of the lexicographic file, the numeric file and a random file from another class or scenario (seed 0); score = logit("Yes") - logit("No"). Decision rule, fixed before the run: an order is supported if it beats the other order in at least 75 percent of keys with a two-sided sign test p < 0.001, over all keys and over anomaly keys, and beats the random file in at least 75 percent of keys with a higher mean score. Verdicts: LEXICOGRAPHIC_CONFIRMED, NUMERIC_INDICATED, INVALID_CONTROL (neither order beats the random file), INCONCLUSIVE. If LEXICOGRAPHIC_CONFIRMED, D52 is no longer provisional; if NUMERIC_INDICATED, the MSAD clips are re-cut by numeric order; otherwise D52 stays provisional and the SurveillanceVQA authors are asked.

### D52 follow-up result (2026-12-18)

Content check job 35028 completed (scripts/dataprep/msad_content_check.py, sha256 prefix 02013eab752a8663; Qwen3-VL-8B-Instruct revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b; 8 frames, max side 448, seed 0). Verdict under the rule registered before the run (e06041f): LEXICOGRAPHIC_CONFIRMED. Summary: results/msad/msad_content_check_summary.json.

- All 263 keys where the orders differ: lexicographic beats numeric in 262/263 (sign test p = 3.56e-77); lexicographic beats the random file in 263/263 (mean score -0.9582 against -20.2519).
- 83 anomaly keys: lexicographic beats numeric in 83/83 (p = 2.07e-25) and the random file in 83/83.
- Numeric beats the random file in 177/263 keys overall but not on anomaly keys (45/83, p = 0.374).

D52 is no longer provisional. The dry run (--dry-run: no model, Gaussian placeholder scores) returned INVALID_CONTROL, as expected for placeholder scores, and used the same keys and random files (0 mismatches). Limitation: the GPU run was executed once; score repeatability was not tested. The script's torch peak-memory line printed 0.0 GB (logging defect, no effect on scores); the gpumem logger recorded a peak of 18,244 MiB. Per-key results stay in the data directory (chmod 600) and are not committed. The counter is unchanged.

### D54 SurveillanceVQA judge: published SVQA scoring code with an offline judge model (2026-12-18, registered before any judge run)

Source: SurveillanceVQA-589K (fei213/SurveillanceVQA-589K, revision 8f8445fc2d92d2e85f6263feec14f0585608f587), github/10_get_score/1_get_score_CI.py, 2_get_score_DO.py, 3_get_score_CU.py, 4_get_score_TU.py; Git blob ids of the local copies equal the revision's tree (4/4). Read, never executed. The published 2_get_score_DO.py is truncated: it ends inside parse_args at line 200 (help="Path, no closing quote, no final newline; 9,295 bytes, equal to the revision's tree), so that file cannot run as published; its get_score function (lines 135 to 196, which holds the prompts, model and temperature) is complete. Prompts are therefore read from the get_score function of each file only.

What the published code does: judge glm-4-flash through the ZhipuAI API, temperature 0.0; one system prompt per dimension (0 to 5 rubric; close to VideoGPT+ eval/vcgbench_diverse, commit f044aff7b3f71d9ea108c6bb2b49f39be592fe90); one user prompt shared by all four dimensions (it says "factual accuracy score" also for DO, CU and TU) asking for the integer only; parsing int() of the reply with newlines removed; three retries on an exception, then -1; any score outside 0 to 5 stops the whole run (sys.exit). No averaging code is published; the paper defines Avg as 0.25 x (CI + DO + CU + TU).

Deviation: the judge model. GLM-4-Flash (API) is replaced by offline open-weight judges on the cluster: google/gemma-4-12b-it (primary, after download) and Qwen/Qwen3.5-4B revision 851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a (second judge). Everything else follows the published code:
- prompts taken verbatim from the four files by parsing them with Python ast (no retyping), including the shared user prompt;
- greedy decoding (equivalent to temperature 0), max_new_tokens 8;
- the published parsing rule, int() of the reply with newlines removed, valid only in 0 to 5;
- system and user roles passed through each model's chat template; Qwen3.5 with enable_thinking=False; the rendered prompt of the first item is stored for audit.
Difference in failure handling: our run does not stop on a failed parse; the item is recorded as parse_fail, receives no score, and the number of such items is reported.

Smoke test (pipeline check only; produces no accuracy number and no table entry): 20 test items (10 from normal-clip files, 10 from abnormal-clip files, distinct files, seed 0) from extracted/test_datasets; two conditions per item, identity (prediction = reference answer) and mismatch (prediction = the answer of an item from another file and another category, different text); 4 dimensions; 160 judge calls. Pass rule, fixed now: parse_fail 0 of 160; median identity score at least 4 and median mismatch score at most 1 in every dimension. On failure the judge setup is corrected and the change recorded before any further run.

Validity: no judge score enters a table before agreement with about 200 manually checked items (agreement and Cohen's kappa) has been measured. Full outputs (with question and answer text) stay in the data directory; only summaries are committed.
