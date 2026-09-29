PHASE 1 STATE - 2026-09-29 night (single greedy run, RefCOCO full testA n=5657 unless stated)

DONE and archived (results/phase1_*): B0 53.40 | b0attr 32.08 | b0clip 32.23 (b0attr-b0clip -0.14, CI -0.87..0.58) |
Q7 C1 0.00 | Q7 C2 38.66 | DS C4 44.14 | DS C5 49.96 | DS C2 30.65 (D19-confounded).
RefCOCO+ done: B0 49.00, b0attr 30.58 only. Paired stats with ref_id cluster CI: eval/paired_stats.py --cluster.
Stats done: Q7 C1-C2 +38.66; B0-DS C5 3.45 for B0; DS C4-C5 +5.82; DS C4-C2 -13.49.

RUNNING: 31673 Q7 C5 exec (50 sh, node1, gpumem log), 31656 DS C1 regeneration (50 sh, node2).
TODO RefCOCO: Q7 C5 archive+stats; Q7 C4 exec (programs 090823...); DS C1 archive programs + exec.
TODO other: RefCOCO+ 8-cell exec (configs/exec_cells_refcocop.txt, programs ready for Q7/DS; use run_eval.sh one cell per job, 50 sh);
b0clip RefCOCO+; Yi-Coder C4 RefCOCO+ generation + bare-noun stat (Qwen C4 96.3%, C5 57.2%; DS C4 85.9%, C5 35.6% one-word share);
D19: 320 vs 512 tokens: DS RefCOCO+ C1 5718/5726 programs >=315 tokens (parses 8), DS C2 513/564 at limit; control with max_new_tokens=512 not run, needs run-before prediction;
D19 measured block in docs/deviations.md (next deviation D23); literature_watch (5 papers, verify by search), docs/licences.md; testB/RefCOCOg decision; Prof. Zaveri Section 20 questions (submission date first);
admin mail (cancellations 31506, 31509, 31639, 31643, 31657: monitor mechanism known, ask if limit can be raised); hf_cache cleanup last (Sankarshan confirms); phase handover (Section 17.5).

INFRA RULES: kill = /opt/gpu_shard_monitor.sh, limit 1019 MiB x shards, 30 s grace. shards >= 1.15 x peak/1019. DS C2 peak 35968 MiB. Job limit 2 per user.
Never rename/move outputs/runs while a job runs. Guarded sbatch pattern with check_programs.py. run_eval.sh has gpumem logger; run_exec_batch.sh does not (add after jobs end).
Log entries: short python append only, then tail + grep for stray lines. Archive after every run, then commit and push.
