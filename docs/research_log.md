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
