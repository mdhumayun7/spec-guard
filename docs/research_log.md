## 2026-09-26 — Phase 1: B0 full-split runs (jobs 31445, 31482)

### B0 RefCOCO testA full split (job 31445)
- samples: 5657, seed=4 seeded shuffle
- accuracy IoU>=0.5: 53.40%
- mean IoU: 0.5280
- spatial n=3015: 44.71%
- non-spatial n=2642: 63.32%
- archived: results/phase1_summaries/b0_refcoco_testA_full.json

### B0 RefCOCO+ testA full split (job 31482)
- samples: 5726, seed=4 seeded shuffle
- accuracy IoU>=0.5: 49.00%
- mean IoU: 0.4944
- spatial n=596: 30.54%
- non-spatial n=5130: 51.15%
- archived: results/phase1_summaries/b0_refcocop_testA_full.json

### Notes
- Full-split numbers slightly lower than 500-sample file-order results (54.20/50.40)
- RefCOCO+ spatial gap confirmed on full split: 30.54% vs 51.15% (596 samples)
- b0attr programs ready: exp/programs/b0attr_refcoco_testA_full.jsonl, b0attr_refcocop_testA_full.jsonl
- b0attr jobs not yet queued (two-job limit was occupied)


## 2026-09-26 — Phase 1: B0 full-split runs (jobs 31445, 31482)

### B0 RefCOCO testA full split (job 31445)
- samples: 5657, seed=4 seeded shuffle
- accuracy IoU>=0.5: 53.40%
- mean IoU: 0.5280
- spatial n=3015: 44.71%
- non-spatial n=2642: 63.32%
- archived: results/phase1_summaries/b0_refcoco_testA_full.json

### B0 RefCOCO+ testA full split (job 31482)
- samples: 5726, seed=4 seeded shuffle
- accuracy IoU>=0.5: 49.00%
- mean IoU: 0.4944
- spatial n=596: 30.54%
- non-spatial n=5130: 51.15%
- archived: results/phase1_summaries/b0_refcocop_testA_full.json

### Notes
- Full-split numbers slightly lower than 500-sample file-order results (54.20/50.40)
- RefCOCO+ spatial gap confirmed on full split: 30.54% vs 51.15% (596 samples)
- b0attr programs ready in exp/programs/
- b0attr jobs not yet queued (two-job limit was occupied)

## 2026-09-26 (continued) — b0attr full-split results (jobs 31492, 31493)

Pre-registered experiment from state document. Question: is CLIP selection loss
architectural (crop-only design) or a ranking weakness?

### b0attr RefCOCO testA full split (job 31492)
- samples: 5657
- accuracy IoU>=0.5: 32.08%
- mean IoU: 0.3331
- spatial n=3015: 28.92%
- non-spatial n=2642: 35.69%
- archived: results/phase1_summaries/b0attr_refcoco_testA_full.json

### b0attr RefCOCO+ testA full split (job 31493)
- samples: 5726
- accuracy IoU>=0.5: 30.58%
- mean IoU: 0.3242
- spatial n=596: 17.95%
- non-spatial n=5130: 32.05%
- archived: results/phase1_summaries/b0attr_refcocop_testA_full.json

### Reading against pre-registered predictions
- Prediction A (>>28.60): loss is architectural, survives even with spatial
  language stripped, X-VLM not clearly motivated by this alone
- Prediction B (~28.60): ranking itself is weak, X-VLM worth building
- Outcome: RefCOCO b0attr = 32.08% vs b0clip archived = 28.60%, a difference of
  +3.48 points. This is a modest improvement, not a dramatic jump. Reading:
  closer to prediction B than A. Stripping spatial language gives a small gain,
  but CLIP still recovers far less than the detector ordering itself (54.20%
  on B0). The crop-only design is part of the problem but not the whole story;
  CLIP ranking remains weak even on a spatially-clean query. This keeps X-VLM
  motivated as in Milestone 5, but tempers the strength of the architectural
  claim. [Judgment]

## 2026-09-27 — Generation job failures: diagnosis (jobs 31505, 31506, 31509)

Three grid-generation jobs failed before completing. Two distinct causes.

### Cause 1: time limit (job 31505, DeepSeek)
- Ran 10:00:00 and was killed: .err shows CANCELLED ... DUE TO TIME LIMIT
- At kill time it had reached 4320/5657 on its FIRST cell of eight
- DeepSeek-V2-Lite runs at batch size 2 (D17), roughly 27 samples/min
- Eight full-split cells cannot finish inside a 10-hour wall clock
- Fix: --time=UNLIMITED in scripts/run_grid_gen.sh

### Cause 2: node1 at full shard capacity (jobs 31506, 31509, both Qwen-7B)
- Both cancelled by uid 0 at almost exactly 2h44m elapsed (02:44:12, 02:44:27)
- sacct shows CANCELLED by 0, ExitCode 0:0 - externally killed, not a crash
- .err has no CUDA OOM and no Python traceback
- Both had been allocated their full requested 25 shards and were generating
  normally before the kill
- At the time both ran, node1 was at 94/94 shards allocated:
  shrikant 10 + guest_hpc8 47 + dpr 4 + dpr 8 + mazaveri 25 = 94
- DeepSeek on node2 over the same window was not cancelled
- Reading: the kill correlates with node1 sitting at exact full capacity, not
  with this job requesting too few shards. [Judgment]
- Fix: --nodelist=node2 while node1 is saturated; keep headroom on the node

### Resubmitted
- 31535 DeepSeek, 45 shards, node2, UNLIMITED - RUNNING
- 31539 Qwen-7B, 50 shards, node2, UNLIMITED - PENDING (Priority)

### Note for future runs
Check free shards before submitting:
  sinfo -N -o "%N %G" and
  sacct --allusers --state=RUNNING --format=JobID,User,AllocTRES,NodeList -p
Submitting into a node already at capacity has now cost two generation jobs.


## 2026-09-28 - Corrections to entries of 2026-09-26 and 2026-09-27

Earlier entries are left as written. This entry supersedes the statements listed below.

### b0attr against b0clip (supersedes the reading in "b0attr full-split results", 2026-09-26)
- That entry compared b0attr on full testA RefCOCO (32.08%, n=5657) with the archived b0clip figure 28.60. The 28.60 comes from a 500-sample file-order slice, so the two are not on the same samples. The +3.48 difference and the reading "closer to prediction B than A" are withdrawn.
- The pre-registered question needs b0clip on full testA. RefCOCO is running (job 31636, exp/programs/b0clip_refcoco_testA_full.jsonl); RefCOCO+ is not yet queued.
- Like-for-like results now available (results/phase1_stats/b0_vs_b0attr_*.json, paired bootstrap 95% CI, per-sample resampling, clustering by ref_id ignored):
  RefCOCO B0 53.40 vs b0attr 32.08, difference -21.32 (-22.87, -19.75).
  RefCOCO+ B0 49.00 vs b0attr 30.58, difference -18.42 (-19.98, -16.87).

### Subset figures in the B0 entry of 2026-09-26 (see D21)
- The spatial and non-spatial figures printed in that entry (RefCOCO 44.71 / 63.32, RefCOCO+ 30.54 / 51.15) used the exp/make_programs.py label. With the handover lexicon applied to the query text they are RefCOCO 44.69 (n=3014) / 63.34 (n=2643) and RefCOCO+ 30.64 (n=594) / 51.13 (n=5132). Overall accuracies are unchanged.

### Generation job failures (supersedes "Cause 2" in the entry of 2026-09-27)
- Established: jobs 31506 and 31509 (Qwen-7B, node1) show CANCELLED by 0, ExitCode 0:0, elapsed 02:44:12 and 02:44:27, and no CUDA OOM or traceback in .err.
- Not established: the cause. For 31509 the concurrent jobs listed by sacct sum to 94 of 94 shards. For 31506 the sacct query started at 00:00, so load before midnight was not seen, and the listed concurrent jobs sum to only 86. Full node1 capacity is therefore a correlation for one job and unchecked for the other. The similar elapsed times are unexplained. The cause should be asked of the HPC administrators.
- The Qwen job that actually ran after the failures was 31623 (55 shards allocated on node2), not 31539; the outcome of 31539 was not checked.
- Additional finding: jobs that were killed left partial programs.jsonl files, and scripts/run_grid_gen.sh skipped those cells as already generated. Affected cells: DeepSeek RefCOCO C1 (4320 of 5657), Qwen-7B RefCOCO C4 (208 of 5657) and C5 (176 of 5657). The directories were renamed *_PARTIAL<count>, nothing was deleted, and scripts/run_grid_gen_v2.sh skips a cell only when programs.jsonl has the full count (5657 RefCOCO, 5726 RefCOCO+).


## 2026-09-29 - b0clip RefCOCO full testA and the paired b0attr comparison (job 31636)

b0clip on full RefCOCO testA (exp/programs/b0clip_refcoco_testA_full.jsonl, run 20260928T205908, 5657 samples):
accuracy 32.23%, mean IoU 0.3388, spatial (handover lexicon) 29.16, non-spatial 35.72.
Job 31635 created an empty run directory of the same tag and was cancelled after 23 s; that directory is renamed *_EMPTY_31635.

Paired comparison with b0attr on identical samples (results/phase1_stats/b0clip_vs_b0attr_refcoco.json, 10000 bootstrap resamples per sample, clustering by ref_id ignored):
difference b0attr minus b0clip -0.14 points (95% CI -0.87 to 0.58), exact McNemar b/c 223/215, p 0.74.
Spatial subset -0.23 (-1.56, 1.13). Non-spatial subset -0.04 (-0.26, 0.19), b/c 5/4.

Reading against the pre-registered table: the outcome is approximately equal to b0clip, which the state document maps to "ranking itself is weak for this model; X-VLM worth building". This is RefCOCO only; RefCOCO+ b0clip has not been run, so no decision is recorded yet. b0attr removes spatial words from the text but does not change the crop-only input, so it tests one remedy only.
The earlier +3.48 in the entry of 2026-09-26 was an artefact of comparing full testA with a 500-sample slice: the same b0clip condition scores 28.60 on that slice and 32.23 on full testA.
The origin of the 9 discordant non-spatial pairs (5/4) is not yet established; a check on program equality is pending.


## 2026-09-29 (continued) - Program equality check on b0attr against b0clip

- Non-spatial queries with identical b0attr and b0clip programs: 2491, discordant outcomes: 0. Non-spatial queries with different programs: 152, discordant outcomes: 9. All 9 non-spatial discordant pairs therefore come from a difference in the query text, not from run-to-run variation. Execution gave identical outcomes on identical programs in this comparison (one comparison only).
- The difference comes from visual_only() in exp/make_programs.py: its last two loops strip leading articles and trailing stopwords or pronouns from every query, including non-spatial ones. b0attr is therefore not only "spatial words removed"; the statements to that effect in the entries of 2026-09-26 and 2026-09-29 are to be read with this qualification. Not all 152 queries were inspected individually.
