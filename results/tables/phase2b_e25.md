# E25: a grouping primitive for ordinal composition (OpenRef test)

## F1 and paired differences

| Measure | n | Qwen2.5-Coder-7B | DeepSeek-Coder-V2-Lite (stripped) |
|---|---|---|---|
| Ordinal F1, C5-G | 195 | 71.28 (C5-O 19.49) | 45.18 (C5-O 18.46) |
| Two-clause ordinal F1, C5-G | 151 | 69.54 (C5-O 4.64) | 38.48 (C5-O 6.62) |
| One-clause ordinal F1, C5-G | 41 | 78.05 (C5-O 75.61) | 70.73 (C5-O 60.98) |
| Multi-target F1, C5-G | 983 | 58.40 (C5-O 59.40) | 60.37 (C5-O 61.45) |
| Single-target F1, C5-G | 503 | 69.11 (C5-O 66.91) | 66.24 (C5-O 68.68) |
| Two-clause, C5-G minus C5-O | 151 | +64.90 (+56.95, +72.85) | +31.85 (+23.85, +40.02) |
| Ordinal, C5-G minus C5-O | 195 | +51.79 (+44.10, +59.49) | +26.72 (+19.84, +33.73) |
| Ordinal, C5-G minus S1 (Qwen3-VL-8B) | 195 | +44.62 (+35.90, +53.33) | +18.51 (+10.23, +26.81) |
| Ordinal, C5-G minus S3 (rule) | 195 | -2.56 (-7.18, +2.05) | -28.67 (-35.03, -22.48) |
| Multi-target, C5-G minus C5-O | 983 | -1.01 (-2.20, +0.16) | -1.08 (-2.56, +0.34) |
| Single-target, C5-G minus C5-O | 503 | +2.19 (+0.91, +3.57) | -2.43 (-3.61, -1.40) |
| Share of the C5-O to S3 ordinal gap closed | - | 0.95 | 0.48 |
| Execution errors | 1681 | 46 | 53 |

## Registered hypotheses

| ID | Registered statement | Statistic | Verdict |
|---|---|---|---|
| H1 | Qwen two-clause F1, C5-G minus C5-O, lower bound above zero | +64.90 (+56.95, +72.85) | holds |
| H2 | Qwen two-clause F1 of C5-G above 20 | 69.54 | holds |
| H3 | Qwen ordinal F1, C5-G minus S1, lower bound above zero | +44.62 (+35.90, +53.33) | holds |
| H4 | Qwen multi and single F1, C5-G minus C5-O, not below -2 | -1.01; +2.19 | holds |
| H5 | Qwen ordinal F1 of C5-G below S3 (expected) | -2.56 (-7.18, +2.05) | does not hold |
| H6 | H1 for DeepSeek (strip rule) | +31.85 (+23.85, +40.02) | holds |

## Two-clause F1 by grid regularity and template type (D39, post hoc)

| Stratum (two-clause) | n | C5-G Qwen | C5-G DeepSeek | C5-O Qwen | S3 rule | S1 Qwen3-VL-8B |
|---|---|---|---|---|---|---|
| All | 151 | 69.54 | 38.48 | 4.64 | 74.17 | 21.85 |
| Regular grid | 104 | 89.42 | 47.17 | 3.85 | 92.31 | 25.00 |
| Irregular grid | 25 | 36.00 | 30.52 | 8.00 | 48.00 | 16.00 |
| Undefined | 22 | 13.64 | 6.41 | 4.55 | 18.18 | 13.64 |
| Column templates | 123 | 77.24 | 40.26 | 3.25 | 82.93 | 19.51 |
| Row templates | 28 | 35.71 | 30.65 | 10.71 | 35.71 | 32.14 |
| Column, irregular | 15 | 26.67 | 22.72 | 6.67 | 46.67 | 13.33 |

OpenRef test, E17 manifest; per-sample F1 at IoU 0.5; paired bootstrap over samples, 10,000 draws, seed 4; tau 0.40, primitives grouping, modern stack after D34; registered under tag e25-registered, run once under e25-frozen. C5-O, S1 and S3 are the archived E19 and E17 runs on the same samples. Table 3 is post hoc and descriptive (D39). Sources: results/e25/e25_results.json, results/e25/d39_stratification.json.
