# C5 programs against their own detector and Qwen3-VL-8B (accuracy at IoU 0.5, %)

| Stack | Split | Generator | Program | Program - B0 (95% CI) | Whole-image returns (%) | Program + G4 whole-image | +G4 - B0 (95% CI) | Corrected B0 | Qwen3-VL-8B |
|---|---|---|---|---|---|---|---|---|---|
| modern | RefCOCO testA | DeepSeek-Coder-V2-Lite | 54.98 | -14.73 (-16.31, -13.17) | 20.58 | 65.23 | -4.47 (-5.77, -3.23) | 69.70 | 93.39 |
| modern | RefCOCO testA | Qwen2.5-Coder-7B | 53.07 | -16.63 (-18.13, -15.17) | 17.98 | 61.50 | -8.20 (-9.47, -6.96) | 69.70 | 93.39 |
| modern | RefCOCO testA | Yi-Coder-9B | 52.98 | -16.72 (-18.26, -15.24) | 17.98 | 62.14 | -7.57 (-8.87, -6.26) | 69.70 | 93.39 |
| modern | RefCOCO+ testA | DeepSeek-Coder-V2-Lite | 49.53 | -8.82 (-10.27, -7.38) | 25.69 | 60.32 | +1.97 (+0.96, +2.99) | 58.35 | 90.27 |
| modern | RefCOCO+ testA | Qwen2.5-Coder-7B | 47.29 | -11.05 (-12.34, -9.78) | 22.34 | 56.27 | -2.08 (-3.08, -1.10) | 58.35 | 90.27 |
| modern | RefCOCOg test | DeepSeek-Coder-V2-Lite | 56.08 | -15.04 (-16.13, -13.95) | 17.40 | 65.94 | -5.18 (-6.05, -4.31) | 71.12 | 88.74 |
| modern | RefCOCOg test | Qwen2.5-Coder-7B | 48.68 | -22.44 (-23.59, -21.30) | 22.27 | 61.33 | -9.79 (-10.73, -8.86) | 71.12 | 88.74 |
| legacy | RefCOCO testA | DeepSeek-Coder-V2-Lite | 50.15 | -3.13 (-4.74, -1.49) | 1.41 | 50.27 | -3.01 (-4.62, -1.36) | 53.28 | 93.39 |
| legacy | RefCOCO testA | Qwen2.5-Coder-7B | 47.29 | -5.99 (-7.66, -4.30) | 1.79 | 47.50 | -5.78 (-7.44, -4.10) | 53.28 | 93.39 |
| legacy | RefCOCO testA | Yi-Coder-9B | 46.93 | -6.35 (-8.05, -4.68) | 2.39 | 47.57 | -5.71 (-7.40, -4.04) | 53.28 | 93.39 |
| legacy | RefCOCO+ testA | Qwen2.5-Coder-7B | 43.80 | -5.13 (-6.22, -4.02) | 2.46 | 44.15 | -4.79 (-5.86, -3.69) | 48.93 | 90.27 |
| legacy | RefCOCO+ testA | Yi-Coder-9B | 43.38 | -5.55 (-6.71, -4.39) | 2.55 | 43.92 | -5.01 (-6.16, -3.86) | 48.93 | 90.27 |
| legacy | RefCOCOg test | DeepSeek-Coder-V2-Lite | 42.05 | -10.67 (-11.88, -9.44) | 1.43 | 42.62 | -10.11 (-11.31, -8.90) | 52.73 | 88.74 |
| legacy | RefCOCOg test | Qwen2.5-Coder-7B | 36.98 | -15.75 (-16.97, -14.49) | 4.96 | 38.73 | -14.00 (-15.20, -12.79) | 52.73 | 88.74 |

- Program: post-D34 execution (E18). Corrected B0: detector's top detection for the full query (E14, D33).
- G4 whole-image clause (Spec-Guard specification of 2026-11-02): a whole-image return is replaced by the corrected B0 box. Computed on test after the E20 trace; the confirmatory test is E21 on val.
- Intervals: ref_id cluster bootstrap, 10,000 draws, seed 4. Qwen3-VL-8B: E9, one run per split.
- Sources: results/e18_e7/*compare.json, results/e20/fallback_counterfactual*.json, results/phase2a_qwen3vl/*_summary.json.
- Not shown: legacy C5-DeepSeek RefCOCO+ has no compare file (held cell in E18: the archived 43.26 did not reproduce; the post-D34 value 47.05 reproduced twice, and no D34 effect is reported for it). Modern Yi-Coder-9B was run on RefCOCO only.
