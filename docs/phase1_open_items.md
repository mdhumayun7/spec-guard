PHASE 1 STATE - 2026-10-01

DONE and archived (results/phase1_*): RefCOCO and RefCOCO+ testA full, 16 generator cells (Qwen-7B, DeepSeek-V2-Lite; C1, C2, C4, C5), B0, b0attr, b0clip.
Paired stats with ref_id cluster CI in results/phase1_stats. B0 above C5 on both generators and both datasets (CI away from zero). b0attr approx b0clip on both datasets.
C1 = 0.00 for both generators (different causes: Qwen programs run but no box; DeepSeek output unusable, D19 not excluded).
D19: token counts logged; control with 512 tokens: 103 of 500 parse (partly), executed 0 of 500 correct (docs/research_log.md, docs/deviations.md).
Yi-Coder-9B C4 RefCOCO+ programs generated and archived (bare-noun one-word share 94.5 percent; Qwen 96.3, DeepSeek 85.9).
Cancellation mechanism: /opt/gpu_shard_monitor.sh, 1019 MiB per shard, 30 s grace; shards >= 1.15 x peak / 1019.

RUNNING: job 31759 Yi C4 RefCOCO+ execution (tag yi_refcocop_c4_testA_full, node1, 50 shards).
NEXT after it: archive 5726 lines, stats Yi C4 vs B0, Q7 C4, DS C4.

TODO: admin mail (send), Prof. Zaveri Section 20 questions (submission date first; testB and RefCOCOg decision, or deviation D23 to reduce scope),
literature_watch.md (5 papers, verify by search), docs/licences.md, hf_cache cleanup (Sankarshan confirms, Section 15.4), phase handover (Section 17.5).
