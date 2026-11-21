# E28: decidable router (OpenRef test)

## F1

| System | Ordinal (template) | Ordinal (paraphrase) | Multi-target | Single-target | All template rows |
|---|---|---|---|---|---|
| Router | 74.87 | 74.61 | 58.30 | 69.11 | 63.45 |
| Router as registered | 75.38 | 74.74 | 34.16 | 60.83 | 46.92 |
| C5-G Qwen | 71.28 | 54.17 | 58.40 | 69.11 | 63.10 |
| S1 Qwen3-VL-8B | 26.67 | 41.93 | 38.22 | 74.49 | 47.73 |
| S3 rule | 73.85 | 0.00 (E27) | - | - | - |
| S3-N (E27) | - | 74.09 | - | - | - |

## Hypotheses and comparisons

| ID | Statement | Statistic | Verdict |
|---|---|---|---|
| H1 | Router minus C5-G, ordinal paraphrase | +20.44 (+16.41, +24.61) | holds |
| H2 | Router minus C5-G, multi; single (not below -1) | -0.10; +0.00 | holds |
| H3 | Router minus S1, ordinal template; paraphrase | +48.21 (+39.49, +56.41); +32.68 (+25.00, +40.23) | holds |
| H4 | Router minus S1, multi | +20.07 (+17.68, +22.48) | holds |
| H5 | Router minus S1, all 1,681 template rows | +15.72 (+13.48, +17.93) | holds |
| - | Router minus S3-N, ordinal paraphrase (no direction predicted) | +0.52 (-0.26, +1.82) | reported |
| - | Router minus S1, single (no direction predicted) | -5.38 (-9.48, -1.20) | reported |
| - | Router minus C5-G, ordinal template (no direction predicted) | +3.59 (-1.03, +8.21) | reported |
| - | As registered minus C5-G, ordinal paraphrase | +20.57 (+16.54, +24.87) | reported |
| - | As registered minus C5-G, multi | -24.24 (-26.30, -22.22) | reported |
| - | As registered minus C5-G, single | -8.28 (-11.12, -5.48) | reported |
| - | As registered minus S1, all template rows | -0.81 (-3.24, +1.63) | reported |

## Routing, latency and oracle bound

| Measure | Value |
|---|---|
| Route T, ordinal template | 192 of 195 |
| Route T, ordinal template, as registered | 195 of 195 |
| Route T, multi template | 2 of 983 |
| Route T, multi template, as registered | 562 of 983 |
| Route T, single template | 0 of 503 |
| Route T, single template, as registered | 263 of 503 |
| Route T, ordinal P1 | 186 of 192 |
| Route T, ordinal P2 | 192 of 192 |
| Route T, ordinal P3 | 192 of 192 |
| Route T, ordinal P4 | 188 of 192 |
| Latency per row, template exec (s) | 0.870 |
| Latency per row, C5-G exec, template rows (s) | 0.826 |
| Latency per row, S1, template rows (s) | 2.493 |
| Latency per row, C5-G generation, template rows (s) | 1.232 |
| Latency per row, normaliser per row (elapsed / rows, batch 8) (s) | 0.132 |
| Oracle upper bound (not an accuracy), all template rows | 65.12 |
| Oracle upper bound (not an accuracy), ordinal paraphrase | 75.91 |

OpenRef test (1,681 rows, template phrasing) and E27 paraphrases (192 ordinal samples x P1 to P4). Router: route T (normaliser line read by the E17 parser and stated in the expression, E28 amendment 1) answered by a template program with live SAM 3; otherwise the frozen C5-G Qwen program. Per-sample F1 at IoU 0.5; paired bootstrap over samples, 10,000 draws, seed 4. Latencies are means of archived per-row timings from different jobs on a shared GPU; descriptive. Source: results/e28/e28_results.json.
