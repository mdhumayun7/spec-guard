# A4 (post hoc): spatial and non-spatial subsets, 2026 stack after D34

## RefCOCO testA (spatial n = 3014, non-spatial n = 2643)

| System | Spatial | Non-spatial |
|---|---|---|
| B0 | 69.34 | 70.11 |
| Qwen3-VL-8B | 92.97 | 93.87 |
| C2 Qwen2.5-Coder-7B | 43.17 | 41.7 |
| C5 Qwen2.5-Coder-7B | 48.61 | 58.15 |
| C5 Qwen2.5-Coder-7B + whole-image rule | 56.3 | 67.42 |
| C2 DeepSeek-Coder-V2-Lite | 39.32 | 36.97 |
| C5 DeepSeek-Coder-V2-Lite | 50.86 | 59.67 |
| C5 DeepSeek-Coder-V2-Lite + whole-image rule | 59.52 | 71.74 |

| C5 - B0 [95% CI] | Spatial | Non-spatial |
|---|---|---|
| Qwen2.5-Coder-7B | -20.74 [-22.97, -18.52] | -11.96 [-13.76, -10.16] |
| DeepSeek-Coder-V2-Lite | -18.48 [-20.74, -16.26] | -10.44 [-12.48, -8.39] |

## RefCOCO+ testA (spatial n = 594, non-spatial n = 5132)

| System | Spatial | Non-spatial |
|---|---|---|
| B0 | 36.36 | 60.89 |
| Qwen3-VL-8B | 82.66 | 91.15 |
| C2 Qwen2.5-Coder-7B | 11.28 | 32.33 |
| C5 Qwen2.5-Coder-7B | 22.56 | 50.16 |
| C5 Qwen2.5-Coder-7B + whole-image rule | 31.48 | 59.14 |
| C2 DeepSeek-Coder-V2-Lite | 21.89 | 31.74 |
| C5 DeepSeek-Coder-V2-Lite | 27.27 | 52.1 |
| C5 DeepSeek-Coder-V2-Lite + whole-image rule | 35.52 | 63.19 |

| C5 - B0 [95% CI] | Spatial | Non-spatial |
|---|---|---|
| Qwen2.5-Coder-7B | -13.80 [-18.48, -9.20] | -10.74 [-12.08, -9.39] |
| DeepSeek-Coder-V2-Lite | -9.09 [-13.68, -4.67] | -8.79 [-10.27, -7.29] |

## RefCOCOg test (spatial n = 3453, non-spatial n = 6149)

| System | Spatial | Non-spatial |
|---|---|---|
| B0 | 62.93 | 75.72 |
| Qwen3-VL-8B | 86.5 | 90.0 |
| C2 Qwen2.5-Coder-7B | 31.74 | 30.79 |
| C5 Qwen2.5-Coder-7B | 40.63 | 53.2 |
| C5 Qwen2.5-Coder-7B + whole-image rule | 51.87 | 66.64 |
| C2 DeepSeek-Coder-V2-Lite | 34.03 | 37.11 |
| C5 DeepSeek-Coder-V2-Lite | 49.17 | 59.96 |
| C5 DeepSeek-Coder-V2-Lite + whole-image rule | 56.59 | 71.2 |

| C5 - B0 [95% CI] | Spatial | Non-spatial |
|---|---|---|
| Qwen2.5-Coder-7B | -22.30 [-24.34, -20.22] | -22.52 [-23.88, -21.18] |
| DeepSeek-Coder-V2-Lite | -13.76 [-15.71, -11.76] | -15.76 [-17.02, -14.49] |
