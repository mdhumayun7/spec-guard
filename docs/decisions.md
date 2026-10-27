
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

