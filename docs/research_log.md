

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


## 2026-09-29 - RefCOCO full testA: first Qwen-7B and DeepSeek executions, provenance, cancellations

Executions (accuracy IoU>=0.5, single greedy run, scorer eval/execute_refcoco.py, 5657 samples; subsets by the handover lexicon; records in results/phase1_records, comparisons in results/phase1_stats):
- B0 53.40 (spatial 44.69, non-spatial 63.34). Qwen-7B C1 0.00, C2 38.66 (33.94 / 44.04). DeepSeek C4 44.14 (36.96 / 52.33), C5 49.96 (40.68 / 60.54).
- Qwen C1 to C2: +38.66, ref_id cluster 95% CI (36.99, 40.29). DeepSeek C4 to C5: +5.82 (4.62, 7.02); non-spatial +8.21 (6.25, 10.21), spatial +3.72 (2.17, 5.20). B0 minus DeepSeek C5: +3.45 points for B0, cluster CI (1.79, 5.11).
- McNemar p-values in the stats files are per sentence and do not account for clustering; the CIs are the basis for statements. Single run, no seed variance.
- Outstanding for RefCOCO: DeepSeek C1 (programs being regenerated, job 31656), DeepSeek C2 (job 31657), Qwen C4 and C5.

DeepSeek RefCOCO+ C1: 8 of 5726 programs parse (0.1%); the archived 500-sample run gave 3 of 500. The programs re-define ImagePatch inside a markdown fence and do not define execute_command; the behaviour is the same as before, not a fault of this run.

Provenance: eval/execute_refcoco.py, eval/metrics.py and the six files under src/specguard/api and src/specguard/tools/legacy are byte-identical to the legacy vipergpt_repro files. All runs used PYTHONPATH=vipergpt/src, legacy repository at commit 945904b (tag v1.0-report-sept2026).

Cancelled jobs, all CANCELLED by 0, ExitCode 0:0, no OOM and no traceback in .err: 31506 and 31509 (node1, 2h44m each), 31639 (node2, 2h00m), 31643 (node2, 6h01m). Jobs that ran to completion on the same nodes: 31535 (32h), 31623 (9h40m), 31636 (2h16m), 31642 (5h07m). The cause is not known. The qos normal shows PreemptMode cluster and an empty Preempt list. The administrators are to be asked.

Handling: a run directory of job 31657 (ds_refcoco_c2) was renamed by mistake while the job was running and was renamed back before the job finished a cell. Rule from now on: nothing under outputs/runs is renamed or moved while a job of this project is running.


## 2026-09-29 (late) - GPU memory trace of a completed run and the cancellations of 31643 and 31657

- Job 31672 (DeepSeek C2, RefCOCO, 60 shards, node1) completed in 44m42s. Its own process memory (nvidia-smi, sampled every 30 s, pids of the job only) rose to 33544 MiB by sample ~1930 and 35968 MiB by sample ~5180; peak 35968 MiB.
- The shard limit formula in /etc/slurm/gpu_shard_prolog.sh.old is 1019 MiB per shard (95830 // 94). The live prolog file was not found; the .old file is the only source. Limits: 30 shards 30570 MiB, 35 shards 35665 MiB, 60 shards 61140 MiB.
- Pre-stated prediction: the cancelled runs 31657 (30 shards, cancelled at sample ~1810) and 31643 (35 shards, cancelled at sample ~5150) should coincide with the memory of this run crossing 30570 and 35665 MiB. Observed first samples above the limit: 30570 at sample ~1840, 35665 at sample ~5180. Both cancellation points lie inside the 30 s sampling window before those samples.
- Reading: consistent with cancellation when the job's GPU memory exceeds the shard limit. Not established: the content of /opt/gpu_shard_monitor.sh has not been read, the memory trace comes from a different run than the cancelled ones, and no memory trace exists for the earlier cancellations 31506, 31509 (generation) and 31639 (Qwen execution).
- The plateau shape (flat, then a step) suggests cached allocator memory; the peak depends on the inputs seen, so a peak measured for one cell does not transfer to another.


## 2026-09-29 (night) - Cancellation mechanism: /opt/gpu_shard_monitor.sh read

- The script (read from the file) checks every 15 s each /var/run/slurm-gpu-shards/<jobid>.limit, sums the GPU memory of all PIDs of the job (scontrol listpids, nvidia-smi), sets a warning comment when the sum exceeds the limit, and runs scancel when the job is still above the limit 30 s later. scancel by root gives State CANCELLED by 0.
- Limit per job = 1019 MiB x shards (from gpu_shard_prolog.sh.old; live prolog not found).
- This is consistent with all recorded cancellations (CANCELLED by 0, ExitCode 0:0, no OOM, no traceback) and with the crossing points of the trace of job 31672 (entry above). Not verified: that the monitor on the compute nodes is identical to this file; memory traces for 31506, 31509, 31639 do not exist.
- The earlier statement in this log that shard size does not explain the pattern (entry 2026-09-29, cancelled jobs) is withdrawn.
- Rule from now on: shards >= 1.15 x measured peak MiB / 1019; unmeasured cells run with 50 shards and the gpumem log.


## 2026-09-30 - RefCOCO execution results: Qwen C5, DeepSeek C1

- Qwen-7B C5: 47.11% (spatial 38.16, non-spatial 57.32); peak GPU memory of the job 19580 MiB at 50 shards (job 31673). B0 minus Q7-C5 = +6.29 points, ref_id cluster 95% CI (4.55, 8.01). Q7 C2 to C5 = +8.45 (7.20, 9.70); non-spatial +13.28 (11.32, 15.29), spatial +4.21 (2.63, 5.82). Single greedy run.
- DeepSeek C1 (job 31676): 0.00%, 5644 of 5657 programs raise SyntaxError; 13 of 5657 programs parse; 8 define execute_command; 5647 contain class ImagePatch. Same pattern as DeepSeek RefCOCO+ C1. This value is a property of unusable output (fenced class re-definition), not a measured effect of the C1 specification alone; the D19 length limit has not been excluded as a cause.
- Qwen C1 is also 0.00%, but there 99.9% of programs parse; the two zeros have different causes and are not pooled.


### Addendum 2026-09-30: DeepSeek C1 RefCOCO token length
5644 of 5657 DeepSeek C1 RefCOCO programs are at least 315 tokens long (maximum 320 = max_new_tokens, D19), the same pattern as RefCOCO+ (5718 of 5726). A control with max_new_tokens=512 has not been run, so the length limit is neither confirmed nor excluded as the cause of the unusable output.


## 2026-09-30 - Pre-registered prediction for the D19 control (not yet run)

Control: DeepSeek-Coder-V2-Lite, prompt api.prompt (C1), RefCOCO+ testA, first 500 samples in file order, greedy, max_new_tokens=512 instead of 320.
Recorded before the run. Reference: with 320 tokens, 8 of 5726 programs parse on the full split and 3 of 500 on the archived 500-sample slice.
- If the length limit is the main cause of the C1 failure: at least 250 of 500 programs parse.
- If the limit is not the main cause: fewer than 50 of 500 parse.
- Between 50 and 249 of 500: partly caused, reported as such.
The thresholds are fixed here and are not changed after the result.


## 2026-09-30 - RefCOCO+ results: Q7 C5, b0clip, and paired comparisons

- Q7 C5 43.05 (spatial 17.17 n=594, non-spatial 46.04 n=5132), job 31680. b0clip 30.95 (job 31681; subset counts 596/5130 in the summary use the make_programs label, D21). Q7 C2 28.55 (job 31677).
- ref_id cluster 95% CI: Q7 C2 to C5 +14.50 (13.03, 15.94); B0 minus Q7 C5 +5.96 (4.84, 7.08); b0attr minus b0clip -0.37 (-0.66, -0.09), spatial -2.86 (-5.19, -0.66), non-spatial -0.08 (-0.25, 0.08). Single greedy run.
- The gpumem logs of 31680 and 31681 cover both jobs (pgrep matches every execute_refcoco process on the node), so their peak of 35070 MiB is a sum and invalid. Per-PID peaks: 22570 and 12500 MiB. Which PID belongs to which job was not verified from the pids= line.
- b0attr and b0clip are approximately equal on RefCOCO and RefCOCO+. The pre-registered reading (ranking itself weak) holds on both datasets for this generator-free control; b0attr also strips articles and trailing pronouns (visual_only), so it is not a pure spatial-word removal.
- Rule: no two eval jobs on the same node while the gpumem logger uses pgrep on execute_refcoco.


## 2026-10-01 - RefCOCO+ complete: Q7 C4 38.02, DS C2 25.31, DS C4 39.52, DS C5 43.26, Q7 C1 0.00, DS C1 0.00; all 16 cells executed

- Job 31692 Q7 C4 38.02; 31693 DS C2 25.31 (728 SyntaxError, D19 not excluded); 31694 DS C4 39.52; 31702 DS C5 43.26; 31703 Q7 C1 0.00 (programs run, no execute_command in 2257, output not a box); 31706 DS C1 0.00 (5718 SyntaxError, D19 not excluded). Single greedy run.
- ref_id cluster 95% CI: DS C4 to C5 +3.74 (2.27, 5.21), spatial +1.01 (-2.81, 4.71); B0 minus DS C5 +5.75 (4.40, 7.06); B0 minus DS C4 +9.48 (7.98, 11.00); Q7 C2 to C4 and C4 to C5 in stats files.
- B0 above C5 on both generators and both datasets with CI away from zero.
- Peaks per job (single job on node): Q7 C4 28168, DS C2 32110, DS C4 28312, DS C5 28874, Q7 C1 27394 MiB.


## 2026-10-01 - D19 control result (pre-registered prediction of 2026-09-30)

Job 31708: DeepSeek-Coder-V2-Lite, prompt api.prompt (C1), RefCOCO+ testA, first 500 samples in file order (load_queries is deterministic), greedy, batch 2, max_new_tokens 512. Output directory outputs/runs/20260930T203022__nogit__m1_refcoco+_testA_DeepSeek-Coder-V2-Lite_base_greedy_D19_512.
Result: 103 of 500 programs parse (3 of 500 at 320 tokens on the archived slice; 8 of 5726 on the full split).
Pre-registered reading: at least 250 = limit is the main cause; fewer than 50 = not the main cause; between = partly. 103 falls between: the 320-token limit is a partial cause. 397 of 500 still do not parse, so other causes remain (not separated by this run).
Parse rate only; the control programs were not executed, so no accuracy is reported. Peak GPU memory of the job 32892 MiB at 45 shards.
Consequence: DeepSeek C1 and C2 results stay qualified as length-limited (D19); they are not corrected.


## 2026-10-01 - Yi-Coder-9B C4 on RefCOCO+ full testA (job 31707, 60 shards, node1)

Generated 5726 programs, 5661 parse. Elapsed 7h53m52s. Peak GPU memory of the job 26546 MiB (gpumem log, one generation job on the node).
Bare-noun statistic on find() arguments: Yi-Coder-9B 6698 calls, mean 1.06 words, 94.5% single word; Qwen-7B 96.3%; DeepSeek-V2-Lite 85.9% (C4, RefCOCO+). The earlier 96.6% for Yi-Coder came from a 500-sample slice and is replaced by 94.5% for the full split.
The Yi-Coder programs were not executed; no accuracy is reported for them.


## 2026-10-01 - D19 control: execution of the 512-token programs (job 31761)

The 500 programs of the 512-token control (first 500 RefCOCO+ testA samples, DeepSeek C1, 103 parse) were executed with the same scorer: accuracy IoU>=0.5 0.00 percent (0 of 500). Errors: SyntaxError 390, NameError 49, ImportError 11, IndentationError 7, AttributeError 4, program did not define execute_command 2.
Reading (descriptive; the pre-registered parse-rate reading 'partly' is unchanged): removing the 320-token limit raised the parse rate from 3 to 103 of 500 but did not produce a correct box in this slice. The limit is a partial cause of unparsable output but not the only reason the C1 programs fail. Single greedy run.


## 2026-10-01 - Yi-Coder-9B C4 on RefCOCO+ full testA, execution (job 31759, 50 shards, node1)

Accuracy IoU>=0.5 41.49 percent (spatial 16.84 n=594, non-spatial 44.35 n=5132). Elapsed 2h52m54s. Peak of the gpumem log 28312 MiB, identical to the DeepSeek C4 value; not separately verified per PID. Errors: AttributeError 111, SyntaxError 62, TypeError 40, NameError 24, IndexError 18, others small. Single greedy run; paired comparisons in results/phase1_stats (b0_vs_yi_c4, q7_c4_vs_yi_c4, ds_c4_vs_yi_c4).
## 2026-10-08 — C3 (api_depth.prompt) generation and first C3 execution

Generation (programs archived in results/phase1_programs/, MANIFEST rows added in f745df3):
- 31779 Qwen C3 RefCOCO: COMPLETED 01:51:21, generated 1 skipped 0 failed 0, peak 26664 MiB at 40 shards, parses 5648/5657.
- 32023 Qwen C3 RefCOCO+: COMPLETED 02:27:07 node2, peak 22114 MiB at 40 shards, parses 5694/5726.
- 32025 DeepSeek C3 RefCOCO: COMPLETED 03:33:49 node1, peak 33154 MiB at 45 shards, parses 5644/5657.
- 32042 DeepSeek C3 RefCOCO+: COMPLETED 03:46:16 node1, peak 33154 MiB at 45 shards, parses 5704/5726.

Execution:
- 32048 Qwen C3 RefCOCO (tag q7_refcoco_c3_testA_full): COMPLETED 02:21:21 node2, peak 27884 MiB at 50 shards, n=5657, accuracy IoU>=0.5 35.60, mean IoU 0.3652, 307 error returns. Not oracle.

Paired stats (cluster CI, ref_id), gates passed:
- Q7-C2 -> Q7-C3 RefCOCO: all -3.06 (-4.42, -1.66); spatial +1.82 (0.27, 3.40); non-spatial -8.63 (-10.90, -6.32).
- Q7-C3 -> Q7-C4 RefCOCO: all +7.23 (6.02, 8.47); spatial +0.70 (-0.63, 1.95); non-spatial +14.68 (12.61, 16.76).
- B0 vs Q7-C3 RefCOCO: all -17.80 (-19.88, -15.71); spatial -8.93 (-11.85, -6.10); non-spatial -27.92 (-30.45, -25.41).

Housekeeping:
- 32016, 32024, 32046 cancelled manually by the user (not by /opt/gpu_shard_monitor.sh).
- 32016 left a partial run directory 20261007T103136__nogit__m1_refcoco+_testA_7B_depth_greedy (stopped at 48/5726). Left in place, excluded from archiving.
- Correction: commit cc8c3b2 message contains a literal parses=<N>; measured value is parses=5644/5657.
- Pending: 32081 (Qwen C3 RefCOCO+ exec, node1, 50 shards), 32082 (DeepSeek C3 RefCOCO exec, node2, 50 shards).


## 2026-10-09 to 2026-10-27 - C3 completion, Yi-Coder-9B grid, controls, RefCOCOg

### C3 execution (remaining cells)
- 32081 Qwen C3 RefCOCO+: COMPLETED 04:38:47 node1, peak 24116 MiB at 50 shards, n=5726, accuracy 26.91, mean IoU 0.2929, 531 error returns.
- 32127 DeepSeek C3 RefCOCO+: COMPLETED 04:09:17 node2, peak 35934 MiB at 50 shards, accuracy 36.13.
- 32147 DeepSeek C3 RefCOCO: COMPLETED 01:41:00 node1, peak 29606 MiB at 50 shards, accuracy 42.32.
Paired stats, ref_id cluster CI, all gates passed:
- Qwen RefCOCO+: C2 to C3 -1.64 (-3.17, -0.12); C3 to C4 +11.11 (9.72, 12.49); B0 vs C3 -22.09 (-23.81, -20.41).
- DeepSeek RefCOCO: C2 to C3 +11.67 (10.17, 13.20); C3 to C4 +1.82 (0.62, 3.00); B0 vs C3 -11.08 (-12.86, -9.24).
- DeepSeek RefCOCO+: C2 to C3 +10.83 (9.28, 12.43); C3 to C4 +3.39 (2.14, 4.61); B0 vs C3 -12.87 (-14.26, -11.45).

### C3 controls (eval/c3_controls.py, results/phase1_stats/c3_controls.json)
- Share of non-spatial programs calling a depth function, C3 vs C4: Qwen RefCOCO 41.81 vs 7.04; Qwen RefCOCO+ 37.67 vs 6.10; DeepSeek RefCOCO 17.22 vs 5.56; DeepSeek RefCOCO+ 19.06 vs 6.35. Correlational only.
- DeepSeek C2 to C3 split by the D19 limit: RefCOCO at limit (n=513) 0.00 to 47.76, below limit (n=5144) 33.71 to 41.78 (+8.07); RefCOCO+ at limit (n=564) 0.18 to 39.01, below limit (n=5162) 28.05 to 35.82 (+7.77). Point estimates, no CI. The first run reported gates_passed False because of a key overwrite in the script; after the fix the values were unchanged and the gates passed.

### Yi-Coder-9B full grid (decision 2026-10-13)
- Generation 32327 (RefCOCO+ C1, C2, C3, C5): COMPLETED 20:25:54 node1, peak 27314 MiB at 40 shards; parses 5372, 5674, 5670, 5631 of 5726.
- Generation 32414 (RefCOCO C1 to C5): COMPLETED 1-23:16:11 node2, peak 27194 MiB at 40 shards; parses 5344, 5619, 5599, 5618, 5565 of 5657.
- Execution 32722 (RefCOCO+, 4 cells) 07:46:33 and 32724 (RefCOCO, 5 cells) 07:16:47, both node2, failed 0. The two jobs shared node2; their gpumem peaks are combined and not used.
- Accuracy: RefCOCO C1 4.03, C2 45.24, C3 40.39, C4 45.13, C5 46.53; RefCOCO+ C1 0.40, C2 34.67, C3 35.31, C5 43.00.
- Paired stats (RefCOCO; RefCOCO+): C1 to C2 +41.21 (39.58, 42.87); +34.26 (32.66, 35.94). C2 to C3 -4.84 (-5.97, -3.73); +0.65 (-0.39, 1.66). C3 to C4 +4.74 (3.64, 5.85); +6.18 (5.01, 7.40). C2 to C4 -0.11 (-1.13, 0.90); +6.83 (5.63, 8.05). C4 to C5 +1.40 (0.27, 2.52); +1.50 (0.21, 2.76). B0 vs C5 -6.88 (-8.61, -5.12); -6.01 (-7.15, -4.88). B0 vs C4 RefCOCO -8.27 (-10.19, -6.34).
- Token limit: see D19 addendum of 2026-10-25.

### Cross-generator stats at C5
RefCOCO: Qwen to DeepSeek +2.85 (1.68, 4.01); Qwen to Yi -0.58 (-1.68, 0.50); DeepSeek to Yi -3.43 (-4.58, -2.26). RefCOCO+: +0.21 (-1.10, 1.58); -0.05 (-1.16, 1.06); -0.26 (-1.62, 1.08). Best generator: DeepSeek-Coder-V2-Lite (docs/decisions.md).

### Bare-noun statistic
eval/bare_noun.py, AST method, all 30 programs files in results/phase1_stats/bare_noun.json. Reproduces the logged C4 RefCOCO+ shares: Yi 94.54, Qwen 96.26, DeepSeek 85.89. Call count for Yi is 6644 against the logged 6698; the earlier method was not archived.

### RefCOCOg UMD test
- Source and build: D24. eval/verify_hf_refs.py gates passed; eval/build_refcocog.py gates 5023 refs, 9602 sentences, 2600 images, 0 box mismatches; codegen_analysis.load_queries returns 9602.
- Wiring: scripts/run_grid_gen_v4.sh, scripts/run_exec_batch_v2.sh, scripts/run_eval_v2.sh (SPLIT environment variable, default testA); eval/check_programs.py and eval/paired_stats.py entries for n=9602 (3453 spatial); eval/make_sample_manifest.py parameterised by split, the existing RefCOCO and RefCOCO+ manifests regenerated byte-identical.
- B0 programs exp/programs/b0_refcocog_test_full.jsonl. The exp/make_programs.py flag marks 3457 spatial; the canonical partition is 3453 (decisions 2026-10-25).
- 32734 B0 execution: COMPLETED 01:42:32 node2, peak 11334 MiB at 44 shards, n=9602. Not reported until paired stats.
- 32733 Qwen generation C2, C4, C5: COMPLETED 17:20:38 node2; parses 9019, 9476, 9528 of 9602. Peak not used (node shared with 32736 from 2026-10-25 15:24).
- 32736 DeepSeek generation C2, C4, C5: COMPLETED 1-10:57:18 node2, 44 shards; parses 8098, 9449, 9580. Peak not used.
- 32754 Qwen execution C2, C4, C5 (24 h limit, needed for backfill): COMPLETED 20:00:03 node2, executed 3, failed 0. Not reported until paired stats.
- 32785 DeepSeek execution C2, C4, C5: submitted 2026-10-27, running.
- Token-limit check (eval/truncation_check.py): Qwen at limit 210, 90, 28; accuracy below limit 25.97, 34.60, 36.20 (acc_all matched the logs). DeepSeek, programs only: at limit 359, 272, 39.
- DeepSeek C2 parse failures (1504): 317 start with an unclosed code fence and contain no execute_command; 73 end with a helper function whose body is only a comment; 1113 are incomplete at the last line after extract() removed the text before def execute_command. Consistent with exhaustion of the 320-token budget by text before the function; the token count of a saved program is therefore a lower bound on generated tokens. Raw generations are not archived. No repair is applied (decisions 2026-10-27).

### Housekeeping
- Cancelled by the user (not by /opt/gpu_shard_monitor.sh): 32082, 32124, 32328, 32723, 32735, 32753, 32784. 32721 was submitted without its cells file and exited on the usage
- Untracked stray file "=" in the repository root; not committed.

## 2026-10-27 - Phase 1 tables generated from archived JSON; archive correction
- eval/make_tables.py builds results/tables/phase1_results, phase1_subsets and phase1_significance (Markdown and LaTeX) from results/phase1_stats and results/phase1_summaries only. A cell enters only through a gated paired-statistics file with ref_id cluster CI, and each value is cross-checked against its summary file; tags containing "oracle" are excluded. Current output: 36 cells, 58 comparisons, no mismatch.
- Archive correction: results/phase1_summaries/b0_refcocop_testA_full.json archived in commit 0f85776 was a 10-sample smoke-test summary (tag smoke_test, n=10). The records file and all statistics were correct (5726 records, accuracy 49.00). Replaced with the summary of run 20260926T162455__nogit__m2_b0_refcocop_testA_full in commit d995424; the MANIFEST row was updated. All other summaries carry a tag that matches their filename.
- B0-clip vs B0-attr RefCOCO rerun with --cluster (results/phase1_stats/b0clip_vs_b0attr_refcoco_cluster.json): diff -0.14, cluster CI (-0.92, 0.64), gates passed.


## 2026-10-27 to 2026-10-28 - RefCOCOg completed; D19 controls on RefCOCOg

### Jobs
- 32785 DeepSeek RefCOCOg execution C2, C4, C5 (no time limit): COMPLETED 09:42:29 node2, executed 3, failed 0. Accuracy C2 26.67, C4 38.51, C5 41.52. Peak not used (node shared with the control jobs).
- 32784 was cancelled by the user after about 6 s; it left an empty run directory 20261027T152201__nogit__m2_ds_refcocog_c2_test_full. Left in place, not archived.
- 32786 D19 control generation, DeepSeek C2 RefCOCOg, first 500 queries, 512 tokens: COMPLETED 01:00:14 node2, peak 32904 MiB at 44 shards; parses 491 of 500 (main run, same queries: 428).
- 32795 and 32796 were cancelled by the user to change the time limit for backfill. 32797 executed the C2 control: COMPLETED 00:11:40 node2, accuracy 31.00 (main run, same queries: 26.20).
- 32805 D19 control generation, DeepSeek C4 RefCOCOg: COMPLETED 00:34:29 node2, peak 33524 MiB at 44 shards; parses 500 of 500 (main run: 494).
- 32809 executed the C4 control: COMPLETED 00:19:47 node1, accuracy 39.40 (main run, same queries: 39.00).

### RefCOCOg paired statistics (ref_id cluster CI, K=5023, gates passed, 3453 spatial)
- B0 52.73.
- Qwen: C2 to C4 +8.82 (7.75, 9.92); C4 to C5 +1.83 (0.77, 2.89); B0 vs C5 -16.59 (-17.81, -15.34).
- DeepSeek: C2 to C4 +11.84 (10.72, 12.94); C4 to C5 +3.01 (1.92, 4.13); B0 vs C5 -11.21 (-12.40, -10.00).
- Qwen C5 to DeepSeek C5: +5.38 (4.39, 6.37).

### Other
- Token-limit analysis and both controls are recorded in the D19 addendum of 2026-10-28.
- scripts/run_d19_control_v2.sh takes dataset, split and prompt from the environment; defaults unchanged.
- Tables regenerated from archived JSON: 43 cells, 65 comparisons, no mismatch.
## 2026-10-28 - Removed model OpenCoder-8B-Instruct from hf_cache
Size freed: 15 GB (quota 462G -> 447G used; free 38 GB -> 53 GB).
Reason: not run in Phase 1 (only Qwen2.5-Coder-7B, DeepSeek-Coder-V2-Lite,
Yi-Coder-9B were run) and not required by any remaining phase.
Re-download ID: infly/OpenCoder-8B-Instruct (login node only).

## 2026-10-28 - Phase 2A: modern stack downloaded and documented

### Model downloads (login node, HF_HOME=/home/mazaveri/hf_cache)
Downloaded under the account humayunrahi739 with a read token supplied through
HF_TOKEN for the session only, so that the stored hf auth login of the other
user of this shared account was not overwritten.

| Model | HF ID | Size on disk |
|---|---|---|
| SAM 3.1 | facebook/sam3.1 | 3.3 GB |
| SigLIP 2 So400m patch14-384 | google/siglip2-so400m-patch14-384 | 4.3 GB |
| Depth Anything 3 Mono Large | depth-anything/DA3MONO-LARGE | 1.3 GB |
| Qwen3-VL-8B-Instruct | Qwen/Qwen3-VL-8B-Instruct | 17 GB |

Quota after the downloads: 472G of 500G used, about 28 GB free.

Completeness checked: no .incomplete files in any of the four repositories.
SAM 3.1 includes sam3.1_multiplex.pt with tokenizer.json, vocab.json,
merges.txt, processor_config.json and LICENSE. SigLIP 2 and Qwen3-VL include
their tokenizer and preprocessor files. DA3MONO-LARGE contains only
config.json, model.safetensors and README.md; the DA3 configuration is carried
by the depth_anything_3 package rather than by an HF processor, so this is
expected. Compute nodes have no internet access, so a missing file would
otherwise surface only as a job failure.

Access to the SAM 3 gating group was requested and granted on 2026-10-28.

### Planning error to note
The SigLIP 2 download was estimated at about 1.5 GB and is 4.3 GB, an
underestimate by a factor of about three. Storage planning for Phase 2B and
Phase 3 should take model sizes from the Hugging Face file listing rather than
from the roadmap estimates.

### Licences verified from the downloaded repositories
SAM 3.1: SAM License, Last Updated November 19, 2025, read from the LICENSE
file in the repository. This is a custom Meta licence, not an OSI licence, and
the repository is gated. SigLIP 2, DA3MONO-LARGE and Qwen3-VL-8B-Instruct:
apache-2.0 from the license field of each model card; none ships a LICENSE
file.

Three entries in the earlier "to verify before download" table were wrong and
are corrected in docs/licences.md: SAM 3 was recorded as Apache 2.0, the
SigLIP 2 identifier was google/siglip-2-so400m, and Qwen3-VL-8B-Instruct was
recorded as a Qwen Licence with commercial use to be checked.

Unresolved: a third-party MLX conversion of DA3MONO-LARGE states CC-BY-NC-4.0
for the original weights, which the model card does not support. The model
card is treated as the primary source.

### Register correction
The header of docs/deviations.md read "Next deviation number: D23." while D23
and D24 were already written. Corrected to D28. No existing entry was altered
and no number was reused.

### Documentation written
- D25 SAM 3.1 instead of SAM 3; D26 DA3MONO-LARGE instead of Depth Anything
  V2; D27 Yi-Coder-9B on a reduced grid in E7.
- Four decisions recorded in docs/decisions.md, including the rule that only
  models belonging to this project are removed from the shared cache.
- docs/experiments.md created and E7 pre-registered with three hypotheses,
  each with a falsifier, and with the legacy control that must pass before any
  modern number is recorded. The file was empty until now; E1 to E6 were never
  pre-registered and no retrospective predictions were added.

Commits: ee93e04 (deviations), 83eb072 (licences), bbd40fe (experiments),
2a0f967 (decisions).

### Next
Write the tools/modern wrappers against the legacy interface, then run the
legacy C4 control before any modern-stack cell is recorded.

## 2026-10-28 evening - E7 control: prediction falsified, two separate findings

### What was predicted
docs/experiments.md recorded, before the job was submitted, that re-running C4
at 500 samples on unchanged vipergpt_repro code would reproduce the archived
subset accuracies exactly, since decoding is greedy and the executor is
deterministic. The falsifier was that any mismatch means no post-migration
difference may be attributed to the migration.

The prediction was wrong. It is recorded here in full rather than revised.

### Control run (job 32836, 50 shards, node1, COMPLETED 00:44:09)
| Cell | Run | Archived target |
|---|---|---|
| C4 RefCOCO spatial | 37.37 | 37.02 |
| C4 RefCOCO non-spatial | 48.34 | 48.82 |
| C4 RefCOCO overall | 42.00 | 42.00 |
| C4 RefCOCO+ spatial | 21.28 | 19.15 |
| C4 RefCOCO+ non-spatial | 38.41 | 37.09 |
| C4 RefCOCO+ overall | 36.80 | 35.40 |

Subset sizes (289/211 and 47/453) matched exactly, so the data, the split and
the sample order are unchanged. Only outcomes moved.

### Finding 1: generation is not deterministic at temperature 0
Program text was compared across runs of the same prompt, model, decoding
settings and shard count on the same day.

- RefCOCO+, three runs of 500: 58, 65 and 51 programs differ between pairs,
  that is 10 to 13 percent.
- RefCOCO, partial runs of 208 and the full run: 18 to 26 differ.
- Against the August 2026 runs: RefCOCO 59 of 500, RefCOCO+ 67 of 500.

Run 1 and run 2 used identical shard counts on the same day, so this is
run-to-run variation, not an effect of the 25 to 50 shard change.

This is a known effect. He and Thinking Machines Lab, "Defeating
Nondeterminism in LLM Inference" (September 2025), attribute it to kernels
that are not batch-invariant: the value computed for one element depends on
what else is in the batch. Temperature 0 removes sampling randomness only, not
numerical variation in the forward pass. Their measurement on Qwen3 at
temperature 0 gave 80 unique completions in 1000 runs with standard kernels
and 1 with batch-invariant kernels. Later work (arXiv:2601.07239, 2026)
separates bitwise determinism, distributional reproducibility and semantic
stability, and argues bitwise determinism should not be the default objective.

Batch-invariant kernels exist as a vLLM proof of concept and are not available
in the HuggingFace generate path used here, so bitwise reproduction of
generation is not pursued. The variance is to be measured and reported instead.

### Finding 2: execution is deterministic, but the executor has changed
The August 2026 RefCOCO+ C4 programs were re-executed unchanged on today's
code (jobs 32856 node1 and 32857 node2, tags execctrl_aug_refcocoplus and
_r2).

Both runs: spatial 47 / 21.28, non-spatial 453 / 39.29, overall 37.60.
Bit-identical across two jobs on two different nodes.

The archived August execution of the same programs gave 47 / 19.15, 453 /
37.09, overall 35.40.

Execution is therefore deterministic, and the 2.2 point difference is caused
by changes to the executor made after August: the depth API work, the GLIP
score work and the D12 candidate-set work all postdate it.

### Consequence
The archived Phase 1 tables do not reproduce under today's code. Given the same
programs, today's executor scores 2.2 points higher on C4 RefCOCO+ at 500
samples. Because execution is deterministic, this is a code difference and not
noise.

E7 was designed on the assumption that legacy-stack numbers would match the
archived tables. That assumption does not hold. Two options, for the supervisor
to decide:

A. Re-run the legacy stack under today's code and refresh the Phase 1 tables.
B. Keep the archived tables as the Phase 1 record and make E7 self-contained,
   running both the legacy and the modern stack under today's code, with the
   provenance of every number stated in the paper.

No table is changed and no number is reported until this is decided.

Jobs: 32833 and 32834 were cancelled externally after about 11 minutes each,
with no error and no resource limit reached; 32836 then completed normally.
The account is shared, so job names now carry a hum_ prefix.

### Next
Measure the accuracy-level spread of generation variance by executing the two
remaining RefCOCO+ generation runs, then decide between options A and B before
any wrapper work.

## 2026-10-31 - Execution determinism: the 500-sample claim was too strong

The E7 legacy arm reproduces the Phase 1 full-split tables exactly in ten of
fifteen completed cells and differs in five, by 0.01 to 0.05 accuracy points:
C4 Qwen RefCOCO 42.83 to 42.85, C4 Qwen RefCOCO+ 38.02 to 38.04, C5 Qwen
RefCOCOg 36.14 to 36.12, C2 DeepSeek RefCOCOg 26.67 to 26.68, C4 DeepSeek
RefCOCOg 38.51 to 38.55. A matched control cell, C5 DeepSeek RefCOCO, is
identical on all 5657 samples with no differing IoU.

Same programs, same weights, same thresholds, one program file per cell, so
the differences are in execution. Two causes, both measured.

Timeouts, load dependent. In C5 Qwen RefCOCOg six samples changed from a
returned patch to kind=error with "timeout after 300s". Today's job shared
node2 with other work; the Phase 1 run did not. The executor timeout is 300s
and programs near that boundary resolve differently under different load.

Perception nondeterminism, rare. In C4 Qwen RefCOCO one sample of 5657 kept
kind=patch but changed its predicted box from [383, 120, 415, 171] to
[68, 13, 302, 270], a different object entirely, moving IoU from 0.0 to 0.9755.
A near-tie among candidates resolved the other way and the selection cascaded.
This is the execution-side counterpart of the generation nondeterminism
recorded on 2026-10-28.

Correction to an earlier claim. D28 and the Phase 2A handover state that
execution is deterministic, bit-identical across two jobs on two nodes. That
was measured on 500-sample prefixes of RefCOCO+ and is too strong for full
splits. The accurate statement is that execution is deterministic for all but
a handful of samples per split, with a run-to-run effect of roughly 0.02 to
0.05 accuracy points from timeouts and rare selection flips. The 500-sample
controls remain valid as stated; they simply cannot see an effect of this size.

Consequence for E7. None of the conclusions change: the effects reported on
2026-10-30 range from 2.9 to 12.4 points, between forty and two hundred times
this variation, and both E7 arms ran on the same day on the same programs. The
paper reports this component alongside the generation variance band.

To measure rather than estimate it, a full-split cell will be executed twice on
the same stack once the legacy job finishes.

## 2026-11-01 - E7 records archived, complementarity measured, two findings that needed no re-run (job 33011)

The per-sample records behind every E7 stats file were held only in untracked
run directories under outputs/runs. All 64 tags, that is 32 cells on each
stack, are now archived under results/phase2a_e7/records with a manifest
recording each tag's source run directory, timestamp, record count and
SHA-256. 86.3 MB of records, 5.93 MB once packed. scripts/archive_runs.py
does this and takes --pattern and --dest, so later experiments archive the
same way. Until today a figure or table could not have been traced back to
the samples it came from without the login account's scratch directories.

Complementarity against the Qwen3-VL baseline, paired on identical samples at
IoU 0.5. Of the samples the baseline gets wrong, the share the pipeline gets
right: RefCOCO 48 of 374 for B0 and 64 for C5-DeepSeek; RefCOCO+ 83 of 557 and
97; RefCOCOg 247 of 1081 and 223. Oracle union upper bounds 94.52, 91.97 and
91.31, which is 1.13, 1.70 and 2.57 points over the baseline and only with a
perfect selector between the two systems, which does not exist. The samples
both systems miss are 310, 460 and 834, so between 77 and 80 percent of the
baseline's errors are not recoverable by the pipeline at all.

On RefCOCOg the detector alone recovers more than any program condition, 247
against a best of 223. On the two testA splits the program recovers more than
the detector, 64 against 48 and 97 against 83. The complementarity therefore
cannot be attributed to the program on all three datasets, and the paper must
say so rather than quote the strongest cell. Exact McNemar is reported but is
uninformative here: it only states that the two systems differ, which a 33 to
42 point gap makes trivially true.

Two things were investigated today and needed no re-run.

C1 reports exactly 0.00 for DeepSeek and for Qwen-7B. By the project's own
diagnostic rule an exactly zero metric means a coordinate or a type bug, so
this was checked rather than reported. For Qwen-7B the records show 3711 of
5657 samples returning kind str: the programs run and return a string, so no
box exists to score. For DeepSeek 5644 of 5657 archived programs begin with a
markdown fence and fail to compile on line 1, and their text is an echo of the
ImagePatch API rather than a program. A static audit of all 36 archived
program files, scripts/audit_program_text.py, measured what stripping the
fence would recover: in C1 it raises the compile rate to 20.9 percent but
leaves 8 of 5657 programs defining execute_command, and in the C2 DeepSeek
cells it recovers 26 compiles of which none define execute_command. No cell is
re-run and no number changes. C1 is zero because the program never produces a
patch, which is the mechanism the prompt ladder is about; the recorded failure
mode differs by generator and the paper will state it that way.

The same audit produced a measurement worth reporting in its own right. The
share of generated programs that define execute_command rises from 0.1 percent
for DeepSeek, 60.3 to 70.7 percent for Qwen-7B and 15.3 to 28.2 percent for
Yi-Coder under the base prompt, to between 86.8 and 99.3 percent once the
grounding specification is added, in every generator and on every dataset.
This is a static property of the program text. No GPU, no executor and no
perception model enters it, so unlike the accuracy delta it cannot be
attributed to the tool stack.

One sample of the D32 re-run, index 4659, moved from IoU 0.7375 to 0.7373
under an identical prompt and identical decoding settings. The query change
cannot account for a difference of that size when the other three samples
reproduced to four decimal places. This is the generation nondeterminism of
D28 appearing in Qwen3-VL as well, and it is the first observation of it
outside the code generators.
## 2026-11-02 - the modern stack was handicapped, and the prompt ladder measured in program text (jobs 33021, 33027, 33052, 33053)

The SAM 3 threshold had been left at the transformers default of 0.3 since the
modern wrappers were written. E10 swept it on both val splits in full, 21,592
expressions, after a control reproduced the archived E7 B0 prediction on 300
of 300 RefCOCO testA samples, including the double truncation of the
coordinate round trip. The pre-registered expectation was a spread under 0.5
accuracy points, on the argument that B0 takes the top-scoring detection and
top-1 cannot depend on the threshold.

That argument was right and the conclusion from it was wrong. Top-1 does not
depend on the threshold, but whether any detection survives does, and when
none does B0 returns the whole image. The spread is 19.3 points on RefCOCO val
and 15.0 on RefCOCO+ val, monotone, best at 0.00. At 0.3 no detection survives
on 31.45 and 31.99 percent of val samples.

Measured on the test splits from the archived records, GLIP at its swept 0.2
falls back to the whole image on 2.32 and 2.79 percent of RefCOCO and RefCOCO+
testA; SAM 3 at 0.3 does so on 32.58 and 32.36 percent. Every modern-stack
number produced in Phase 2A came from a detector that gave up on about a third
of the samples, against one that gave up on under three percent. The E7
conclusion that the Phase 1 finding is tool-dependent rested on that
comparison and is withdrawn until E13 completes. The runs at 0.3 are kept.

What this says about the method used, not only about the number: the threshold
was never measured because it never produced an error. The wrapper loaded, the
detector returned boxes, the programs ran and the tables filled. A setting that
silently discards a third of the signal is the same class of failure as the
login-node run that produced a complete 0.00 table, and the same lesson
applies: output is not evidence that the configuration is right.

E12 executed the seven Yi-Coder-9B cells missing from the E7 grid on the legacy
stack, 7 of 7, so the ladder is complete for a third generator there. Peak GPU
memory 28,808 MiB, which confirms 40 shards is the right request for legacy
execution and 30 would be tight.

Separately, the prompt ladder was measured in the program text itself, with the
find() arguments extracted from the source. The Phase 1 statement that programs
reduce the query to bare nouns turns out to describe C1 to C4 and not C5. C2,
C3 and C4 leave argument richness untouched, 1.04 to 1.26 words per call and 79
to 96 percent single-word. C5 breaks it in all twelve generator by dataset
combinations: 31.8 to 67.5 percent single-word and 1.94 to 3.56 words.

That separates two mechanisms behind the rescue-rate gains measured yesterday
against the Qwen3-VL baseline. C3 and C4 improve the rescue rate without
changing what is asked, so their gain belongs to the added depth primitives.
C5 improves it while asking for substantially more, so its gain belongs to the
query reaching the perception module more nearly intact. Both halves are now
measured, one statically and one behaviourally, and the static half needs no
GPU and no perception model, so it cannot be attributed to the tool stack.

The DeepSeek C1 cells are excluded from that table rather than reported: 5652
of 5657 and 5723 of 5726 programs make no find() call at all.

E13 is running at the adopted threshold of 0.00, 39 cells in two jobs, and the
first verification was that the log prints sam3_thr=0.0 rather than the
default.
## 2026-11-02 evening - Spec-Guard evaluated offline before being built, and its accuracy aim closed

The whole of Phase 2B's first evaluation ran on archived records, with no
execution and no GPU. That was possible because three of the four checks are
routing decisions: when a check fires the program's prediction is replaced by
the perception module's prediction for the same sample, and that prediction is
already archived in the B0 records of the same stack and index. The checks were
specified and committed before any of them was implemented, so no definition
was fitted to the data it was measured on.

Both pre-registered predictions held. G1 flags only samples whose program
accuracy is 0.00, on every cell of every split. On the samples G2 flags the
baseline beats the program on every cell. The checks are sound.

The layer still does not beat the baseline, and the reason is a matter of
degree rather than of correctness: G2 fires on 35 to 95 percent of samples, so
it is a switch to the detector, and on the samples it leaves to the program the
program is worse than the detector would have been. Best configurations: 52.48
against 53.40, 48.13 against 49.00, 51.59 against 52.73.

One claim in the specification was wrong and is corrected rather than quietly
dropped. I had written that three checks could be evaluated offline. Only G1
can. G2's specified action re-issues the find() call inside the program and
keeps the program's logic; the offline route replaces the whole program with
the baseline, which is a weaker and different thing. G4 needs the corrected
baseline, which E14 is still computing.

E15 then inverted the question: is there a condition, decidable without seeing
either answer, under which the program beats the detector. The headroom is
real. The program wins where the baseline loses on 7.54 to 12.83 percent of
samples, and a perfect router would reach 65.42 against the baseline's 53.40
on RefCOCO testA.

It is not reachable. 25 cells, three generators, three datasets, 1261 gate
forms from nine features fixed in advance, expressions split by referent with
one half for the search and the other for the report. H1 holds in none. In 20
cells no gate wins more often than it loses even on the search half. The only
direction carrying any signal is the mean word count of the find() arguments,
which is the same quantity that separates C5 from C2 and the same mechanism
the complementarity result points at, and it does not transfer: +0.53 on the
search half, -0.11 on the report half, interval (-0.81, +0.60).

What this changes about the paper. The claim is no longer only that programs
lose to their own detector. It is that the loss is not recoverable by routing
on any statically decidable property of the program, the query or the
execution outcome, which closes a door a reader would otherwise assume open.
The accuracy route is a measured result now, not an open question, and the
contribution stands on the diagnosis, the specification mechanism, the
compositional subset and the auditable trace.

The archive had the same gap twice in one day. E15's early return on the search
half wrote no record, so the twenty cells the claim rests on were absent from
results/ while the commit asserted them. Fixed the same way as the E7 records
were: every cell writes a record, including the ones that fail early.

E14 continues, and its purpose has changed. It was the calibration G4 needed;
it is now the corrected baseline the paper needs, because the claim that
programs lose to their detector has to be made against an honest detector
rather than one that returns the whole image on a third of samples.
## 2026-11-11 to 2026-11-13 - corrected baseline complete, and the calibrated threshold falsified (jobs 33317-33320, 33376, 33383, 33388, 33389)

The E14 test passes were interrupted twice before finishing. First by the disk
quota, which is shared by six users on this account and reached its limit
mid-run; about 23 GB was recovered by removing a COCO zip whose images were
already extracted and a duplicate GLIP checkpoint, both within this project's
own folders. Then the resume itself failed: a job killed by the quota leaves its
last record half-written, and the reader raised JSONDecodeError on it. The
reader now truncates at the first line that does not parse. A third failure was
SAM 3's text encoder, which caps at 32 tokens and raised on a long RefCOCOg
expression; the executor already scored such cases as misses, and the pass now
does the same. It affects 2 of 9602 expressions, the same 2 the archived run
recorded, which is too few to explain anything about the modern stack's
RefCOCOg results, contrary to what I first suggested.

The corrected baseline is now complete on all three test splits. Legacy 53.28,
48.93, 52.73; modern 69.70, 58.35, 71.12. The modern detector leads by 16.42,
9.42 and 18.39 points, where E7 had shown a near tie.

E16 then tested the threshold E14 had calibrated for the programs, 0.05,
chosen because it gives SAM 3 the same mean candidate count as GLIP at 0.2.
Three RefCOCOg cells completed and all three fell against their runs at 0.3:
C5-DeepSeek by 2.78, C2-DeepSeek by 10.31, C2-Qwen-7B by 8.80, with 0 to 7
timeouts. The run was stopped there rather than spend three days confirming
the direction on 36 more cells.

The calibration rested on an assumption I did not test: that a candidate means
the same thing under both detectors. SAM 3's low-scoring candidates are mostly
spurious, so a longer list gives a program more wrong choices, not more right
ones. The fall is smallest for C5, which asks for a descriptive phrase, and
largest for C2, which asks for a bare noun, which is the argument-richness
mechanism appearing again.

The resulting protocol is D33. The baseline takes the top detection
unconditionally; the programs keep their archived runs at 0.3, the most
favourable of the three thresholds measured for them. On that footing the best
modern program is 15.75, 9.87 and 17.22 points below its own detector, a
conservative gap. The E7 defect was entirely on the baseline side, and the
complementarity results, which compare against Qwen3-VL and not B0, stand
unchanged.

Phase 2A is complete with this entry. What it established, in order of
weight: specification improves the pipeline on the samples a 2026 VLM gets
wrong, on both stacks; the pipeline's loss to its own detector holds under
2026 perception more clearly than under 2021; that loss is not recoverable by
any decidable routing rule among those tested; and the mechanism is visible
statically in what the programs ask for.
## 2026-11-13 - E17 data preparation (OpenRef)

OpenRef (arXiv 2605.25706, Apache-2.0) downloaded from Hugging Face Wuzj/OpenRef with the
student's own account (gated, terms accepted). Files and SHA-256 in
vipergpt_store/data/openref/SHA256SUMS.txt. test.zip contains labelled per-category test
files, so test is used for reported numbers and train + val as the development set.

Version checks: train 12,286 + val 1,760 + test 3,540 = 17,586 records, equal to the
paper's image count; 37,698 boxes in total, equal to the paper's object-instance count.

Manifests (scripts/openref_manifest.py, commit bdd6289): test 1,681 (ordinal 195,
multi 983, single 503), dev 6,704 (ordinal 776, multi 3,924, single 2,004). Every
manifest image found on disk; annotated size equals actual size for all 8,385 images.

Box format: x, y is the top-left corner, in percent. Under that reading 1 of 37,698 boxes
leaves the image; under a centre reading 2,171 (x) and 2,995 (y) do. The single
exception is dev:train:multi:02169 (ground_multi_0355.jpg), whose box lies wholly
outside a 500-pixel-wide image: an annotation error. Dev only; kept, and scored as an
unmatchable target after clipping.

A visual check of six dev overlays (results/e17_checks/gt_overlay_dev.png) was planned
and replaced by the numeric test above, which covers every box rather than six.

Scorer scripts/openref_score.py: per-sample F1 at IoU 0.5 as in the paper, one-to-one
greedy matching (the paper does not specify; our choice, pre-registered in E17),
boxes clipped to the image. 20 unit tests pass locally and on the cluster.
## 2026-11-13 - E17 S1 on test and control C-E17 (job 33400)

S1, Qwen3-VL-8B-Instruct direct, frozen at tag e17-s1-frozen, run once on the E17
test manifest (1,681 samples). 4,190 s, peak 20,078 MiB, median latency 1.15 to
1.54 s per sample. 1,680 of 1,681 answers parsed; 3 multi answers reached the
1,536-token limit; 1 single answer empty.

Control C-E17 (pre-registered: within 5 points of the paper on each category):
ordinal 26.67 (95% CI 20.51 to 32.82) against 27.7; multi 38.22 (36.25 to 40.20)
against 35.5; single 74.49 (70.64 to 78.20) against 74.7. Passed on all three.
The scorer, box conversion and prompt reproduce the paper's evaluation closely
enough for E17 numbers to be set beside the paper's.

Observation, not a result: S1 returns 1.66 boxes per multi sample on average, while
test multi samples have 2 to 50 targets.
## 2026-11-13 - E17 S2 and S3 on test; H2 confirmed (jobs 33402, 33411)

SAM 3 pass on dev (job 33402, 2,912 s, peak 3,945 MiB, 0 query errors, 0 ordinal templates
unparsed). Selection on dev only, frozen at tag e17-s2s3-frozen before any test pass:
tau 0.4 (S2 mean of dev ordinal/multi/single F1, 40.08), alpha 0.3 and NMS 0.5 (S3 dev
ordinal F1 54.12). alpha 0.3 is the lowest value of the pre-registered grid; the grid was
not extended, which can only understate S3.

SAM 3 pass on test (job 33411, 713 s, 0 query errors). 3 of 195 test ordinal templates do
not parse, all through dataset misspellings ("from tight", "{forth}"); the parser was
frozen, so these score 0 for S3.

Test F1 (95% bootstrap CI):
  S1 Qwen3-VL-8B   ordinal 26.67 (20.51, 32.82)  multi 38.22 (36.25, 40.20)  single 74.49 (70.64, 78.20)
  S2 B0 all>=tau   ordinal  5.01 ( 2.80,  7.52)  multi 56.42 (54.09, 58.79)  single 59.68 (55.79, 63.50)
  S2 B0 top-1      ordinal  3.08 ( 1.03,  5.64)  multi 34.62 (33.09, 36.23)  single 72.56 (68.79, 76.34)
  S3 rule          ordinal 73.85 (67.69, 80.00)

H2 (S3 > S1 on ordinal): confirmed. Paired difference +47.18 (95% CI +38.46, +55.38);
104 samples correct only for S3, 12 only for S1, 40 both, 39 neither.
S2 all>=tau against S1 on multi: +18.19 (+15.73, +20.73).

Reading: SAM 3 given the full ordinal expression scores 5.01; the same detector given the
template noun, with a fixed sort-and-index rule, scores 73.85. The failure on ordinal
queries is composition, not detection. Whether LLM-written programs (S4) recover this is
the open question; dev smoke programs did not form rows or columns for two-clause templates.
## 2026-11-13 - E17 S4 on test: H1 and H3 not supported; programs fail on two-clause ordinals
(jobs 33415, 33416, 33417, 33418, 33419, 33420, 33421, 33422)

Pre-registered S4 runs, C5-L prompt, modern stack, tau 0.4 from dev, tag e17-s4-frozen.
Qwen2.5-Coder-7B (gen 33415, exec 33417, 97 of 1,681 errors):
  ordinal 12.31 (7.69, 16.92)  multi 57.03 (54.90, 59.19)  single 69.07 (65.26, 72.71)
DeepSeek-Coder-V2-Lite (gen 33416, exec 33418, 1,653 of 1,681 errors):
  ordinal 3.91 (1.59, 6.67)  multi 0.43 (0.10, 0.83)  single 0.10 (0.00, 0.30)

Hypotheses, paired bootstrap on test, Qwen generator:
  H1 (S4 > S1, ordinal): not supported. S4 - S1 = -14.36 (-21.54, -7.18).
  S4 against S3 (ordinal): -61.54 (-69.23, -53.33). Gain of S3 is structure, not synthesis.
  H3 (S4 > S2 all>=tau, multi): not supported. +0.61 (-1.50, +2.78).
  H4 (S1 > S4, single): holds. S4 - S1 = -5.42 (-9.51, -1.32).
DeepSeek pre-registered run: S4 - S1 ordinal -22.76 range; not interpretable as program
quality because of the marker failure below.

DeepSeek failure. 1,652 of 1,681 C5-L programs repeat the prompt's ">>> " marker on every
body line and raise IndentationError. Archived DeepSeek C5 programs: 0 of 20,985 carry it.
Cause control on dev, same 150 OpenRef queries: C5 0 of 150 marked, 150 parse; C5-L 128 of
150 marked, 22 parse. The cause is the C5-L edit (added example placed before the
"Examples:" heading), not the queries. My design error in the C5-L prompt; recorded as such.

Post hoc (amendment 3), DeepSeek with markers stripped (exec 33419, 74 errors):
  ordinal 16.00 (11.46, 20.98)  multi 59.73 (57.54, 61.93)  single 67.59 (63.99, 71.11)
  against S1 ordinal -10.67 (-18.00, -3.29); against S3 ordinal -57.85; against S2 multi
  +3.32 (+0.99, +5.60). Post hoc, not a test of H1 or H3.

Post hoc (amendment 4B), sandbox sensitivity. 35 Qwen ordinal programs raised
"NameError: next"; the executor allow-list lacks next. With next and exception names added
(exec 33422): errors 41 -> 6, 29 programs now return None, F1 unchanged at 12.31; paired
difference against the default run exactly 0.00. The programs' next(...) requires one
object to satisfy two independent positions and finds none. The S4 < S1 result does not
depend on the sandbox. The earlier best-case bound (+6.67, CI -1.54 to +15.38) is
superseded by this measurement.

Mechanism, ordinal test split by template shape (one clause n=41, two clauses n=151):
  S3 rule             78.05 / 74.17
  S1 Qwen3-VL-8B      43.90 / 21.85
  S4 Qwen-7B          51.22 /  1.99
  S4 DeepSeek (post hoc, stripped) 53.66 / 5.76
Both generators write a correct sort-and-index for one clause and fail on two: they sort the
whole set by y and by x separately and intersect the picks, instead of forming the row or
column and counting within it. The specification "k-th in the j-th row" does not reach the
program. Same detector and API give 74.17 when the structure is supplied by a fixed rule.
DeepSeek pre-registered run is reported as measured; it is not interpretable as program
quality because of the marker failure below.
## 2026-11-13 - D34: ImagePatch cropped the mirrored region since the start of the project

Found while diagnosing E17 errors "zero-size array to reduction operation maximum" in
verify_property (job 33425). ImagePatch takes bottom-left coordinates but sliced
image[:, lower:upper, left:right]; the reference implementation (viper_official, line 92)
slices image[:, H - upper : H - lower, left:right]. Present in the vipergpt repository and
copied into spec-guard at its first commit (1f8dd47). Confirmed by a synthetic test: a box
over the red top rows produced a crop with mean red 0.0 (scripts/test_d34_crop.py, fails
before the fix, passes after). Fixed in commit 08bf37a, tag d34-fixed.

Every primitive that reads crop pixels saw the wrong region: verify_property,
best_text_match, simple_query, compute_depth, best_image_match, the depth helpers, crop and
nested find. Box coordinates were always correct, so B0, corrected B0, find-only programs,
coordinate sorts, E9, and E17 S1 and S3 are unaffected. Static audit of archived programs
(results/d34/impact_audit.json): 15 to 99.9 percent of programs per cell read crop pixels;
C5 cells 19 to 46 percent.

Consequence: every program-condition accuracy reported so far, Phase 1 through E17 S4, is
provisional. The principal claims that depend on them (programs below their own detector;
the C5 minus C2 rescue-rate gain; E17 H1 and the two-clause mechanism) are held open until
E18 re-executes the archived programs with the fixed code. Pre-registered predictions for
E18 are in docs/experiments.md (tag e18-registered).

What was believed before today, for the record: that crops were correct, because coordinates
were checked against archived boxes (E14 control) and those checks only compare boxes, not
pixels. That check could not have caught this.

Jobs 33427 (DeepSeek C5-L stripped, extra builtins) and 33428 (Qwen C5, extra builtins)
started before the fix and ran the pre-D34 code. They are kept as pre-D34 sensitivity runs.
## 2026-11-13 - E18 step 1: E17 programs re-executed after D34
(jobs 33429, 33432, 33433, 33435; pre-D34 sensitivity runs 33427, 33428)

P1 control. Programs that read no crop pixels must return identical output before and
after D34. The first comparison flagged one program, then three more; each read crop
pixels by a route the static audit missed: exists() on a child patch, cropped_image read
directly, .height/.width (crop shape), and find on an indexed receiver (cars[0].find).
The audit was extended each time, always towards counting more programs as
crop-dependent, which can only shrink the control group. With the final audit P1 holds on
all four runs: 1,383, 651, 1,430 and 1,274 control programs, 0 changed.

The zero-size crashes were part of D34: boxes touching the bottom edge gave a negative
row index, which the old slice wrapped. Zero-size errors pre/post: 23/0, 181/0, 30/1, 73/0.

P2 (two-clause ordinal below 10 for every run): holds. Post-D34 two-clause F1: Qwen C5-L
3.31, Qwen C5 3.31, DeepSeek C5-L stripped 5.76, DeepSeek C5 5.30.
P3 (S4 minus S1 on ordinal not above zero): holds. Qwen C5-L -12.82 (-20.00, -5.64).
Other runs: Qwen C5 -12.82, DeepSeek C5-L stripped -11.18, DeepSeek C5 -12.31.
Against S3 on ordinal: -58.4 to -60.0 for all four. The E17 ordinal finding and the
two-clause mechanism do not depend on D34.

What D34 changed (post minus pre, paired): ordinal -0.51 to +1.54; multi +1.60 to +7.68;
single +0.79 to +13.72. The largest gain is the run with the most crop-dependent programs
(Qwen C5, 61 percent).

H3 after D34 (S4 against S2 all>=tau on multi): Qwen C5-L, pre-registered, +2.21
(+0.03, +4.44), was +0.61 (-1.50, +2.78) before D34. DeepSeek C5-L stripped, post hoc,
+5.32 (+3.06, +7.52). Read: once verify_property sees the object, filtering detections by
attribute adds a small gain over returning every detection. Weak for the pre-registered
run; one generator is post hoc.

Observation: DeepSeek C5 single after D34 is not distinguishable from S1, -1.52
(-5.77, +2.65); before D34 it was below.

Implication for E18 steps 2 to 4: single-target gains of up to 13.7 points on crop-heavy
programs mean the Phase 1 and Phase 2A program numbers can move substantially. Step 2
(E7 modern C5 against corrected B0) decides whether the Phase 2A headline survives.
## 2026-11-14 - E18 step 2: modern C5 after D34; the Phase 2A headline holds (jobs 33438, 33439)

Seven archived modern C5 cells re-executed with the D34 fix, same programs, SAM 3
threshold 0.3 (D33), timeout 300 s. Compared with their pre-D34 records and with the
corrected B0 of E14, paired, cluster bootstrap by ref_id, 10,000 draws, seed 4
(scripts/e18_e7_compare.py; results/e18_e7/).

P1 control holds on all seven: 3,745 to 6,266 programs per cell read no crop pixels and
none changed. Consistency check: pre-D34 minus corrected B0 reproduces the archived Phase 2A
gaps (C5-DeepSeek -15.75, -9.87, -17.23).

Post-D34 accuracy (pre-D34), corrected B0, and post-D34 minus corrected B0:
  C5-DeepSeek RefCOCO   54.98 (53.95)  69.70  -14.73 (-16.31, -13.17)
  C5-DeepSeek RefCOCO+  49.53 (48.48)  58.35   -8.82 (-10.27,  -7.38)
  C5-DeepSeek RefCOCOg  56.08 (53.90)  71.12  -15.04 (-16.13, -13.95)
  C5-Qwen     RefCOCO   53.07 (52.06)  69.70  -16.63 (-18.13, -15.17)
  C5-Qwen     RefCOCO+  47.29 (45.98)  58.35  -11.05 (-12.34,  -9.78)
  C5-Qwen     RefCOCOg  48.68 (46.05)  71.12  -22.44 (-23.59, -21.30)
  C5-Yi       RefCOCO   52.98 (51.71)  69.70  -16.72 (-18.26, -15.24)

P4 holds on every dataset and generator. D34 raised C5 by 1.0 to 2.6 points (all intervals
above zero), and the programs remain 8.8 to 22.4 points below their own detector. The
mirrored crops depressed the programs slightly; they were not the reason the programs
trail the baseline.

Zero-size errors fell from 61-320 per cell to 0-14. The remainder is examined separately.

Still provisional until E18 steps 3 and 4: C1 to C4 on the modern stack (complementarity
depends on C2), and every legacy-stack program number.
## 2026-11-14 - E18 step 3: modern C2 after D34; C5 minus C2 holds (jobs 33448, 33449)

Six archived modern C2 cells re-executed with the D34 fix; archived in results/e18_e7.

P1 control: 0 changes in five cells. In c2_ds_refcocop one control program (index 1430,
"person other then boy and woman") returned a different box. The program builds
set(person_patches) and returns list(other_persons)[0]; ImagePatch hashes by object
identity, so the set's iteration order, and the patch picked, can differ between any two
runs. This is execution nondeterminism unrelated to D34. E11's zero-variance result holds
for programs that do not take an element from a set of patches; the share of archived
programs that call set() is counted separately as an upper bound.

C2 after D34 against corrected B0 (post minus B0, 95% CI, ref_id clusters):
  C2-DeepSeek RefCOCO  -31.48  RefCOCO+ (P1 case above)  RefCOCOg -35.12
  C2-Qwen     RefCOCO  -27.22  RefCOCO+ -28.20           RefCOCOg -39.99
D34 raised C2 by 0.6 to 1.9 points.

Principal finding, modern stack: C5 minus C2 rescue rate after D34 (pre-D34 in brackets):
  DeepSeek RefCOCO  +4.55 (+0.00, +9.07)  [+5.61 (+1.39, +9.87)]
  Qwen     RefCOCO  +5.88 (+2.31, +9.54)  [+5.35 (+1.61, +9.07)]
  DeepSeek RefCOCO+ +3.95 (+0.42, +7.33)  [+3.77 (+0.19, +7.21)]
  Qwen     RefCOCO+ +5.39 (+2.06, +8.78)  [+4.85 (+1.83, +7.97)]
  DeepSeek RefCOCOg +5.37 (+2.55, +8.16)  [+4.81 (+2.06, +7.49)]
  Qwen     RefCOCOg +3.89 (+1.19, +6.58)  [+1.94 (-0.64, +4.49)]
Positive in 6 of 6 before and after D34. Intervals excluding zero: 5 of 6 before and after,
but not the same five: Qwen RefCOCOg now excludes zero; DeepSeek RefCOCO's lower bound is
now exactly 0.00 and is reported as not excluding zero. The finding stands on the modern
stack; the legacy stack is still provisional until E18 step 4.

Running: modern C4 (jobs 33481, 33482).
## 2026-11-15 - E18 step 3b: modern C4 after D34 (jobs 33481, 33482); RefCOCO+ DeepSeek cells completed

Six archived modern C4 cells re-executed with the D34 fix; archived in results/e18_e7
(commit 8304e95).

P1 control: 0 changes in five cells. In c4_ds_refcocop the same index 1430 as in
c2_ds_refcocop ("person other then boy and woman") changed; its C4 program also builds
set(people) - set(boy) - set(woman) and returns list(...)[0], the set-order
nondeterminism recorded on 2026-11-14. Not caused by D34.

scripts/e18_e7_compare.py gained --p1-documented: only indices named on the command line
are excluded from the P1 stop, and they are written to the output as
p1_documented_exceptions. Control: c4_ds_refcoco re-run without the option gives
identical numbers; the only change in its JSON is the new empty field.

C4 after D34 (post minus pre; post minus corrected B0; 95% CI, ref_id clusters):
  DeepSeek RefCOCO   48.31 -> 50.19  +1.87 (+1.16, +2.60)  -19.52 (-21.14, -17.95)
  DeepSeek RefCOCO+  39.59 -> 42.86  +3.27 (+2.35, +4.19)  -15.49 (-17.02, -13.99)
  DeepSeek RefCOCOg  45.54 -> 50.64  +5.09 (+4.35, +5.83)  -20.49 (-21.67, -19.27)
  Qwen     RefCOCO   46.76 -> 48.93  +2.17 (+1.46, +2.92)  -20.77 (-22.38, -19.20)
  Qwen     RefCOCO+  37.20 -> 40.17  +2.97 (+2.08, +3.86)  -18.18 (-19.66, -16.70)
  Qwen     RefCOCOg  37.37 -> 41.52  +4.16 (+3.47, +4.85)  -29.60 (-30.84, -28.33)
C4 gains most from the fix (1.9 to 5.1 points), consistent with its high share of
crop-reading programs, and stays 15.5 to 29.6 points below the corrected baseline.

C2-DeepSeek RefCOCO+, now scored with index 1430 documented:
  29.88 -> 30.72  +0.84 (+0.31, +1.38)  -27.63 (-29.24, -26.05)

All modern C2, C4 and C5 cells are now final after D34 and every one is below the
corrected B0. Submitted: step 3c, modern C3 and C1 (DeepSeek, Qwen) and Yi-Coder C2 and
C1 on RefCOCO, ten cells (jobs 33502, 33503).
## 2026-11-15 - E17 after D34: programs against Qwen3-VL-8B on multi-target

Roadmap Phase 2B exit question (not one of the pre-registered E17 hypotheses H1 to H4).
Paired sample bootstrap on the 983 multi-target test samples, post-D34 programs:
  Qwen2.5-Coder-7B C5-L          58.63 vs S1 38.22  +20.41 (+18.13, +22.75)
  DeepSeek C5-L stripped (post hoc) 61.74 vs S1 38.22  +23.51 (+21.08, +25.93)
Programs are clearly ahead of the 2026 VLM on multi-target and clearly behind it on ordinal
(-12.82, -20.00 to -5.64). Results: results/e17/paired/e18_*_vs_s1_multi.json.
## 2026-11-15 - Spec-Guard G1/G2 offline evaluation repeated after D34 against the corrected baseline

scripts/specguard_offline.py gained --records-dir, --prefix, --b0 {archived, corrected} and
--out-dir. Control: the committed version (0a17d95) and the patched version with no new
options give byte-identical output on modern refcoco, refcocop and refcocog.
Correction: the Phase 2A offline figures (52.48 vs 53.40, 48.13 vs 49.00, 51.59 vs 52.73)
are the legacy stack; only legacy outputs had been committed. Modern outputs on pre-D34
records against the archived B0 were generated in the control run and committed as
superseded.

Modern stack, post-D34 records (results/e18_e7), corrected B0 (E14) as routing target,
cells C2, C4, C5 (results/e18_specguard):
  P1 holds on every cell: program accuracy on G1-flagged samples 0.00.
  P2 holds on every cell: on G2-flagged samples B0 beats the program by +6.95 to +39.97.
  Best guarded cell against corrected B0:
    RefCOCO  67.40 (c4_q7)  vs 69.70  -2.30
    RefCOCO+ 55.29 (c4_ds)  vs 58.35  -3.06
    RefCOCOg 70.26 (c4_ds)  vs 71.12  -0.86
  G2 fires on 35 to 95 percent of samples; the guarded cells approach B0 by routing to it.
  G1 fires on 10.6 to 15.7 percent of C2-DeepSeek samples: +6.75 RefCOCO, +6.90 RefCOCO+,
  +11.20 RefCOCOg; on C5 it fires on 0.0 to 1.8 percent.
The Phase 2A conclusion holds after D34: the checks are sound, the layer does not reach the
detector baseline. C1 and C3 to be added after E18 step 3c.
## 2026-11-15 - E18 step 3c (jobs 33502, 33503); fifth audit gap; legacy step 4a in progress

Step 3c: modern C3 and C1 (DeepSeek, Qwen) and Yi-Coder C2, C1 on RefCOCO re-executed with
D34; archived in results/e18_e7. Post-D34 against corrected B0:
  C3 DeepSeek RefCOCO 47.16 -22.54 (-24.17, -20.99); RefCOCO+ 38.95 -19.40 (-20.87, -17.89)
  C3 Qwen     RefCOCO 41.97 -27.74 (-29.45, -26.10); RefCOCO+ 30.60 -27.75 (-29.31, -26.21)
  C2 Yi       RefCOCO 49.41 -20.29 (-21.86, -18.75)
  C1: DeepSeek and Qwen 0.00 before and after; Yi 5.30 -> 5.43.
All modern C1 to C5 cells are now re-executed and final; every one is below corrected B0.

Fifth audit gap: c1_yi_refcoco index 2639 ("guy behind the catcher") builds
ImagePatch(image, left=..., lower=..., right=..., upper=...) and calls find() on it, which
reads crop pixels. The audit's ROOT pattern counted any "x = ImagePatch(" as the whole image.
Fixed: only ImagePatch(<one argument>) is a root. Every modern cell re-run under the fixed
audit: P1 holds in 29 of 29, numbers unchanged, control-set counts change slightly.

Principal finding on a third generator: Yi-Coder-9B, modern RefCOCO, C5 minus C2 rescue rate
+0.80 (-2.62, +4.31), positive but not significant (C2 rescue rate already 14.17).

Spec-Guard offline (results/e18_specguard) re-run with C1 and C3: P1 and P2 hold on every
cell. For C1, G1 routes 47.5 to 100 percent of samples to B0, so its guarded accuracy is
mostly the detector's; the best guarded program cell (C2 to C5) is unchanged:
67.40, 55.29, 70.26 against 69.70, 58.35, 71.12.

Legacy step 4a (jobs 33510 done, 33511 running): compare script gained --stack; legacy output
is written as legacy_<cell>_compare.json after a first run overwrote four modern compare
files (restored from git). P1 holds in 9 of 10 finished legacy cells (index 1430 documented in
c2_ds_refcocop). Legacy D34 effect is small: +0.19 to +0.86.
legacy c5_ds_refcocop: 1917 of 4293 control programs changed (2953 of 5726 in all, spread
over the whole file); same programs file in both runs; no other src change since
2026-10-29 apart from D34; the modern run of the same programs passes P1. Not attributable to
D34. Held, no number reported, until legacy c5_q7_refcocop from the same archived job
(2026-10-29) is compared and, if needed, the cell is executed a second time.
## 2026-11-16 - E18 step 4: legacy stack after D34; held cell resolved; legacy principal finding

Jobs 33510, 33511, 33531 (33530 cancelled externally after 6 min at 22.9 GB of 50.9 GB;
resubmitted as 33531). Legacy C2 and C5 for DeepSeek and Qwen on all three datasets, Yi C2
and C5 on RefCOCO, and DeepSeek C1, C3, C4: 20 of 21 cells pass P1 (index 1430 documented
in c2_ds_refcocop). D34 changes legacy accuracy by +0.2 to +1.9 points; every cell stays below
the corrected GLIP baseline (C5 by 3.1 to 15.8, C4 by 7.7 to 12.3, C2 by 7.3 to 26.8).

Held cell legacy c5_ds_refcocop: executed a second time (tag d34rerun_, job 33531). The two
post-D34 runs agree on 5726 of 5726 samples (47.05 both); each agrees with the archived run of
2026-10-29 on 2773. Same programs file; no src change since 2026-10-29 except D34; the same
programs pass P1 on the modern stack; legacy c5_q7_refcocop from the same night passes P1.
Reported: 47.05, reproducible. Archived 43.26 (also the Phase 1 record) not reproducible,
cause unknown. No D34 effect is reported for this cell.

Archive gap: the seven legacy Yi-Coder cells of E12 were in outputs/runs but not in
results/phase2a_e7; archived 2026-11-16; re-execution submitted as step 4c (job 33543).

Legacy C5 minus C2 rescue rate after D34 (pre-D34 in brackets):
  DeepSeek RefCOCO  +5.88 (+1.53, +10.36) [+6.95]; RefCOCO+ +4.49 (+0.76, +8.24) [+4.13];
           RefCOCOg +4.16 (+1.65, +6.64)  [+4.35]
  Qwen     RefCOCO  +3.21 (+0.00, +6.53)  [+2.94]; RefCOCO+ +3.23 (-0.19, +6.68) [+3.77];
           RefCOCOg +3.61 (+1.22, +5.93)  [+3.70]
  Yi       RefCOCO  +0.80 (-2.48, +4.02)
Both stacks after D34: 12 of 12 DeepSeek and Qwen estimates positive; 9 of 12 intervals exclude
zero (10 of 12 before). The finding is strongest for DeepSeek (5 of 6 significant).
## 2026-11-17 - E18 complete: all program cells re-executed after D34 on both stacks

Jobs 33532 (legacy Qwen C3, C4, C1; Yi C1 RefCOCO) and 33543 (seven legacy Yi cells from
E12, archived on 2026-11-16). With these, every archived program cell has been re-executed:
29 modern and 36 legacy cells, plus second executions of two legacy cells.

P1 control: modern 29 of 29 pass; legacy 34 of 36 pass (index 1430 documented in
c2_ds_refcocop). D34 changes legacy accuracy by -0.03 to +2.09 points and modern accuracy by
+0.6 to +5.1. Every cell on both stacks remains below its corrected detector baseline.

Second held cell, legacy c4_yi_refcocop: 367 control programs changed against the archived
E12 run (2267 of 5726 in all, spread over the file). Executed a second time (job 33577): the
two post-D34 runs agree on 5722 of 5726 (43.73 both); the four differing samples all use
set()-based selection. Each agrees with the archived run on about 3460. Archived 41.49 equals
the Phase 1 record, as did 43.26 for c5_ds_refcocop. Same conclusion as c5_ds_refcocop:
post-D34 value reproducible, archived value not reproducible, cause unknown, no D34 effect
reported. Both such cells are legacy RefCOCO+.

Yi legacy RefCOCO+ C5 minus C2 rescue rate after D34: +4.13 (+0.35, +7.94), significant
(C2 10.59, C5 14.72). Yi is positive in all three cells measured, significant in one.

Final principal finding after D34: DeepSeek and Qwen 12 of 12 positive, 9 of 12 significant
(10 of 12 before); DeepSeek 5 of 6 significant; Yi 3 of 3 positive, 1 significant.
## 2026-11-17 - Latency and peak GPU memory, both stacks (job 33589)

scripts/latency_profile.py times every execute_program call of the unmodified executor with
CUDA synchronisation; RefCOCO testA first 105 samples, archived C5-DeepSeek programs, first 5
calls excluded; NVIDIA H100 NVL on a shared node; execution only, no code generation.
  legacy  mean 0.516 s  median 0.451 s  p90 0.656 s  first call 146.8 s  peak 5374 MiB
  modern  mean 0.770 s  median 0.585 s  p90 1.141 s  first call 9.3 s    peak 9614 MiB
Peak is torch.cuda.max_memory_allocated (excludes CUDA context and allocator cache); the
job's nvidia-smi log is archived in results/latency/gpumem_33589.txt. First call includes
lazy model loading. A first attempt (job 33588) failed because execute_program is imported
inside execute_refcoco.main; the profiler now patches specguard.api.executor.
## 2026-11-17 - E19: ordinal specification on OpenRef test (jobs 33598, 33600, 33614, 33615)

C5-O (tag e19-frozen): C5-L plus one one-clause and one two-clause ordinal example inside the
Examples section. Controls on test: Qwen 1680/1681 parse, no marker; DeepSeek 1680/1681 after
the E17 strip rule (amendment 1). Execution errors 93 (Qwen) and 50 (DeepSeek).

Qwen (primary), F1: ordinal 19.49 (one-clause 75.61, two-clause 4.64), multi 59.40,
single 66.91. Against C5-L: ordinal +5.64 (+1.03, +10.26), multi +0.77 (-0.37, +1.92),
single -2.94 (-4.33, -1.66). Against S1: ordinal -7.18 (-14.87, +0.51), multi +21.18.
Against S3: ordinal -54.36.
H1 falsified (two-clause 4.64 <= 20). H2 falsified. H3 holds. H4 falsified on single.
DeepSeek C5-O stripped (post hoc): ordinal 18.46 (one-clause 60.98, two-clause 6.62);
against C5-L stripped ordinal +2.98 (-2.13, +8.21), multi -0.29, single -0.04.

Reading: worked examples repair single orderings (one-clause +22 for Qwen) but not composition;
two-clause stays at 4.6 to 6.6 against 73.85 for a fixed rule on the same detections.
Taxonomy samples (amendment 2): 40 of 144 failed two-clause Qwen programs and 40 of 141
DeepSeek, seed 4, in results/e19/taxonomy/.
## 2026-11-17 - E19 error taxonomy of failed two-clause programs (amendments 2 to 4)

Coding per amendment 2: first applicable code in the order E N A G D B P, 40 failed two-clause
test programs per generator (seed 4; 144 Qwen and 141 DeepSeek failed in all). Each sample
covers 40 distinct images; distinct program texts 33 (Qwen) and 31 (DeepSeek). Codes proposed
by an AI assistant from the program text and error field and confirmed by the student
(amendment 4); no independent second coding. Files: results/e19/taxonomy/7B_codes.tsv,
DS_codes.tsv (commits 8020488, 10d2d26).

Primary codes, Qwen / DeepSeek: G 16 / 22, E 15 / 3, D 7 / 4, N 1 / 9, A 1 / 2, B 0 / 0,
P 0 / 0. No failure in either sample is attributed to the detections.

Co-occurring codes (amendment 3, post hoc):
- Qwen row templates (7): all reuse the example's row grouping and take rows[-1], the top row,
  for "from bottom".
- Qwen column templates (33): grouping wrong in 32, absent in 1; ordinals bound to the wrong
  clauses in 27 of 30 with distinct ordinals; all 15 runtime errors follow from too few groups
  (IndexError) or a non-existent attribute (.top).
- DeepSeek: ordinal word read as a fraction ("third" as one third of the list) in 16 of 40;
  no grouping in 9.
- Both generators write near-identical programs for "from bottom first row" templates, with the
  same rows[-1] error; the cause is the prompt example, not the generator.

Reading: the worked example's row structure is reused but not transferred to columns (Qwen) or
is replaced by count-based slicing (DeepSeek). The mechanism differs by generator; two-clause
F1 does not (4.64 and 6.62).

Housekeeping: commit 726338e appended a second full copy of the research log (a nano save to
"docs/research_log.md]"); removed in 1cb7ef2, the E19 entry kept once. Commit 6404a2d carries
amendment 2, its timing note and amendment 3 together although its message names amendment 3
only. Spec-Guard C1 and C3 offline outputs of 2026-11-15 committed in 040f8cc.
## 2026-11-17 - E6 OpenRef arm: calibration, controls, and the arm stops (jobs 33616, 33617)

vlm stack (D35, commit 01d882e): find() and exists() by Qwen3-VL-8B with the frozen S1 prompt,
parser and decoding; SigLIP 2 and Depth Anything unchanged; shared find() cache.

C-mod passed: the first 100 archived Qwen C5-L test programs re-executed on the modern stack
after the D35 patch reproduce the archived post-D34 outputs on 100 of 100 samples.

C-E6 failed as registered: find(full expression) matched S1 boxes within 1 px on 66.67 percent
of the 60 S1 smoke samples (criterion 80); mean F1 identical in every category (difference 0.00).
Diagnosis, keyed by the finder's own cache key: pixels identical on 60 of 60; generated text
identical on 28; boxes within 3/1000 of S1 on 30 more; 2 differ (one coordinate by 6/1000, one a
different object). The wrapper is correct; the residual is bf16 run-to-run variation in Qwen3-VL
coordinates, as in D28 for code generation. The 1 px criterion was set too tight; it was not
changed after the result. A first diagnostic keyed the cache by image size and expression and
mixed images of equal size; it was discarded and is not reported.

Calibration, OpenRef dev, first 50 per category (results/e6/calibration_dev.json):
one-box calls 76.5 percent of all calls, so the registered stop rule is triggered. By call type:
full ordinal 100 and full single 98 percent one box (one referent, correct); full multi 58
(mean 1.98 boxes for 2 to 50 targets); noun ordinal 50 (mean 3.64 boxes, SAM 3 at tau 0.4 16.62).
Target among the find(template noun) candidates: vlm 48 percent, SAM 3 90.
Dev preview, not a test: S3 two-clause F1 30.0 on vlm detections, 60.0 on SAM 3.
Single: the first box carries the target whenever any box does (42 of 42).

Decision: the OpenRef arm stops at calibration as registered; H4 to H6 are not tested. Reading:
used as find(), Qwen3-VL returns the few instances it judges relevant rather than enumerating
the class, so a program over it loses the candidates its sort and index need. A strong 2026
grounding model is not a drop-in detector for programs; this is measured, not assumed.
Next: the RefCOCO arm calibration as registered (100 RefCOCO testA samples).
## 2026-11-17 - E6 RefCOCO arm: stop rule triggered; E6 closes at calibration (jobs 33619, 33620)

Job 33619 exited before loading any model: eval/bare_noun.py runs its command line at import.
The calibration now takes ast_args from that file by AST, unchanged; job 33620 ran it.

Calibration as registered: RefCOCO testA, first 100 samples in codegen order, archived
C5-DeepSeek programs, 103 string-constant find() arguments, each run on the full image (nested
calls approximated on the full image), with Qwen3-VL find() (D35) and with SAM 3 at 0.3 (D33).
Results in results/e6/refcoco_calibration/.
  Qwen3-VL: one box on 103 of 103 calls (mean 1.00), no parse failures, 1.6 s per call.
  SAM 3: mean 3.88 boxes, one box on 16.5 percent, none on 16.5, 0.25 s per call.
  Referent among the candidates, first call of each program: Qwen3-VL 71.0, SAM 3 78.0.
  Rank: not measurable for Qwen3-VL (no call returned two boxes); for SAM 3 the best box is
  first on 55.56 percent of 63 calls.

Registered stop rule (one box on most calls) triggered at 100 percent. E6 stops at calibration on
both arms; H1 to H6 are not tested and no accuracy is reported.

Reading: asked for every instance of a noun, Qwen3-VL-8B returns the one it judges most salient,
on every RefCOCO program call; on OpenRef ordinal it lists 3.6 where SAM 3 lists 16.6. A program
over it degenerates to find(noun)[0] and discards the expression the same model grounds directly
(E9). A 2026 grounding VLM is not a drop-in detector for visual programs; programs need an
enumerating detector, and composition stays with the program.
## 2026-11-17 - Code-generation latency from archived generations (no new run)

scripts/codegen_latency_summary.py reads gen_latency_s from the archived OpenRef test
generations (jobs 33415, 33416, 33598, 33600; 1,681 programs each). gen_latency_s is the wall
time of one generate() call divided by the programs in its batch: a per-program cost at that
batch size, not single-request latency. Max 320 new tokens, greedy.
  Qwen2.5-Coder-7B, batch 8:  C5-L mean 1.476 s (median 1.215, p90 2.506), peak 19,598 MiB;
                              C5-O mean 1.448 s (median 1.355, p90 2.336), peak 20,067 MiB.
  DeepSeek-Coder-V2-Lite, batch 2: C5-L mean 1.863 s (median 1.551, p90 2.992), peak 31,450 MiB;
                              C5-O mean 1.703 s (median 1.334, p90 2.945), peak 31,607 MiB.
With execution (job 33589: 0.516 s legacy, 0.770 s modern) a query costs about 2.0 to 2.6 s,
against a median of 1.15 to 1.54 s for Qwen3-VL-8B directly (E17 S1). The halves were measured
on different datasets, so the sum is an estimate. Single-request latency (demo) not measured.
### Addendum 2026-11-17: E20 manual codes, 20 samples (seed 4)
Codes proposed by an AI assistant from the trace and confirmed by the student (as in E19
amendment 4); results/e20/sample20_codes.tsv. F 7, S 11, V 1, W 1, X 0. Registered prediction
"among R samples S exceeds V" holds (11 against 1). Within S (descriptive): a small or partial
detection taking the extreme or middle position 5, depth logic 3, "center" read as the median
candidate 1, direction under the bottom-left origin 1, another real object in the requested
position 1. In 2 of the 7 F samples the program passed find() the same text B0 received; the
only difference was the 0.3 threshold.

## 2026-11-18 - E20: why programs lose to their detector (work of 2026-11-17, job 33621; entry omitted earlier)

This entry was meant to be written on 2026-11-17 with the E21 pre-registration and was not; the
addendum above, with the manual codes, refers to it.

Trace of every C5-DeepSeek loss to the corrected baseline on modern RefCOCO testA (program IoU
< 0.5, B0 IoU >= 0.5): 1,264 samples, control 0 mismatches against the archived post-D34
predictions. Automatic codes: F whole image returned 601 (47.55 percent), R referent among the
candidates 590 (46.68), W referent in no candidate list 43 (3.40), X error 30 (2.37). The
registered prediction (W largest) is falsified. Of the 601 F samples, 580 follow a full-image
find() that returned nothing at threshold 0.3; the program's prompt-taught fallback
(return image_patch) then returns the whole image.

Post hoc counterfactual (scripts/e20_fallback_counterfactual.py, results/e20/
fallback_counterfactual.json): replacing each whole-image prediction with the corrected B0
prediction raises every modern program cell, +3.7 to +15.6 points. C5-DeepSeek: RefCOCO 54.98 to
65.23 (B0 69.70, gap -4.47), RefCOCO+ 49.53 to 60.32 (B0 58.35, +1.97, +0.96 to +2.99), RefCOCOg
56.08 to 65.94 (B0 71.12, -5.18). About 70 percent of the C5-DeepSeek RefCOCO gap to the
detector is this fallback. Found on test, so it was registered as E21 and tested on val.
E14 removed the same artefact from the baseline but not from the programs.

Correction of scope (entry of 2026-11-02, E15): E15's nine features included "the recorded
return kind is a patch", which does not distinguish a whole-image patch. The E15 result holds
for its features; the wording "any statically decidable property of the program, the query or
the execution outcome" in that entry is too broad and is withdrawn.

Single-request generation latency (batch 1, C5 prompt, 60 OpenRef test queries, first 5
excluded; jobs 33622, 33623): Qwen2.5-Coder-7B mean 1.41 s (median 1.37, p90 1.38), 15.2 GB;
DeepSeek-Coder-V2-Lite mean 2.08 s (median 1.98, p90 2.65), 30.7 GB.

## 2026-11-18 - Fallback counterfactual on the legacy stack; E21 RefCOCO val crash (D37); E22 smoke

Legacy stack, post hoc, same procedure as the modern counterfactual
(results/e20/fallback_counterfactual_legacy.json). Modern output re-run after the script gained
its stack argument: byte-identical. Whole-image returns are rare on legacy (GLIP at 0.2): C5
1.41 to 4.96 percent of samples, against 17.4 to 25.7 on modern (SAM 3 at 0.3). The rule gains
+0.12 to +1.75 points on legacy C5 cells (DeepSeek RefCOCO +0.12, RefCOCO+ +0.16, RefCOCOg
+0.56) against +9.9 to +10.8 on modern. After the rule, legacy C5 stays below its corrected B0 by
1.73 to 14.00 points. Reading: the whole-image loss is produced by the SAM 3 threshold together
with the prompt-taught fallback; it is not a property of the programs. The legacy gap is the
programs' own.

E21 execution (job 33643): RefCOCO+ val completed; RefCOCO val stopped on one sample whose
returned object had left and upper attributes but a None bound (TypeError in the box
conversion). D37 guards the conversion; RefCOCO val is re-run (job 33653). E21 results are
recorded together once both splits exist.

E22 smoke (job 33644, 20 RefCOCO testA queries): 20 of 20 outputs contain a def execute_test
function. 8 of 20 tests check position with best_text_match (for example "left person" against
"right person") although the prompt says not to. The prompt is not changed after the smoke: it
was committed with the registration, and on a crop a position test mostly fails and sends the
sample to the stronger B0, so the behaviour can only favour PropTest here. Full generation for
RefCOCO+ val submitted (job 33654). The results files were committed in 20eef0b, whose message
names this entry; the entry itself is committed separately.

## 2026-11-18 - Spec-Guard G4 was specified on 2026-11-02; P4 holds; guard package and G4

docs/specguard_spec.md (2026-11-02) already specified G4: when the result is absent, an error,
not a patch, or covers substantially all of the image, return the perception module's top
detection for the full query. The E20 whole-image finding and the E21 rule are therefore G4's
whole-image clause, specified before any result; only the counterfactual's timing is post hoc.
Its prediction P4 (larger gain on modern than on legacy) holds on the test counterfactuals:
modern C5 +9.9 to +10.8, legacy C5 +0.12 to +1.75. Specification amendment of this date fixes
the operational definition (within 1 px) before G4 as a whole is computed on val.

src/specguard/guard/checks.py now holds G1, G2 (copied unchanged) and G4; the equivalence test
(scripts/test_guard_equivalence.py) gives identical G1 and G2 decisions to the offline script on
every archived program. Experiments and the demo use this package from now on.

## 2026-11-18 - E21 result: the whole-image fallback on unseen val splits (jobs 33643, 33653)

Registered rule (G4's whole-image clause) on fresh C5-DeepSeek programs, modern stack after D34,
SAM 3 at 0.3; results/e21/e21_results.json. Ref_id cluster bootstrap, 10,000 draws, seed 4.
  RefCOCO val (10,834): program 52.21, rule 60.94, corrected B0 68.52; whole-image returns 18.04
    percent. Rule - program +8.73 (+8.13, +9.34); rule - B0 -7.58 (-8.56, -6.60).
  RefCOCO+ val (10,758): program 44.51, rule 53.48, corrected B0 53.46; whole-image returns 23.36
    percent. Rule - program +8.97 (+8.34, +9.60); rule - B0 +0.02 (-0.80, +0.83).
H1 (rule raises accuracy on both splits) holds. H2 (RefCOCO+ routed program above B0) is
falsified: it equals B0; the +1.97 on test did not replicate. H3 (RefCOCO routed program below
B0) holds. One RefCOCO val sample was scored InvalidPatch under D37.

G4 as specified (also routing errors and non-patch returns; results/e21/g4full.json,
pre-specified, descriptive): fires on 19.69 and 25.15 percent; accuracy 61.69 and 54.12;
G4 - program +9.48 and +9.61; G4 - B0 -6.83 (-7.79, -5.87) and +0.66 (-0.15, +1.45).

Reading: the gain from G4 replicates on unseen data at about 9 points, close to the +9.9 to +10.8
seen on test. With G4 the programs reach their detector on RefCOCO+ and stay 6.8 to 7.6 points
below it on RefCOCO; they do not exceed it on either split. This answers the Week 8 gate
question "does Spec-Guard reach or beat B0": only through fallback, and not on RefCOCO.

## 2026-11-18 - E22 result: PropTest-style baseline against the whole-image rule (jobs 33676, 33677)

Registered design (D36): DeepSeek-written property tests run on the E21 C5-DeepSeek programs; a
sample falls back to corrected B0 on program failure, missing test, test error or failed assert.
results/e22/e22_results.json; ref_id cluster bootstrap as E21. Exec records 10,834 and 10,758.
Test outcomes, RefCOCO val: pass 4,879, assert_fail 5,731, program_fail 179, test_error 43,
no_test 2. RefCOCO+ val: pass 4,285, assert_fail 6,267, program_fail 193, test_error 7, no_test 6.
  RefCOCO val: program 52.21, PropTest 65.49, E21 rule 60.94, both 67.07, B0 68.52.
  RefCOCO+ val: program 44.51, PropTest 53.35, E21 rule 53.48, both 54.90, B0 53.46.
H1 (PropTest raises accuracy on both splits) holds: +13.28 (+12.38, +14.18) and +8.84 (+7.99, +9.68).
H2 (more than 50 percent of whole-image returns pass their test) is falsified: 15.40 and 19.58
percent pass; the generated tests catch most whole-image returns.
H3 (rule beats PropTest on both splits) is falsified: -4.55 (-5.35, -3.77) on RefCOCO,
+0.13 (-0.55, +0.81) on RefCOCO+.
PropTest - B0: -3.03 (-3.69, -2.36) and -0.11 (-0.71, +0.49).
Program + both (a pre-registered condition with no hypothesis attached; descriptive):
both - B0 -1.45 (-2.06, -0.83) on RefCOCO and +1.44 (+0.91, +1.98) on RefCOCO+.

Reading: a published-style test check with the same fallback recovers more than the whole-image
rule on RefCOCO and the same on RefCOCO+, because its tests reject most whole-image returns and
route over half of all samples to B0. The rule's advantage is cost (no second generation), not
accuracy. Neither method exceeds B0 on RefCOCO. The combination is the first condition in the
project with an interval above B0 (RefCOCO+ only); it carries no hypothesis and is reported as
descriptive. The gate reading of E21 is unchanged.

## 2026-11-18 - E22 test-generation cost (from archived metadata)

results/e22/tests_refcoco_val_meta.json and tests_refcoco+_val_meta.json, DeepSeek-Coder-V2-Lite,
batch 2, max_new_tokens 192, peak 30,268 MiB. elapsed_s_this_run 10,287.5 s for 10,834 queries and
14,063.0 s for 10,758: 0.95 and 1.31 s per query. Program generation for the same model and batch is
1.70 to 1.86 s per query (OpenRef, latency entry), so the tests add about 51 to 77 percent to
generation time; the whole-image rule adds no model call. Caveats: the field covers the last run only
if a job was resumed; different datasets; shared GPU. This supports stating the rule's advantage as
cost, with these caveats.

## 2026-11-19 - E23 result: PropTest-style check and whole-image rule on testA (jobs 33685, 33686, 33691, 33692)

Registered 2026-11-18 (tag e23-registered) before any E23 job; records archived with SHA-256 before
analysis (commit ca31a75). Test extraction: no sample without a test on either split (stop rule not
triggered). Control C-E23 passed on both splits: record SHA-256 matches the manifest; program 54.98 and
49.53 equal E18; B0 69.70 and 58.35 equal E14; rule 65.23 and 60.32 equal E20.
results/e23/e23_results.json; ref_id cluster bootstrap, 10,000 draws, seed 4.
  RefCOCO testA (5,657): program 54.98, PropTest 66.70, rule 65.23, both 68.87, B0 69.70;
    Qwen3-VL-8B end to end 93.39 (E9, same samples).
  RefCOCO+ testA (5,726): program 49.53, PropTest 58.19, rule 60.32, both 60.51, B0 58.35;
    Qwen3-VL-8B end to end 90.27.
H1 (PropTest raises accuracy on both) holds: +11.72 (+10.50, +12.99) and +8.66 (+7.51, +9.82).
H2 (RefCOCO, rule below PropTest) holds: -1.47 (-2.55, -0.39).
H3 (RefCOCO+, both above B0) holds: +2.17 (+1.50, +2.84).
H4 (RefCOCO, both below B0) holds: -0.83 (-1.63, -0.04); the upper bound is close to zero.
Descriptive, pre-specified: PropTest - B0 -3.01 (-3.91, -2.10) and -0.16 (-0.98, +0.68); PropTest
routes 52.02 and 56.11 percent of samples to B0, the rule 20.58 and 25.69 percent; 19.59 and 22.84
percent of whole-image returns pass their test. Not hypothesised: on RefCOCO+ testA the rule exceeds
PropTest, +2.13 (+1.27, +3.00), where val gave a tie.

Reading: E22 replicates on testA. The combination of the rule and the PropTest-style check is above B0
on RefCOCO+ on two splits (val, descriptive; testA, registered), with the limitation stated at
registration that the rule was found on testA, so the testA result is not an independent confirmation
of the rule. On RefCOCO no check reaches B0. Qwen3-VL-8B end to end is 21 to 32 points above every
program condition on the same samples (results/tables/phase2b_t7.md). The gate reading is unchanged.

## 2026-11-19 - Correction to the E23 result entry

The E23 reading states that Qwen3-VL-8B end to end is "21 to 32 points above every program condition".
Computed from results/e23/e23_results.json, the gap is 24.52 to 40.74 points across the four
program conditions and both splits (smallest: RefCOCO testA, rule and check; largest: RefCOCO+ testA,
program alone). The earlier sentence is left unchanged above; this entry supersedes its numbers.

## 2026-11-19 - Qualitative figure (fig_qualitative)

Selection rule fixed in scripts/make_qualitative_figure.py and committed before the script was run
(commit 7cbbbc2): RefCOCO testA, modern C5-DeepSeek records (E23 copy); four categories; two samples
per category drawn with random.Random(4) from the sorted eligible indices; no other filter.
Convention control before drawing: program 54.98, B0 69.70 and Qwen3-VL-8B 93.39 recomputed from the
records equal the archived summaries, so box keys and coordinates are correct.
Eligible: (a) whole image returned, program wrong, B0 right 601; (b) program right, Qwen3-VL-8B wrong 61;
(c) program right, property test fails, B0 wrong 231; (d) program and B0 wrong without a whole-image
return 790. Category (a) equals the E20 count of code F (601), found by a different script.
Picked: a 2412, 3030; b 654, 4175; c 2623, 3078; d 744, 1145. Each pick was checked against its
category conditions and every box lies inside its image. Sample 4175 is near the threshold (program
IoU 0.53, Qwen3-VL-8B 0.47); kept, because the rule was fixed. In 654 and 1145 the program box equals
the B0 box (the descriptive phrase passed to find(), C5). Queries are shown verbatim, including the
dataset's own spelling ("girl in wite").
Caption draft: Examples from RefCOCO testA, two per category, drawn at random (seed 4) by a rule fixed
before viewing. Dashed black: ground truth; blue: C5-DeepSeek program; orange: B0, SAM 3 top-1 for the
full expression; green: Qwen3-VL-8B. (a) The program returns the whole image; G4 routes the sample to
B0. (b) The program is right where Qwen3-VL-8B is wrong; the second example lies near the IoU 0.5
threshold. (c) A correct program fails its generated property test and is routed to a wrong B0 box.
(d) The program and B0 are both wrong.

## 2026-11-19 - E19 second coding: intra-coder reliability (amendments 5 and 6)

Second coding of the 80 E19 programs from the blind package (items pooled and shuffled, seed 19;
generator and recorded codes hidden). Coder: the AI assistant that proposed the recorded codes,
so the result is intra-coder (test-retest) reliability, not inter-coder agreement (amendment 6).
The coder did not open the *_codes.tsv files or key.json before the sheet was complete
(sheet sha256 d5bff2a1...). Script: scripts/e19_agreement.py, unchanged; output
results/e19/second_coder/agreement.json (commit 7261e08). Primary codes only.

Agreement, raw / Cohen's kappa (95 percent bootstrap interval over items, 10,000 draws, seed 4):
all 80: 73.75 / 0.661 (0.542, 0.776); Qwen 40: 100.0 / 1.0; DeepSeek 40: 47.5 / 0.343
(0.182, 0.506).

Disagreements: 21, all DeepSeek. 17 are recorded G re-coded N, all count-slice programs (ordinal
read as a fraction of the sorted list). The other 4: G to D 2, G to B 1, A to N 1. E, N and D
agree in every item in both samples. DeepSeek primary counts, second coding: N 27, D 6, E 3, G 2,
A 1, B 1.

Reading: the disagreement is systematic, at the N/G boundary. The definitions do not say whether a
single count-based slice is "no grouping" (N) or "a criterion that cannot separate lines" (G).
The DeepSeek split between N and G is therefore not reliable. The finding that DeepSeek
replaces grouping by count-based slicing holds under both codings. Qwen's perfect agreement is weak
evidence, because its programs are near-identical templates and the coder is the same. Recorded codes
are not changed and disagreements are not adjudicated (amendment 5). For the paper: report N and G
jointly for DeepSeek, state the boundary ambiguity, and keep an independent coder as an open item.

## 2026-11-21 - E24: Spec-Guard on untouched testB (jobs 33757, 33758, 33768, 33778, 33817, 33818, 33822, 33836, 33837)

Registered 2026-11-19 (commit b022387, tag e24-registered) before any job. Inputs archived before the
analysis: B0 (cfc91fa), tests (c51bc63), programs and records with SHA-256 MANIFEST (aced1e6).
Analysis scripts/e24_analyze.py, unchanged, run by the watcher 2026-11-21 00:39 to 00:43.
Output results/e24/e24_results.json, committed in 5a5f4d0 (tag e24-final). That commit's message names
a research-log entry it does not contain: the first patch for this entry stopped at an assert (it
expected 4889 C1 program failures on RefCOCO+; there are 4888 and one assert_fail), so this entry was
committed separately. Intervals: 95 percent ref_id cluster bootstrap, 10,000 draws, seed 4.

Control C-E24 passed in full. (a) The E22 val accuracies and intervals were reproduced on both splits.
(b) to (d) For all six cells: SHA-256 matches the MANIFEST, counts 5095 and 4889, 0 query mismatches,
B0 equals the E14 summary (67.85, 49.66). No test was missing for more than 0.08 percent of samples,
so the stop rule was not triggered.

Accuracy, c5_ds (DeepSeek, C5), RefCOCO testB / RefCOCO+ testB: program 48.62 / 39.68; rule 55.13 /
46.64; PropTest-style 63.67 / 49.11; Spec-Guard (both) 64.61 / 49.89; B0 67.85 / 49.66.

H1 holds. Spec-Guard - PropTest: +0.94 (0.66, 1.25) and +0.78 (0.51, 1.07).
H2 holds. Spec-Guard - program: +16.00 (14.62, 17.40) and +10.21 (8.90, 11.54).
H3 is falsified. RefCOCO+, Spec-Guard - B0: +0.22 (-0.60, +1.07); the interval includes zero.
H4 holds. RefCOCO, Spec-Guard - B0: -3.24 (-4.13, -2.38).
H6 holds. Qwen2.5-Coder-7B, both - PropTest: +0.77 (0.49, 1.06) and +0.90 (0.59, 1.21).
H7 holds. Accepted minus all programs: +21.96 (20.09, 23.83) and +19.39 (17.18, 21.57). The accepted
shares are 40.29 and 33.48 percent.
H8 is falsified. RefCOCO+, accepted program - B0: +0.67 (-1.79, +3.26).
Not hypothesised: on RefCOCO, accepted program 70.58 against B0 78.62 on the same samples.

H5 is reported as registered (False), but it is degenerate. DeepSeek with the C1 prompt produced no
correct program on either split (accuracy 0.00). program_fail occurred on 5095 of 5095 samples and
on 4888 of 4889; the one remaining RefCOCO+ program ran and failed its test. Every sample was routed
to B0, so "c5_ds both - c1_ds both" equals Spec-Guard - B0. This is the known C1 behaviour
(2026-09-30 entries, D19: the ImagePatch class is redefined inside a markdown fence and
execute_command is not defined). DeepSeek C1 had been excluded from the Phase 1 tables for this
reason, and the E24 design did not take it into account. E24 therefore gives no ablation of the
specification.

Reading. The method claim holds once on untouched data, with two generators and two splits. The
margin is small: 0.8 to 0.9 points, against +2.17 and +2.32 on testA. The PropTest-style test alone
already rejects most whole-image returns; 11.83 and 10.78 percent of them pass, for DeepSeek and
Qwen on RefCOCO. Spec-Guard equals B0 on RefCOCO+ and stays below it on RefCOCO. The checks select
better programs (H7), but on the accepted samples the program does not beat the detector. Decision
rule as registered: H1 holds on both splits, so Paper 1 is proposed as diagnosis plus method, with
the method's gain stated as small and consistent, not as beating the detector.

Operational notes. Qwen generation jobs 33779, 33783 and 33793 were each cancelled by root (uid 0)
at programs 729 to 736 under 25 shards. After a move to 51 shards (watcher v3, bb137bc), 33817 ran
to completion. Execution job 33821 was cancelled by root after 21 minutes, and the watcher
resubmitted it as 33822. No run was changed in content: batch, decoding and the executor are as
registered. The cause of the root cancellations is not established; it is to be asked of the HPC
administrators.

## 2026-11-21 - E25: a grouping primitive for ordinal composition (jobs 33847, 33848, 33849, 33850)

Registered 2026-11-21 (commit e5e08a0, tag e25-registered) before any job; control C-E25 (a) had
passed on dev, 776 of 776, and (b) on the archived E19 files. Dev jobs 33847 (Qwen) and 33848
(DeepSeek), 50 per category: parse 150 of 150 each, Qwen no marker, DeepSeek 98 marked programs
stripped as registered; group_lines called in 20 of 20 two-clause programs each; dev control passed
(results/e25/dev_check.txt, commit ead1803). Frozen under tag e25-frozen; git diff from
e25-registered over src, scripts and prompts empty. Test jobs 33849 (58 min) and 33850 (68 min),
exit 0, 1,681 records each, 46 and 53 failed executions.

Analysis scripts/e25_analyze.py: control C-E25 passed for both generators. Qwen two-clause 69.54
(C5-O 4.64), +64.90 (56.95, 72.85); ordinal 71.28, +44.62 (35.90, 53.33) over S1, -2.56 (-7.18,
+2.05) against S3; multi -1.01, single +2.19. DeepSeek two-clause 38.48 (C5-O 6.62), +31.85 (23.85,
40.02). H1 to H4 and H6 hold; H5 is falsified (program not distinguishable from the rule).

The registered side-match descriptive gave 27 of 150 for Qwen. A first suspicion that the
descriptive's regex missed keyword arguments was checked on the program text and rejected: every
Qwen call is positional. Qwen groups rows first on column templates. D39 records the post hoc
stratification (scripts/e25_stratify.py): regular grids 89.42 against 92.31 for S3, irregular
36.00 against 48.00; DeepSeek binds indices to the wrong clause in 119 of 123 column programs.

Comparison with published 2026 results (indicative, not same-sample): the best ordinal F1 in the
OpenRef paper (arXiv 2605.25706, Table 2) is 46.7 (Qwen2.5-VL-32B). Our Qwen3-VL-8B runs agree with
independent published numbers: OpenRef S1 within 3 points of the paper in every category, and E9
within 0.1 point of EGM (arXiv 2601.13633, Table 4) on RefCOCO testA, RefCOCO+ testA and RefCOCOg
test.

## 2026-11-21 - E27: robustness to phrasing (jobs 33853 to 33856 dev; 33859, 33860, 33871, 33872 test)

Registered 2026-11-21 (commit 24174fc, tag e27-registered) before any job. Control C-E27 (a) passed
before registration on 3,868 paraphrases; S3 on P0 equalled archived E17 S3 on 192 of 192.
Dev jobs 33853 (Qwen, 6.5 min), 33854 (S1, 12 min), 33855 (DeepSeek, 11 min), 33856 (normaliser,
25 s): dev control passed for all four. The E17 parser read only 26 of 40 P1 and 10 of 40 P3
normalised dev lines; the lines inspected had correct content in the paraphrase's clause order.
Amendment 1 (S3-N reads clauses in either order; mode s3n only) was written, dev re-checked
(0 of 200 unparsed) and committed with the dev outputs before the tag e27-frozen. git diff from
e27-registered to e27-frozen over src, prompts and the program, S1 and paraphrase scripts: empty.

Test jobs completed with exit 0. scripts/e27_analyze.py was first started before job 33871 had
written its output and stopped at the missing file before writing anything; its control (a) step
regenerated the manifest identically. Run again after all jobs: control C-E27 passed in every part.

Results: H1, H3, H4, H5 hold; H2 is falsified (C5-G Qwen loses 17.71 points on paraphrases, all on
two-clause expressions). S3-N, with no direction predicted, is 19.92 points above C5-G Qwen on
paraphrases and loses 0.91 points itself. S1 gains 15.89 points on natural phrasing. Details in
docs/experiments.md (E27 result).

## 2026-11-21 - E28: decidable router (jobs 33884 dev, 33887 test)

Registered 2026-11-21 (commit 265c8c7, tag e28-registered) before any job; control C-E28 (a)
passed before registration (776 of 776). The handover addendum for E25 to E27 was committed before
it (07175bf, tag phase2b-e27-final). Dev job 33884 (3 min 49 s): dev control passed, but the
normaliser wrote "from left {first} <noun>" for 29 of 50 multi-target and 26 of 50 single-target
dev expressions. Amendment 1 (query-preservation check on route T) was written and checked on the
archived E27 normaliser outputs (keeps 200 of 200 dev lines, rejects 9 of 959 test lines, each a
normaliser error); dev re-checked (multi and single routed T 0 of 50 each; ordinal 210 of 210);
committed with the dev outputs and frozen (8640e05, tag e28-frozen). git diff over every other
E28 input empty.

Test job 33887 (32 min, exit 0). The first run of scripts/e28_analyze.py was interrupted by hand
during the bootstrap, before anything was written; it was re-run in the background with stdout
saved to results/e28/analyze_stdout.txt. Control C-E28 passed in every part. H1 to H5 hold. The
router as registered, scored from the same run, would have failed H2 (multi -24.24). Details in
docs/experiments.md (E28 result).

## 2026-11-21 - E29: the router with DeepSeek on route P (offline)

Registered at a872d10 (tag e29-registered) with the analysis script, which had not been run;
run once after the commit in the background (stdout archived). Control C-E29 passed. H1 to H4 hold.
DeepSeek router 63.71 against 63.45 for the Qwen router on all template rows (+0.25, -1.14 to
+1.61), although DeepSeek alone is 26 points lower on ordinals. Details in docs/experiments.md
(E29 result). Next: deployment D1 (roadmap Section 16.7), then the literature check.

## 2026-11-21 - D1: live demo service (roadmap Section 16)

FastAPI service with its own interface (deploy/, configs/deploy.yaml; branch d1-ui, merged by
fast-forward into main). Installed into the specguard environment with its own interpreter: nine
new packages (fastapi 0.162.5, the last release for Python 3.10), no existing package changed;
torch 2.11.0+cu128 and transformers 5.17.0 unchanged. Offline start-up control: 77 of 77 archived
accuracies recomputed from the row records (14 Spec-Guard values of E23 and E24, 63 E18 post-D34
program records); all five RefCOCO-family splits joined to COCO images with no query mismatch.
RefCOCO parity control (job 33913, 50 testB rows, seed 4, code d0b0ab7): archived E24 programs
executed by the demo 50 of 50, detector-only answer against E14 50 of 50; regenerated programs
38 of 50 and live decisions 47 of 50 reported (D28); latency 7.05 s mean, 4.64 s median; peak GPU
54,255 MiB with Qwen2.5-Coder-7B and DeepSeek-Coder-V2-Lite. Job 33915 (duplicate) cancelled by
hand. Model names in the demo corrected to the checkpoints run (facebook/sam3, Depth Anything V2
Large). Live use on a group photograph: "the old man" fails on SAM 3 (no detection at 0.40;
top-1 at 0.0 is another person), while ordinal queries succeed; the interface explains such
failures and shows the detector's top five candidates. Next: OpenRef bench (deploy/run_d1_bench.sh,
with the demo stopped), push and tag d1-live, then the literature check.

## 2026-11-22 - D1: OpenRef latency and parity bench; recorded runs for the public showcase

deploy/run_d1_bench.sh at code 726f184 on one H100 NVL shard allocation, 100 fixed E28 test rows
(25 per query type, seed 4). Parity with the archived E28 run: route 100 of 100, route-T answer
boxes 50 of 50, normaliser line 92 of 100 (the 8 differing lines are multi-target and single-target
rows, each still routed as archived; generated text is reported, not required to match, D28). The
control passed. End to end 2,957 / 2,114 ms (mean / median), Qwen3-VL-8B 5,748 / 2,363 ms on the
same rows, peak GPU memory 40,950 MiB, cold start 14.39 s. Table: results/tables/d1_latency.md.

deploy/record_runs.py recorded 48 runs of the live service (examples and one group photograph,
both task modes; H100 NVL, Qwen3-VL-8B loaded), 0 errors, for the static public showcase
(deploy/export_static.py, 854 MiB). The recording was split across two folders by a folder move
during the run; the 13 files were moved into place after a check of each request against the index.

## 2026-11-22 to 2026-11-23 - E30: the registered router on gRefCOCO (registered ee000bc, tag e30-e31-registered)

Two 2026 comparison benchmarks registered before any job (D40): E30 gRefCOCO testA and testB, E31
Ref-Adv-s. E31 deferred: its manifest check stopped at row 432 (box and normalised box disagree).
E30 smoke run passed (job 33935); amendment 1 (out-of-memory rule, resume check, testB after testA);
its 47-shard part was not applied (correction recorded). Watcher scripts/e30_watch.sh submitted and
resubmitted the shards; scripts/e30_after_testA.sh ran the testA analysis once when testA was complete.
A second watcher started too early submitted a duplicate testA shard-1 job (33940); it was cancelled
while pending and wrote nothing.

Control passed on both splits (every row one record, 0 errors). testA, router against Qwen3-VL-8B:
sample F1 43.14 against 53.08 (H3 falsified, -9.94); no-target accuracy 30.69 against 0.72 (H1 holds,
+29.97, +28.54 to +31.44); multiple-target F1 43.91 against 53.28 (H2 falsified); single-target 51.36
against 92.16. testB repeats the pattern (no-target +27.67). Below every published 2026 system on F1
(VGE 80.6, zero-shot Qwen3.5-9B 71.1, Groma 52.6, not same-run). Table results/tables/e30.md;
details in docs/experiments.md (E30 result).

## 2026-11-23 - E31, E32 and E33 (registered e6c2817, tag e31-e33-registered)

Registered before any job: E31 amendment 1 (Ref-Adv-s tolerance 2.5, clip; largest deviation found
2.40), E32 (empty if the router is empty, else Qwen3-VL-8B; confirmation on 4,000 untouched gRefCOCO
train expressions; val not used, it has no single-target row), E33 (one prompt sentence allowing an
empty answer). Watcher scripts/e31_e33_watch.sh; one job slot lent to the account's other user (hold
until 11:30); three E31 jobs cancelled on node1 while the other user's job waited for it, resumed from
their files. Analyses ran once at 21:27; control passed everywhere (E31: 1 error of 1,142).

E32 H1 falsified: rule below Qwen3-VL-8B, -4.20 (-5.25, -3.17); H2 holds (+13.85 over the router). The
router answers empty on 17.5% of target-present rows. E33 H1 holds on testA (router above the S1E
prompt on no-target accuracy, +17.63) and H2 holds (S1E +12.34 over S1, no cost where a target exists).
E31 H1 holds (Spec-Guard +6.83 over its program; +2.63 over B0) and H2 holds (Qwen3-VL-8B +24.78).
Tables results/tables/e32_e33.md and e31.md; details in docs/experiments.md.

## 2026-11-23 - Paper material: setup, datasets, reproducibility, remaining figures (no GPU job)

Checked the paper checklist (ten items) against the record: setup, datasets, figures and
reproducibility were complete but scattered. Consolidated in docs/paper_setup.md (no new result).
Cost against accuracy (scripts/make_cost_figure.py, descriptive, post hoc): from the stage timings of
every E30 testA and E31 row; control passed (total equals the sum of stages on every row; one E31 row
without timings). Median s per query: router 1.84, Qwen3-VL-8B 1.10 (gRefCOCO testA); B0 0.60, program
3.89, Spec-Guard 7.25, Qwen3-VL-8B 1.42 (Ref-Adv-s). The checked programs are slower than the 8B VLM;
evidence-map claim 12 narrowed and limit L8 added (docs/paper1_evidence.md, dated note).
Router schematic fig_router (scripts/make_router_figure.py). Qualitative v2: rule committed first
(31589b5), then selection written (results/figures/qualitative_v2_selection.json; eligible a 992,
b 1,661, c 2,637, d 14, e 360); rendering needs the images on the cluster.
Found that scripts/make_paper_figures.py had been replaced in 89a9dd0, so fig_gap, fig_rescue, fig_val,
fig_openref and the latency table could not be regenerated from HEAD. Restored from 8bd4e50 as
scripts/make_paper_figures_e23.py: 62 cross-checks pass, captions and latency table byte-identical;
PNGs differ only by a few pixels of bounding box (matplotlib 3.11.2 against 3.11.1), committed files
kept.
Later the same night: notes A and B added to the evidence map (limits L9, L10). On the cluster, main
was fast-forwarded to d1-ui and fig_qualitative_v2 rendered from the committed selection (e8a8f4d).
On viewing it, an S1 box identical to the S1E box was hidden under it; S1E is now drawn dashed
(selection unchanged) and the figure is to be rendered again. The tag phase2b-final already existed
(732123f, the first Phase 2B close); it is kept, and phase2b-complete marks the final Phase 2B commit.

## 2026-11-23 (night) - Pipeline walkthrough figures and the figure audit

Walkthrough: case rule committed first (0fe8aa1); GPU job 33991 ran the four cases with every perception call
logged; control passed (route and answer equal the archived runs). The first run kept 60 of the 108 boxes of
find("drink"), so the runner now keeps every box (231e053) and the job is to be run again. Figure script:
two figures at the ACL text width (router; Spec-Guard), controls before drawing. While reviewing the preview a
code-wrapping bug dropped one character at a bracket break ("List[ImagePatch]" drawn as "magePatch"); fixed,
and a control now requires the wrapped code to equal the program.
Figure audit (docs/figure_audit.md): Type 3 fonts in three figures; printed text below 6 pt in five; the
risk-coverage points were joined by a line although they are four acceptance rules. Fixed and regenerated
where the data are here; qualitative figures and walkthrough figures to be rendered on the cluster;
fig_architecture to be redesigned in Phase 3 (it predates the router).
Second walkthrough run (job 33992, 6c3a9b4 code with every box kept): control passed on all four cases;
find("drink") logged 108 of 108 boxes and the recomputed grouping returns the recorded answer. The first
cluster render (88e1bd1) drew grey panels: the run JSON stores no image path and the figure script fell back
to a placeholder. The script now resolves images by the runner's own case rule, checks each image's size
against the run, and stops instead of drawing a placeholder; rendered again with the real images (93f2f2c),
with fig_qualitative_v2 (titles on one baseline) and fig_qualitative (6.3 in) from the same session.

## 2026-11-23 (late night) - Findings page on the demo site

A Findings page was added to the demo (served live and in the static export from the same code): a stepper
over three walkthrough cases read from results/walkthrough/walkthrough.json (route T, Spec-Guard accepts,
Spec-Guard falls back), gRefCOCO and Ref-Adv-s panels from the E30 to E33 and E31 result files, the A2
acceptance panel with Note A, the cost panel, the registered hypotheses with post hoc flags, the limits and
the public paper figures. Published 2026 numbers (VGE arXiv 2611.22625 Table 1(a); Ref-Adv repository table)
are drawn only on the all-rows group and labelled as other runs. Figures with gRefCOCO or Ref-Adv-s images
are not published (D40). Fixed while reviewing the preview: the find() colour equalled the answer colour, so
the legend now follows the step; reference lines first spanned every subset although published numbers are
for all rows; the acceptance chart started at zero and hid the differences; the jump bar overflowed on a phone.

## 2026-11-24 (00:30) - Demo deployments updated

The researcher and supervisor were added to the About page (photographs supplied by the researcher, cropped
and saved without metadata; supervisor details from svnit.ac.in/maz, no phone number), with a credit line on
the Overview and the full institute name in the footer; horizontal overflow at phone width fixed on the Results
and About pages (71745cb). Deployed from 71745cb: static export on the login node (8948 files, 857 MiB);
GitHub Pages repository spec-guard-demo commit 0449e40 (11 public figures and the two photographs added);
Hugging Face Space humayunrahi739/spec-guard uploaded with a fine-grained write token passed for the one
command and unset afterwards (the token stored on the shared account is read-only and was not replaced). The
live service started on node1 (cold start control printed) and was stopped; it is started again for the
evaluation. The Space exists with the static SDK; the CLI's hf upload tried to create it as a Gradio Space
(402) because the stored token could not see it, so upload_folder was used.
## 2026-12-12 - E38 and E36 committed, the C-block closed, and the register corrected

Entries owed since 2026-11-24, recorded late. The log had no entry after the 2026-11-24 00:30 demo
deployment note while the following were already in the repository: E35's result (H1 holds, H2 falsified,
H3 holds +14.04 [+1.75, +28.07] on 57 rows); D41 and the E35 CPU variant (e3423e6); D42, the specification
delivered through the generators' chat templates, effect unmeasured (05d18dd); the A4 spatial split, the
published comparison and the E36 DeepSeek analysis (52c4a7e); the E38 registration (tag e38-registered,
b0fff11) and its manifest (da6b33d). They are named here with their commits rather than written out, so the
gap is visible and nothing is reconstructed from memory.

Pull request 1 was merged on GitHub on 03 December 2026 (0285e7c: a68d2aa setting the register counter, and
0bedb9e recording the SHA-256 of the E38 manifest). It had never been pulled into this clone, which was still
at da6b33d, so this clone's register header still read "Next deviation number: D38". That is the cause of the
counter confusion recorded below; nothing had been reverted.

E38 (job 34460, 40 shards; the registration named 51; no cancellation), run 01 December 2026, committed today
as 480509f with its normalised records and template programs following in f9508f7 after an incomplete first
add. Analysis scripts/e38_analyze.py, unchanged. Every control passed: manifest 628 rows (RefCOCO testA 147,
RefCOCO val 421, RefCOCOg test 60); every row normalised and routed; 535 template executions at tau 0.40; 628
C5-G programs and executions; B0 joined on every row. Acc@0.5 over all 628 rows: router 41.08, C5-G Qwen
40.13, B0 45.86. H1 falsified, router minus C5-G +0.96 (-2.05, +3.95). H2 falsified, router minus B0 -4.78
(-10.08, +0.65). Route T took 514 of 628 rows against 535 as registered (RefCOCO testA 126 against 130, val
332 against 346, RefCOCOg test 56 against 59), recorded as D45. Descriptive, archived: Qwen3-VL-8B 86.39 on
the RefCOCO testA rows and 90.00 on the RefCOCOg rows. Reading: the router's OpenRef ordinal advantage does
not transfer to ordinal expressions written by the annotators of RefCOCO and RefCOCOg. Paper 1 was submitted
on 06 December 2026 without this result, because it was neither committed nor logged at the time; the paper
and the report now owe the bound.

E36, committed today as 86a5435. The Qwen arm had completed at 5,657 rows with the C5 index set, but its
records sat in the gitignored outputs/runs/ tree, so the committed result pointed outside results/. The
records were copied to results/e36/records/e36_c6_q7_refcoco_records.jsonl, the name
scripts/e36_analyze.py looks for, SHA-256
fe39829538d68629c4165601174159303ce050691b82f428b8674cf60abc9f15, and scripts/e36_analyze.py ds q7 was
re-run so the committed result points at the archived file. H1 and H2 hold for both generators. The 176-row
partial is kept as e36_c6_q7_refcoco_records_partial176.jsonl and is not evaluated.

C1, the GREC Pr convention, settled without a run. The GREC definition (arXiv 2308.16182) leaves the Pr
denominator implicit, so the official evaluation code was read: mdetr/datasets/refexp.py in
github.com/henghuiding/gRefCOCO reports Pr as correct_image / num_image, with no-target images inside the
denominator and a correct rejection scoring F1 = 1.0. That is the same quantity as this project's exact-set.
The published Pr rows are therefore admissible as Tier 2.

C5, the scorer's score filter. scripts/e30_e31_analyze.py reads boxes only and consults no score or confidence
field. The GREC reference implementation discards predictions below 0.7 inside the scorer; this project's
0.40 is SAM 3's detector threshold inside the pipeline, not a scorer filter. The published figures therefore
carry a scorer-side filter this project does not apply, which can only remove predictions and so can only
lower a published Pr.

C6, the GIoU sensitivity of exact-set, committed as 7c87477. scripts/giou_sensitivity.py recomputes exact-set
from the archived E30 and E32 records under generalized IoU at 0.5 beside plain IoU at 0.5, with the same
greedy one-to-one matching, and writes results/e30/giou_sensitivity.json. A metric self-test asserts that
GIoU equals IoU on identical boxes, is negative on disjoint boxes and never exceeds IoU. Controls: the IoU
path reproduces every registered exact-set figure exactly (router 31.23 testA, 30.82 testB, 27.22
confirmation; Qwen3-VL-8B 28.74, 30.24, 30.58) with 0 missing and 0 extra records on 19,200, 16,063 and 4,000
rows. Result: the all-rows exact-set moves by at most 0.20 points, the router's by at most 0.08, the largest
difference over all systems, splits and target-count groups is 0.61, and on the no-target column the
difference is exactly 0.00 on every split. No GPU, no new run.

C2, the published rows, committed as 2c5b29f. The forty-two gRefCOCO rows of RC-GRPO Table 1 (arXiv
2608.04698v1) were added to deploy/published_2026.json under grefcoco_val, grefcoco_testA and
grefcoco_testB, with pr, n_acc and source per row; six Qwen2.5 rows carry a caveat because they are garbled
in the source HTML and one arm assignment was inferred. The hardcoded sentence in
scripts/make_published_comparison.py stating that no published no-target figure existed was replaced and
results/tables/published_comparison.md regenerated from the committed script; every comparison row is
unchanged, which confirms that the new Pr rows are not drawn into a sample-F1 comparison.

The deviation register. D43 (detector area filter off) and D44 (C1 is the project's base specification), both
recorded 2026-12-01, were committed today, and D45 was added for the E38 route-share difference. The header
counter had read D38 in this clone for the reason given above; it now reads D46, with D19 to D45 present and
no gaps. A second counter line introduced alongside D45 was removed in d6c61cc, which also appends a note
giving the correct account, because the commit message of 1eb4963 states a wrong one and cannot be rewritten.
No entry was renumbered at any point.

Pushed to GitHub as 0285e7c..f9508f7 and f9508f7..d6c61cc. Left untracked deliberately:
results/figures/paper1/, because no committed script writes to that directory, and
scripts/qwen3vl_baseline.py.prefix32, pending a diff against scripts/qwen3vl_baseline.py.
**Addendum (2026-12-12).** scripts/qwen3vl_baseline.py.prefix32 differed from the committed script only in
reading the manifest with a plain tab split instead of csv.reader; nothing referenced it, so it was removed.
results/figures/paper1/ is not committed: its three figures have the same height as the canonical
results/figures/fig_report_* files and a different width (cost 2047x636 against 1845x638, no_target 1579x596
against 1691x596, risk_coverage 1361x693 against 1471x693), so they are the same figures re-rendered at the
paper's column width, but no committed script writes to that directory and the width is recorded nowhere.
They are regenerated from a committed script before they are committed.
## 2026-12-12 - Removed three models from hf_cache; conda cache cleaned
Freed: DA3MONO-LARGE 1.3 GB, CLIP ViT-L/14 6.4 GB, MiDaS dpt-hybrid 0.5 GB, plus the conda package cache. Disk before: 477 of 500 GB.
Reasons: DA3 was rejected under D26 before any wrapper was written; CLIP and MiDaS served only the legacy stack, whose E7 results are archived (roadmap 15.4). No remaining phase needs them.
Re-download IDs (login node only): depth-anything/DA3MONO-LARGE, openai/clip-vit-large-patch14, Intel/dpt-hybrid-midas.
## 2026-12-13 - E39 (D46): Yi-Coder-9B C3 and C4 on the 2026 stack

Why: Paper 1 Table I (submitted 2026-12-06) printed 2026-stack Yi-Coder-9B C3 49.73 and C4 49.83 on RefCOCO
testA with no run, record or registration behind them (Open_Items A1), contradicting D27. A read of every
archived Yi RefCOCO testA record on 2026-12-12 found neither value.
Registered: 8371807, tag e39-registered; deviation D46; counter set to D47 in 278630b.
Run: job 34844, scripts/run_e7.sh modern configs/e39_yi_modern.txt, SAM 3 at 0.3, 16 GPU shards,
started 2026-12-12 19:02, three cells executed, none failed; peak GPU memory 12,344 MiB.
Control C-E39 passed: re-executed C5 Acc@0.5 52.98 against the archived 52.98; 0 of 5,657 rows changed hit
status; 1 row differs in IoU by more than 1e-6 without changing its hit.
Result: C3 45.52, C4 51.56 (Acc@0.5, 5,657 rows; 297 and 147 rows raised an error). Neither Table I value
reproduces. Measured C3 is below C2 (49.41), as recorded for Qwen in E7.
Committed: 54b93c9, tag e39-final; results/e39/e39_results.json, scripts/e39_analyze.py; records archived to
results/e18_e7/records/e7_modern_d34_c{3,4}_yi_refcoco_records.jsonl and results/e39/records/.
Consequence: camera-ready change CR-6 replaces 49.73 and 49.83 with 45.52 and 51.56; the dissertation and
Paper 2 carry the measured values.

## 2026-12-13 - A2: Table I interval output committed

Paper 1 Table I reports RefCOCO+ testA, 2021-22 stack, DeepSeek-Coder-V2-Lite C5 minus the corrected B0 as
-1.89 [-3.01, -0.75]; the output had never been committed (Open_Items A2), because scripts/e18_e7_compare.py
stops at its P1 control when the archived pre-fix run does not reproduce.
scripts/a2_table1_interval.py recomputes it with the functions of scripts/e18_e7_compare.py (paired per-row
Acc@0.5 difference, ref_id cluster bootstrap, 10,000 draws, seed 4) from
results/e18_e7/records/e7_legacy_d34_c5_ds_refcocop_records.jsonl and results/phase2a_e14/e14_legacy_refcocop_test.jsonl.
Control passed: 5,726 rows, queries and ground-truth boxes equal on every row, C5 47.05 and B0 48.93 as in Table I.
Result: -1.886 (-3.014, -0.753), which rounds to the published -1.89 [-3.01, -0.75]. No change to the paper.
Output: results/e18_e7/legacy_c5_ds_refcocop_compare.json.
## 2026-12-13/14 - SAM 3.1 video smoke test and positive control (Phase 4, F2)

Setup: scripts/checks/sam31_smoke.py and scripts/checks/run_sam31_smoke.sh (14.0.4 template, GPU assertion,
sam3v environment, offline); sam3 at e5c4f02; checkpoint facebook/sam3.1 as verified by job 34841.
Pass rule fixed before the first run: session starts, prompt accepted, one output per frame, frame count equal
to the input. Technical check only; no accuracy is measured.
Problems found and fixed:
- Job 34849: TypeError at start_session. sam3 e5c4f02 Sam3BasePredictor.start_session passes offload_state_to_cpu
  to the SAM 3.1 multiplex init_state, which does not accept it; no upstream fix. Worked around in our script by
  filtering init_state arguments at run time and recording what is dropped (21bb947); the package is not edited.
  Deviation to register with Phase 4.
- Job 34853: cv2 missing. Installed opencv-python-headless 4.10.0.84, scipy 1.15.3, scikit-image 0.25.2 into sam3v
  with numpy held at 1.26.4 (sam3 requires numpy < 2; an unpinned OpenCV install had raised it to 2.5.5 and was
  reverted). pip check clean; lock file regenerated.
- Jobs 34854 (16 shards) and 34856 (18 shards): cancelled by root about 30 s into propagation. Cause: per-job GPU
  memory limit of shards x 1,019 MiB (/etc/slurm/gpu_shard_prolog.sh.old; the live prolog is on the compute nodes).
- Job 34861 was meant as the positive control but re-ran the MEVA clip: the control patch (d07f00d) had stopped on
  a stale anchor. Corrected in 26dd4a7 and confirmed by grep before resubmission.
Results:
- Job 34857, MEVA 2018-03-08_10_1_4, prompt "person": 300 of 300 frames, inference 18.8 s, PyTorch peak 22.97 GB;
  0 objects on every frame.
- Job 34862, positive control, sam3 assets/videos/0001 (270 frames), prompt "person": 270 of 270 frames, 4 objects
  on each of the first 10 frames, at most 7; nvidia-smi peak 27,716 MiB. Passed.
Conclusion: the SAM 3.1 pipeline works on this cluster. Whether the MEVA clip has no person or SAM 3.1 misses
small surveillance figures is not established; a person-presence check goes into the Phase 4 registration before
any SurveillanceVQA accuracy is read. Phase 4 video jobs use 34 shards with GPU memory logged.
Committed: results/checks/sam31_smoke_meva.json, sam31_smoke_control.json, results/checks/gpumem/.
## 2026-12-14 - E40 and E41 registered; amendments 1 to 3; smokes; chain watcher

Registered: E40 (SAM 3 to SAM 3.1 bridging control, two links) and E41 (person-presence recall of SAM 3.1 on MEVA),
with deviations D47 to D50; c9f9e9c, tag e40-e41-registered; counter D51. A first commit, 2d27dc0, carried only the
counter change because the nano edits had not been saved; its tag was removed and re-set on c9f9e9c, and a dated note
was added under D50.
Amendment 1 (1bc679e): clarification of "its questions" for SurveillanceVQA, the COCO forms file, the "orange"
limitation; samples committed with SHA-256 (link 2: 50 NExT-GQA videos, 50 MEVA clips; E41: 297 of 412 person-positive).
Amendment 2 (7030e28): correction of my registration text; link 1 uses the E14 corrected-B0 definition (top detection,
no threshold) on both sides, not 0.3.
Amendment 3 (c38f9a5): the link-1 smoke (job 34872) stopped at its checkpoint-load control (missing 0, unexpected 22,
all backbone.vision_backbone.sam2_convs). That module is built only with instance interactivity, which is off
(sam3 necks.py 98-101, 114-124; model_builder.py 116); the control is narrowed to exactly those 22 keys. No row had run.
Video smokes passed: SAM 3 (job 34877) and SAM 3.1 (job 34879), 3 records each, 0 errors, one output per frame, same
output keys, boxes normalised xywh; D48 drops offload_state_to_cpu for SAM 3.1 and nothing for SAM 3. nvidia-smi peaks
31,230 MiB (SAM 3) and 40,018 MiB (SAM 3.1, near the 40-shard limit of about 40,760 MiB), so SAM 3.1 full runs use
60 shards.
Jobs: link 2 SAM 3 full running as job 34880 (40 shards). Chain watcher (tmux e40chain, configs/e40_chain3.txt,
scripts/watch_chain.sh) submits one job at a time within the account's 2-job limit, which counts pending jobs and
the other user's jobs; full runs only after their smoke passes; it never cancels a job.
## 2026-12-15 - E40/E41 amendment 4 and the E40 link 1 result

Overnight: link 2 SAM 3 (job 34880, 40 shards), link 2 SAM 3.1 (34882, 60) and E41 (34887, 60) were cancelled by the
cluster at its per-job GPU memory limit (peaks 61,250, 60,910 and 61,012 MiB) after 3, 19 and 34 records; memory
accumulated across videos in one process. The link-1 smoke (34881) passed its load control but every row failed with
a BFloat16/Float dtype mismatch.
Amendment 4 (6852040): link 1 under TF32 and bfloat16 autocast, as the sam3 image notebooks; one video per process,
per-record peak memory, SAM 3 tracking state on CPU, video jobs at 72 shards. The SAM 3.1 and E41 records written so far
are kept; the 3 SAM 3 records and the failed link-1 smoke are kept under new names and not used. Chain v4 started.
Link 1 smoke (34908): 20 of 20 rows, 0 errors, peak 5.52 GB. Link 1 full (34909): 5,657 rows, 0 errors, 11 min.
Link 1 result (scripts/e40_link1_analyze.py; control passed, archived corrected B0 69.70): Acc@0.5 sam3 package 69.17,
Transformers wrapper 69.70, difference -0.53, 95% (-0.97, -0.09), 90% (-0.90, -0.16). Equivalent by TOST within the
registered 1-point margin. The 95% interval excludes zero: a small difference, reported with the equivalence claim.
Top-1 boxes agree (IoU >= 0.9) on 93.94% of rows. Output results/e40/link1_results.json.
## 2026-12-16 - E40/E41: GPU memory, amendments 5 to 8

Chain v4 (jobs 34910, 34916, 34919) was cancelled by the cluster at the 72-shard GPU limit after 66, 64 and 66 records. Memory grew with video length inside a single video; MEVA clips run up to 9,007 frames (my earlier statement that they are about 300 frames was wrong; that was the smoke clip).

Amendment 5 (evict_cached_frame_outputs) left the outputs exactly unchanged (seven pairs, 0 frames differing) but bounded memory only marginally (SAM 3, same videos: 31.13 to 30.14, 11.63 to 11.52, 13.24 to 12.77 GB). My diagnosis that the frame-output cache was the main cause was incomplete.

Measured drivers from the 143 no-evict records with a peak: SAM 3 peak follows frames (5.75 + 12.14 x thousand frames + 2.42 x thousand object-frames GB, R2 0.972); E41 SAM 3.1 follows object-frames (r 0.849), not frames (r 0.141). SAM 3.1 tracks at most 16 objects (max_num_objects=16); E41 clip-level presence is unaffected, per-frame counts are capped. RAM: job 34916 MaxRSS 114.7 GB with a 64 GB request.

Amendment 6 (offload_output_to_cpu_for_eval) had no effect on SAM 3.1 and failed on SAM 3 (KeyError 'maskmem_features'); withdrawn.

A CUDA allocation history (job 34928, diagnostic) attributed the growth: SAM 3.1 per-frame mask outputs, memory-encoder features and state copies on object removal, all held on the GPU because every tracker state is created with offload_state_to_cpu=False; SAM 3 holds the whole decoded video on the GPU from session start (12.19 MB per frame, 19.94 GB for 1,635 frames, exact), whatever offload_video_to_cpu says.

Amendment 7 added tracker state on CPU, a per-frame memory guard (limit read from the cluster's limit file, 6 GiB margin; a video that would exceed it stops with a MEM_GUARD record and the job continues) and a SAM 3 frame pre-check. Its control (34932): SAM 3 exact on four pairs with lower peaks (56.20 to 38.26 GB at 2,643 frames); SAM 3.1 with CPU tracker state fails with a device-mismatch error (library limitation). The cluster limit is 1,024 MiB per shard, not 1,019 as in the older prolog copy.

Amendment 8: SAM 3 runs with tracker state on CPU; SAM 3.1 with eviction and the guard (exact per the amendment-5 control). Guard-stopped clips are excluded and listed, per the rule fixed in amendment 7; if a SAM 3.1 CPU-state setting later passes the identity control, all guard-stopped SAM 3.1 clips are rerun before any measure is computed.

Errors of mine caught before any record was affected: an undefined $PY and a missing --gres line in a job script (job 34924, no record written); a rename glob that also caught an archived file (restored); two patch drafts with wrong indentation or line counts (caught on a test copy). Records of link 2 and E41 had never been committed; archived in daeb3d1.

Running: 34942 link 2 SAM 3 (40 shards); 34943 link 2 SAM 3.1 (70 shards, pending). E41 follows.
## 2026-12-18 - Removed model Yi-Coder-9B-Chat from hf_cache
Size freed: 17 GB. Reason: roadmap Section 15.4 (delete after Phase 1 and E7 are archived); its last use, A1/E39 (Yi C3 and C4 on the 2026 stack), is archived under tag e39-final and pushed (9da38ab). Re-download ID: 01-ai/Yi-Coder-9B-Chat (login node only).
The freed space is used at once for the UCF-Crime source videos needed by the SurveillanceVQA-589K test split (1,294 sources, all present in the official archive; 90.8 GB compressed, 31.58 GB for sources with abnormal clips), fetched member by member with range requests and verified by size and CRC-32 (scripts/dataprep/ucf_fetch_members.py, manifests/ucf_fetch_manifest.csv); test clips are to be cut from each batch and the sources removed before the next batch.
## 2026-12-18 — UCF test clips: range-fetch and cut pipeline; D51; amendment 9 registered (job 35008 pending)

UCF-Crime sources for the SurveillanceVQA-589K UCF test split are fetched as individual members of the remote
UCF archive by HTTP range requests (scripts/dataprep/ucf_zip_index.py, ucf_fetch_members.py, commits c2b107f and
78972c5), each member checked against its central-directory size and CRC-32, and cut into clips by
scripts/dataprep/svqa_cut_ucf.py with the MEVA v2 method (no input seek, split and trim, libx264 veryfast CRF 23).
A source is removed only when every one of its clips passes the frame check.

| item | value |
|---|---:|
| archive size (bytes) | 102,957,372,377 |
| archive members | 1,981 |
| test sources needed / found | 1,294 / 1,294 |
| test clips (normal / abnormal) | 4,076 / 633 |
| duplicate member stems (all byte-identical) | 50 |
| ffmpeg used (env media) | libavformat 63.16.100, libavcodec 63.24.100, same as the MEVA clip encoder tags |

Two final clips failed the old frame check (Arrest004_x264_12, 930 against 936; Arrest017_x264_8, 3,432 against
3,435). Counting decoded frames showed both clips complete: the container durations (120.318 s, 114.566 s)
exceed the decoded video (3,603 frames = 120.1 s; 3,432 frames = 114.4 s). The check now uses decoded frames;
registered as D51 (commit 5c5bf77). The same inspection found that the old --watch loop re-cut retained sources
every poll, adding 24 duplicate rows for 8 clips; fixed in the same patch, rows kept, last row per clip_id
authoritative. The cutter was restarted at 10:48 on the patched file; both clips then passed (930/930,
3,432/3,432) without re-cutting and both sources were removed.

Expected: clip size small at 320x240. Measured on the first 208 clips: 0.015 MB per second of footage, about
1.2 GB projected for all test clips; the 90.8 GB of sources are on disk only transiently.

E41 amendment 9 (device-aware module helpers for SAM 3.1 tracker state on CPU) was registered at commit 9da38ab,
tag e40-e41-amendment9; its identity control is job 35008, pending at the time of writing. Yi-Coder-9B-Chat
weights (17 GB) were removed per roadmap Section 15.4 after that push.
## 2026-12-18 — MSAD for the SurveillanceVQA test split (D52, D53); E41 amendment 9 control passed; E41 records archived

MSAD access was approved on the gated Hugging Face release (Liyun1009/MSAD, revision 3a314ef). The cluster's
shared Hugging Face token belongs to another user and was not changed; my own token was given per session
through HF_TOKEN.

SurveillanceVQA numbers MSAD videos globally (anomaly 1-240, normal testing 241-360, normal training 361-720)
and publishes neither the videos nor a key-to-file list. The MSAD release (README, xlsx, csv, I3D split lists),
the MSAD GitHub and project page, the VALU repository and the SurveillanceVQA README and code were searched:
none gives the global numbering. Within each class or scenario, keys were paired with release files in
lexicographic order of file name (D52, provisional, c42d624), chosen by checks run before any video was
downloaded:

| check | lexicographic | numeric |
|---|---:|---:|
| groups with no segment beyond the video (of 29) | 17 | 0 |
| anomaly videos with scenario keyword in captions (of 240) | 182 | 127 |
| mean tIoU, non-normal segments vs release anomaly interval (240 videos) | 0.512 | 0.258 |
| classes where tIoU is higher (of 11) | 11 | 0 |
| paper's own example, Shooting_169 (street scene) | Shooting_15, road | Shooting_7, office |

The decision rule for the tIoU check was fixed before it was run. Its first run returned 0.000 everywhere
because my script looked for the word "abnormal", while normal segments are labelled "normal"; corrected and
tested on a mock first. The released category data match the paper's Table 1 in segments (1,783), abnormal
(366) and normal (1,417) segments; the paper's "201 videos" does not match the 720 captioned keys.

| item | value |
|---|---:|
| keys mapped | 720 of 720 |
| test sources downloaded, size and SHA-256 verified | 269 of 269 (3.34 GB) |
| test clips cut | 358 |
| clips ok | 356 |
| clips across a 1 s source timestamp gap (D53, ba36b96) | 2 |

A content check of the mapping with Qwen3-VL-8B on the cluster was registered before running (D52 follow-up,
e06041f; 263 keys where the orders differ, random-file control). The 147 files of the numeric order were also
downloaded and verified for it. The email to the SurveillanceVQA authors is held until its verdict.

E41 amendment 9 control (job 35008) passed: all SAM 3.1 control pairs exact (box and probability difference
0.0), and the longest E41 clip ran 9,007 of 9,007 frames (GPU peak 35.11 GB, RSS 389 GB, 3.3 h). Index 70
reproduced the same library error and is excluded as a library failure. The 16 guard-stopped clips are being
rerun (job 35026). The E41 records (412 videos) had not been committed after the run finished; archived at
0b7492a; control outputs at cf67d05.
## 2026-12-18 16:25 — MSAD content check confirms the lexicographic mapping (D52)

The content check registered before the run (e06041f) was executed as job 35028 (Qwen3-VL-8B-Instruct, 8 frames per clip, 263 keys where the two orders differ, 83 of them anomaly). Verdict: LEXICOGRAPHIC_CONFIRMED. The lexicographic file was preferred over the numeric file in 262 of 263 keys and in all 83 anomaly keys, and over a random file in every key. The numeric order beat the random file in 177 of 263 keys overall but not on anomaly keys (45 of 83), which suggests that it often lands on a video of the right class or scenario but not the right video. D52 is no longer provisional; the result block is in docs/deviations.md (2de640b) and the summary in results/msad/msad_content_check_summary.json. The email to the SurveillanceVQA authors is not needed.

The dry run disagreed with the job (maximum score difference 24.7, verdict INVALID_CONTROL). Reading the script showed that dry mode loads no model and draws Gaussian placeholder scores, so the disagreement is expected and the dry verdict acts as a negative control. Both runs used the same keys and the same random files. The GPU run was executed once, so score repeatability is not tested; the margin of the verdict makes a repeat low priority. The script's torch peak-memory line printed 0.0 GB; the gpumem logger shows 18,244 MiB.

Correction: NWPU meta files were first written inside the repository (spec-guard/data/nwpu); they were moved to Dessertation/data/nwpu, where all datasets live, before any archive was downloaded. NWPU is one 7z archive in 106 volumes with an MD5 list; Google Drive currently refuses the download for quota reasons, and an hourly retry runs in tmux.

E41 rerun job 35026 started with the expected setup lines (device helpers patched, tracker state on CPU, memory guard 49,152 MiB with 6,144 MiB margin).
## 2026-12-18 16:45 — SurveillanceVQA judge protocol found; D54 registered; smoke test submitted

Correction: I had concluded that the SurveillanceVQA scoring code was not published. It is: the Hugging Face dataset (revision 8f8445fc) holds github/10_get_score with one script per dimension (CI, DO, CU, TU); we had downloaded only folders 4, 6 and 7. The four files were fetched without a token and their Git blob ids match the revision. They use glm-4-flash at temperature 0.0, a 0 to 5 rubric per dimension close to VideoGPT+ vcgbench_diverse, one shared user prompt asking for the integer only, int() parsing, and they stop the run on any score outside 0 to 5. The published DO script is truncated inside parse_args at line 200, so it cannot run as published; its scoring function is complete.

D54 (34c29f9) registers the only deviation: an offline judge model in place of the GLM-4-Flash API (Gemma-4-12B-it primary, Qwen3.5-4B second). Prompts are parsed verbatim with ast; decoding is greedy; parsing follows the published rule, but a failed parse is recorded instead of stopping the run. A smoke test with a fixed pass rule (identity and mismatch predictions, 160 calls) checks only the pipeline and produces no accuracy number. The dry run on the login node rendered the prompts correctly with thinking disabled. Job 35034 submitted. The "torch peak GB 0.0" line in job 35028 came from running the memory query in a new Python process; it is removed from the new job script.
## 2026-12-18 17:20 — D54 judge smoke test passed; E41 analysis updated for amendment 9

Judge smoke test (job 35034, Qwen3.5-4B, published SVQA prompts, greedy) passed the rule registered in D54: no parse failures in 160 calls, and in every dimension the identical answer received 5 and the unrelated answer 0 on all 20 items. This shows that prompt extraction, chat template, disabled thinking and the published parsing work end to end. It does not show how the judge scores partly correct answers; that is the purpose of the planned manual agreement check of about 200 items, and no judge score is reported before it. The summary (statistics only) is committed in c29626e.

The E41 analysis script now applies amendment 9 (5da8b71) before any E41 measure: the 16 rerun records replace the guard records, and the index-70 clip is excluded because its reproduction gave exactly the same error. Two tests were run without computing any measure: with the incomplete rerun file the script stops; with a temporary complete rerun file the control passes with 395 clips analysed. The MSAD repeatability run was submitted automatically by the watcher as job 35035.
## 2026-12-18 17:45 — Model-weight cleanup (roadmap 15.4)

To make room for the D54 primary judge, model weights were removed after checks; no code, results or data were deleted. Qwen2.5-Coder-7B-Instruct (15 GB) was removed from hf_cache before Paper 1 acceptance, by his decision; its results are archived and the exact revision c03e6d3 is recorded for re-download (9e318a0). Six weights from his earlier work (ViperGPT reproduction, official ViperGPT code, VisProg, the basic LLM-VQA implementation) were removed from ~/.cache/huggingface, about 50 GB, with revisions recorded (a7f339e). Ownership was established by searching model names in his folders and in every other folder under hpc-prog, and by blob access times (last read July to early August 2026, /home mounted relatime); no process had any of the files open. Two models named in a repository in another user's folder were kept although never read since that repository was cloned; they wait for that user's agreement. Quota went from 484 to 421 GB of 500.

