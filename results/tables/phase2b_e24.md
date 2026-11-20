# E24: Spec-Guard on untouched testB

## Accuracy

| Generator | Condition | RefCOCO testB | RefCOCO+ testB | RefCOCO testB, minus B0 (95% CI) | RefCOCO+ testB, minus B0 (95% CI) |
|---|---|---|---|---|---|
| - | Corrected B0 (SAM 3 top-1) | 67.85 | 49.66 | - | - |
| DeepSeek-Coder-V2-Lite, C5 | Program alone | 48.62 | 39.68 | - | - |
| DeepSeek-Coder-V2-Lite, C5 | Program + whole-image rule | 55.13 | 46.64 | - | - |
| DeepSeek-Coder-V2-Lite, C5 | Program + PropTest-style check | 63.67 | 49.11 | - | - |
| DeepSeek-Coder-V2-Lite, C5 | Spec-Guard (rule and check) | 64.61 | 49.89 | -3.24 (-4.13, -2.38) | +0.22 (-0.60, +1.07) |
| Qwen2.5-Coder-7B, C5 | Program alone | 44.32 | 35.61 | - | - |
| Qwen2.5-Coder-7B, C5 | Program + whole-image rule | 50.89 | 42.56 | - | - |
| Qwen2.5-Coder-7B, C5 | Program + PropTest-style check | 62.85 | 48.64 | - | - |
| Qwen2.5-Coder-7B, C5 | Spec-Guard (rule and check) | 63.61 | 49.54 | -4.24 (-5.15, -3.31) | -0.12 (-0.98, +0.74) |

## Registered hypotheses

| ID | Registered statement | RefCOCO testB | RefCOCO+ testB | Verdict |
|---|---|---|---|---|
| H1 | Spec-Guard minus PropTest-style check above zero, both splits | +0.94 (+0.66, +1.25) | +0.78 (+0.51, +1.07) | holds |
| H2 | Spec-Guard minus program alone above zero, both splits | +16.00 (+14.62, +17.40) | +10.21 (+8.90, +11.54) | holds |
| H3 | RefCOCO+: Spec-Guard minus B0 above zero | - | +0.22 (-0.60, +1.07) | does not hold |
| H4 | RefCOCO: Spec-Guard minus B0 below zero | -3.24 (-4.13, -2.38) | - | holds |
| H5 | C5 minus C1 under the full guard above zero (degenerate: C1 accuracy 0.00) | -3.24 (-4.13, -2.38) | +0.22 (-0.60, +1.07) | does not hold; not informative |
| H6 | H1 for Qwen2.5-Coder-7B | +0.77 (+0.49, +1.06) | +0.90 (+0.59, +1.21) | holds |
| H7 | Accepted programs minus all programs above zero, both splits | +21.96 (+20.09, +23.83) | +19.39 (+17.18, +21.57) | holds |
| H8 | RefCOCO+: on accepted samples, program minus B0 above zero | - | +0.67 (-1.79, +3.26) | does not hold |

Accuracy at IoU 0.5 on RefCOCO testB (n = 5,095) and RefCOCO+ testB (n = 4,889), modern stack after D34; splits not used before E24 (D38). Differences are paired, 95 percent cluster bootstrap by referent, 10,000 draws, seed 4. Accepted share of Spec-Guard: 40.29 and 33.48 percent. The C1 DeepSeek cell is omitted: it produced no correct program, so H5 compares Spec-Guard with B0. Source: results/e24/e24_results.json.
