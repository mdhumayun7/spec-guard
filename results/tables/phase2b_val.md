# Phase 2B unseen-val results

| Split | n | Program | G4 whole-image rule (E21) | G4 full | PropTest-style (E22) | Rule and PropTest | Corrected B0 |
|---|---|---|---|---|---|---|---|
| RefCOCO val | 10,834 | 52.21 | 60.94 | 61.69 | 65.49 | 67.07 | 68.52 |
| RefCOCO+ val | 10,758 | 44.51 | 53.48 | 54.12 | 53.35 | 54.90 | 53.46 |

| Split | Rule - program | Rule - B0 | G4 full - B0 | PropTest - B0 | Rule - PropTest | Both - B0 (descriptive) |
|---|---|---|---|---|---|---|
| RefCOCO val | +8.73 (+8.13, +9.34) | -7.58 (-8.56, -6.60) | -6.83 (-7.79, -5.87) | -3.03 (-3.69, -2.36) | -4.55 (-5.35, -3.77) | -1.45 (-2.06, -0.83) |
| RefCOCO+ val | +8.97 (+8.34, +9.60) | +0.02 (-0.80, +0.83) | +0.66 (-0.15, +1.45) | -0.11 (-0.71, +0.49) | +0.13 (-0.55, +0.81) | +1.44 (+0.91, +1.98) |

Accuracy at IoU 0.5 on unseen val splits, fresh C5-DeepSeek programs, modern stack after D34. Intervals: 95 percent ref_id cluster bootstrap, 10,000 draws. E21 and E22 hypotheses were registered before execution; G4 full and the combination are pre-specified and descriptive. Sources: results/e21/e21_results.json, results/e21/g4full.json, results/e22/e22_results.json.
