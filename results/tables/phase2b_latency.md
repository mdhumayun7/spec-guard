# Phase 2B latency and memory

| Component | Model or programs | Batch | Mean s | Median s | p90 s | Peak GB | Source (results/) |
|---|---|---|---|---|---|---|---|
| Program execution, legacy stack | C5-DeepSeek programs, RefCOCO testA | 1 | 0.52 | 0.45 | 0.66 | 5.2 | latency/latency_legacy.json (n = 100) |
| Program execution, modern stack | C5-DeepSeek programs, RefCOCO testA | 1 | 0.77 | 0.58 | 1.14 | 9.4 | latency/latency_modern.json (n = 100) |
| Code generation, C5-L prompt, OpenRef test | Qwen2.5-Coder-7B-Instruct | 8 | 1.48 | 1.22 | 2.51 | 19.1 | latency/codegen_latency_archived.json (n = 1681) |
| Code generation, C5-L prompt, OpenRef test | DeepSeek-Coder-V2-Lite-Instruct | 2 | 1.86 | 1.55 | 2.99 | 30.7 | latency/codegen_latency_archived.json (n = 1681) |
| Code generation, C5-O prompt, OpenRef test | Qwen2.5-Coder-7B-Instruct | 8 | 1.45 | 1.35 | 2.34 | 19.6 | latency/codegen_latency_archived.json (n = 1681) |
| Code generation, C5-O prompt, OpenRef test | DeepSeek-Coder-V2-Lite-Instruct | 2 | 1.70 | 1.33 | 2.94 | 30.9 | latency/codegen_latency_archived.json (n = 1681) |
| Code generation, single request | Qwen2.5-Coder-7B-Instruct | 1 | 1.41 | 1.36 | 1.38 | 14.8 | latency/codegen_b1/summary.json (n = 55) |
| Code generation, single request | DeepSeek-Coder-V2-Lite-Instruct | 1 | 2.08 | 1.98 | 2.65 | 30.0 | latency/codegen_b1/summary.json (n = 55) |
| Property-test generation (E22), RefCOCO val | DeepSeek-Coder-V2-Lite-Instruct | 2 | 0.95 | - | - | 29.6 | e22/tests_refcoco_val_meta.json (elapsed / n, n = 10,834) |
| Property-test generation (E22), RefCOCO+ val | DeepSeek-Coder-V2-Lite-Instruct | 2 | 1.31 | - | - | 29.6 | e22/tests_refcoco+_val_meta.json (elapsed / n, n = 10,758) |
| Qwen3-VL-8B end to end (E9), RefCOCO testA | Qwen3-VL-8B-Instruct | 1 | 1.09 | - | - | - | phase2a_qwen3vl/qwen3vl_refcoco_summary.json (job elapsed / n, includes loading) |
| Qwen3-VL-8B end to end (E9), RefCOCO+ testA | Qwen3-VL-8B-Instruct | 1 | 1.06 | - | - | - | phase2a_qwen3vl/qwen3vl_refcocop_summary.json (job elapsed / n, includes loading) |
| Qwen3-VL-8B end to end (E9), RefCOCOg test | Qwen3-VL-8B-Instruct | 1 | 1.18 | - | - | - | phase2a_qwen3vl/qwen3vl_refcocog_summary.json (job elapsed / n, includes loading) |

Seconds per item on one H100 NVL shard. Generation timings are amortized over the batch. Rows marked elapsed / n divide a job's elapsed time by its item count; for E22 the field covers the last run of the job. Different rows come from different datasets and a shared GPU, so sums across rows are estimates.
