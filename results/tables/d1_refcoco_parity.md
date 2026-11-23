# D1 RefCOCO mode: parity and latency (generated from results/deploy/d1_bench_refcoco.json)

Code version d0b0ab7. 50 RefCOCO testB rows, seed 4, against the archived E24 C5 DeepSeek cell and E14 corrected B0.

| Check | Rows agreeing |
|---|---|
| Archived program executed by the demo returns the archived box (1 px) | 50 of 50 |
| Detector-only answer equals archived B0 (1 px) | 50 of 50 |
| Regenerated program text identical to the archived one (reported, D28) | 38 of 50 |
| Spec-Guard decision of the live run equals the archived decision (reported) | 47 of 50 |

End-to-end ms (mean / median): 7052 / 4637. Peak GPU MiB: 54255.

| Stage | ms mean / median |
|---|---|
| detector only | 282 / 282 |
| execution | 376 / 280 |
| program | 3840 / 2121 |
| test execution | 328 / 277 |
| test generation | 2226 / 1674 |
