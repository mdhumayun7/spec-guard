# E27: robustness to phrasing on OpenRef ordinals

## F1 by variant

| System | P0 | P1 | P2 | P3 | P4 | Paraphrase mean |
|---|---|---|---|---|---|---|
| C5-G Qwen | 71.88 | 66.15 | 46.88 | 44.79 | 58.85 | 54.17 |
| C5-G DeepSeek | 43.47 | 38.54 | 38.72 | 42.71 | 46.88 | 41.71 |
| S1 Qwen3-VL-8B | 26.04 | 45.83 | 45.83 | 29.17 | 46.88 | 41.93 |
| S3 rule | 75.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| S3-N normaliser + rule | 75.00 | 75.00 | 74.48 | 74.48 | 72.40 | 74.09 |

## One-clause and two-clause

| System | One-clause P0 | One-clause paraphrase | Two-clause P0 | Two-clause paraphrase |
|---|---|---|---|---|
| C5-G Qwen | 78.05 | 78.05 | 70.20 | 47.68 |
| C5-G DeepSeek | 65.85 | 56.10 | 37.39 | 37.80 |
| S1 Qwen3-VL-8B | 43.90 | 70.12 | 21.19 | 34.27 |
| S3 rule | 78.05 | 0.00 | 74.17 | 0.00 |
| S3-N normaliser + rule | 78.05 | 78.05 | 74.17 | 73.01 |

## Hypotheses and comparisons

| ID | Statement | Statistic | Verdict |
|---|---|---|---|
| H1 | C5-G Qwen minus S3, paraphrase, lower bound above zero | +54.17 (+48.70, +59.64) | holds |
| H2 | C5-G Qwen paraphrase minus P0 not below -10 | -17.71 (-23.18, -12.37) | does not hold |
| H3 | C5-G Qwen minus S1, paraphrase, lower bound above zero | +12.24 (+5.73, +18.75) | holds |
| H4 | S3 paraphrase minus P0, upper bound below zero | -75.00 (-81.25, -68.75) | holds |
| H5 | C5-G DeepSeek minus S3, paraphrase, lower bound above zero | +41.71 (+35.72, +48.09) | holds |
| - | C5-G Qwen minus S3-N, paraphrase (no direction predicted) | -19.92 (-24.22, -15.76) | reported |
| - | C5-G Qwen minus S3-N, two-clause paraphrase | -25.33 (-30.46, -20.53) | reported |
| - | S3-N paraphrase minus P0 (no direction predicted) | -0.91 (-2.47, +0.26) | reported |
| - | S1 paraphrase minus P0 (descriptive) | +15.89 (+9.77, +22.14) | reported |

OpenRef test ordinal expressions read by the E17 parser (n = 192 samples, 960 rows); P0 is the template, P1 to P4 are deterministic paraphrases (scripts/e27_paraphrase.py). Per-sample F1 at IoU 0.5; paraphrase F1 is the mean over P1 to P4 of each sample; paired bootstrap over samples, 10,000 draws, seed 4. Registered under e27-registered, amendment 1 before e27-frozen, run once. S3-N status counts: see e27_results.json. Source: results/e27/e27_results.json.
