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
