# Deviation Register

Continues from mdhumayun7/Vipergpt docs/deviations.md (D1–D19).
Next deviation number: D23.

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
