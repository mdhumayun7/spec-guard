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
