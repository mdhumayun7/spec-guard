# OpenRef test, F1 at IoU 0.5 (95% CI), one-to-one greedy matching

| System | Ordinal (n=195) | Multi-target (n=983) | Single (n=503) |
|---|---|---|---|
| S1 Qwen3-VL-8B direct | 26.67 (20.51, 32.82) | 38.22 (36.25, 40.20) | 74.49 (70.64, 78.20) |
| S2 SAM 3, all boxes >= tau | 5.01 (2.80, 7.52) | 56.42 (54.09, 58.79) | 59.68 (55.79, 63.50) |
| S2 SAM 3, top-1 | 3.08 (1.03, 5.64) | 34.62 (33.09, 36.23) | 72.56 (68.79, 76.34) |
| S3 fixed rule over SAM 3 | 73.85 (67.69, 80.00) | not run | not run |
| S4 Qwen2.5-Coder-7B, C5-L | 13.85 (9.23, 18.97) | 58.63 (56.57, 60.72) | 69.86 (66.10, 73.41) |
| S4 Qwen2.5-Coder-7B, C5-O (E19) | 19.49 (13.85, 25.13) | 59.40 (57.29, 61.51) | 66.91 (63.21, 70.56) |
| S4 DeepSeek-Coder-V2-Lite, C5-L, stripped (post hoc) | 15.49 (10.99, 20.37) | 61.74 (59.65, 63.84) | 68.71 (65.19, 72.19) |
| S4 DeepSeek-Coder-V2-Lite, C5-O, stripped (post hoc) | 18.46 (13.33, 24.10) | 61.45 (59.41, 63.51) | 68.68 (65.09, 72.12) |

- S2 and S3 use tau 0.4; S3 alpha 0.3, NMS 0.5 (selected on dev, results/e17/selection.json).
- S4 programs run on the modern stack after D34. DeepSeek rows are post hoc (doctest markers stripped, E17 amendment 3).
- Sources: results/e17, results/e19.
