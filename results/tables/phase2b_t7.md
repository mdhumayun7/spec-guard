# Comparison with 2026 systems on the same samples (T7)

| System | RefCOCO testA acc | RefCOCO+ testA acc | RefCOCO testA minus B0 (95% CI) | RefCOCO+ testA minus B0 (95% CI) |
|---|---|---|---|---|
| Qwen3-VL-8B, end to end (E9) | 93.39 | 90.27 | - | - |
| Corrected B0: SAM 3 top-1 (E14) | 69.70 | 58.35 | - | - |
| C5-DeepSeek programs (E18) | 54.98 | 49.53 | -14.73 (-16.31, -13.17) | -8.82 (-10.27, -7.38) |
| Programs + whole-image rule (G4; E20) | 65.23 | 60.32 | -4.47 (-5.77, -3.23) | +1.97 (+0.96, +2.99) |
| Programs + PropTest-style check (E23) | 66.70 | 58.19 | -3.01 (-3.91, -2.10) | -0.16 (-0.98, +0.68) |
| Programs + rule and check (E23) | 68.87 | 60.51 | -0.83 (-1.63, -0.04) | +2.17 (+1.50, +2.84) |

Accuracy at IoU 0.5 on the same samples (RefCOCO testA n = 5,657, RefCOCO+ testA n = 5,726), modern stack after D34. Differences are paired, 95 percent cluster bootstrap by referent, 10,000 draws. No paired interval is computed for Qwen3-VL-8B. The whole-image rule was found on these splits (E20); E23 states this limitation in its registration. Sources: results/e23/e23_results.json, results/e18_e7, results/e20/fallback_counterfactual.json, results/phase2a_e14, results/phase2a_qwen3vl.
