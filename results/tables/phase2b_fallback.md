# Spec-Guard fire rates and accuracy, modern stack after D34 (%)

| Split | Prompt | Generator | Program only | G1 fires | G2 fires | G4 whole-image fires | With G1+G2 | With G4 whole-image | Corrected B0 |
|---|---|---|---|---|---|---|---|---|---|
| RefCOCO testA | C2 | DeepSeek-Coder-V2-Lite | 38.22 | 10.61 | 70.25 | 11.15 | 64.77 | 43.31 | 69.70 |
| RefCOCO testA | C2 | Qwen2.5-Coder-7B | 42.48 | 4.28 | 79.39 | 14.62 | 66.48 | 49.55 | 69.70 |
| RefCOCO testA | C2 | Yi-Coder-9B | 49.41 | 0.74 | 75.04 | 7.42 | 66.75 | 53.14 | 69.70 |
| RefCOCO testA | C3 | DeepSeek-Coder-V2-Lite | 47.16 | 0.23 | 77.11 | 15.80 | 67.00 | 54.43 | 69.70 |
| RefCOCO testA | C3 | Qwen2.5-Coder-7B | 41.97 | 0.16 | 79.81 | 23.07 | 64.98 | 54.22 | 69.70 |
| RefCOCO testA | C4 | DeepSeek-Coder-V2-Lite | 50.19 | 0.07 | 79.69 | 14.62 | 67.30 | 56.46 | 69.70 |
| RefCOCO testA | C4 | Qwen2.5-Coder-7B | 48.93 | 0.18 | 82.57 | 15.08 | 67.40 | 56.07 | 69.70 |
| RefCOCO testA | C5 | DeepSeek-Coder-V2-Lite | 54.98 | 0.00 | 62.58 | 20.58 | 65.18 | 65.23 | 69.70 |
| RefCOCO testA | C5 | Qwen2.5-Coder-7B | 53.07 | 0.11 | 67.72 | 17.98 | 66.48 | 61.50 | 69.70 |
| RefCOCO testA | C5 | Yi-Coder-9B | 52.98 | 1.79 | 65.30 | 17.98 | 66.11 | 62.14 | 69.70 |
| RefCOCO+ testA | C2 | DeepSeek-Coder-V2-Lite | 30.72 | 13.22 | 58.10 | 13.31 | 50.79 | 35.59 | 58.35 |
| RefCOCO+ testA | C2 | Qwen2.5-Coder-7B | 30.14 | 8.38 | 71.31 | 17.99 | 53.42 | 38.12 | 58.35 |
| RefCOCO+ testA | C3 | DeepSeek-Coder-V2-Lite | 38.95 | 0.38 | 66.56 | 17.38 | 54.42 | 46.25 | 58.35 |
| RefCOCO+ testA | C3 | Qwen2.5-Coder-7B | 30.60 | 0.56 | 71.74 | 31.38 | 51.50 | 46.18 | 58.35 |
| RefCOCO+ testA | C4 | DeepSeek-Coder-V2-Lite | 42.86 | 0.24 | 72.04 | 15.19 | 55.29 | 48.52 | 58.35 |
| RefCOCO+ testA | C4 | Qwen2.5-Coder-7B | 40.17 | 0.47 | 76.20 | 16.82 | 54.92 | 46.89 | 58.35 |
| RefCOCO+ testA | C5 | DeepSeek-Coder-V2-Lite | 49.53 | 0.00 | 35.21 | 25.69 | 51.97 | 60.32 | 58.35 |
| RefCOCO+ testA | C5 | Qwen2.5-Coder-7B | 47.29 | 0.28 | 46.94 | 22.34 | 52.85 | 56.27 | 58.35 |
| RefCOCOg test | C2 | DeepSeek-Coder-V2-Lite | 36.00 | 15.68 | 88.42 | 9.08 | 69.11 | 41.74 | 71.12 |
| RefCOCOg test | C2 | Qwen2.5-Coder-7B | 31.13 | 6.13 | 94.15 | 23.27 | 69.51 | 45.74 | 71.12 |
| RefCOCOg test | C4 | DeepSeek-Coder-V2-Lite | 50.64 | 1.59 | 94.63 | 12.89 | 70.26 | 58.38 | 71.12 |
| RefCOCOg test | C4 | Qwen2.5-Coder-7B | 41.52 | 1.33 | 95.18 | 25.48 | 69.91 | 57.02 | 71.12 |
| RefCOCOg test | C5 | DeepSeek-Coder-V2-Lite | 56.08 | 0.23 | 67.42 | 17.40 | 66.13 | 65.94 | 71.12 |
| RefCOCOg test | C5 | Qwen2.5-Coder-7B | 48.68 | 0.78 | 77.70 | 22.27 | 67.60 | 61.33 | 71.12 |

- Program only is the accuracy without any check (roadmap: report it so gains are not only fallback).
- A firing check routes the sample to the corrected B0 box. G1, G2: results/e18_specguard; G4: results/e20.
- G3 is specified but not implemented.
