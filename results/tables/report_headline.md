| Comparison | Unit | Difference [95% CI] | Verdict | Source |
|---|---|---|---|---|
| **Single referent, untouched test splits (E24)** | | | | |
| Spec-Guard − program, RefCOCO testB | acc. | +16.00 [+14.62, +17.40] | holds | E24 H2 |
| Spec-Guard − program, RefCOCO+ testB | acc. | +10.21 [+8.90, +11.54] | holds | E24 H2 |
| Spec-Guard − property test, RefCOCO testB | acc. | +0.94 [+0.66, +1.25] | holds | E24 H1 |
| Spec-Guard − property test, RefCOCO+ testB | acc. | +0.78 [+0.51, +1.07] | holds | E24 H1 |
| Accepted − all programs, RefCOCO testB | acc. | +21.96 [+20.09, +23.83] | holds | E24 H7 |
| Spec-Guard − B0, RefCOCO testB (predicted below) | acc. | -3.24 [-4.13, -2.38] | holds | E24 H4 |
| Spec-Guard − B0, RefCOCO+ testB | acc. | +0.22 [-0.60, +1.07] | falsified | E24 H3 |
| **Compositional, OpenRef test (E25, E27, E28)** | | | | |
| C5-G − C5-O, two-clause ordinals | F1 | +64.90 [+56.95, +72.85] | holds | E25 H1 |
| Router − Qwen3-VL-8B, ordinal template | F1 | +48.21 [+39.49, +56.41] | holds | E28 H3 |
| Router − Qwen3-VL-8B, ordinal paraphrase | F1 | +32.68 [+25.00, +40.23] | holds | E28 H3 |
| Router − Qwen3-VL-8B, multi-target | F1 | +20.07 [+17.68, +22.48] | holds | E28 H4 |
| Router − Qwen3-VL-8B, all template rows | F1 | +15.72 [+13.48, +17.93] | holds | E28 H5 |
| Router − Qwen3-VL-8B, single-target | F1 | -5.38 [-9.48, -1.20] | reported | E28 |
| C5-G, paraphrase − template (predicted ≥ −10) | F1 | -17.71 [-23.18, -12.37] | falsified | E27 H2 |
| **Generalised, gRefCOCO (E30, E33)** | | | | |
| Router − Qwen3-VL-8B S1, no-target, testA | acc. | +29.97 [+28.54, +31.44] | holds | E30 H1 |
| Router − Qwen3-VL-8B S1E, no-target, confirmation | acc. | +3.85 [+1.15, +6.54] | holds | E33 H1 |
| Router − Qwen3-VL-8B S1, sample F1, testA | F1 | -9.94 [-11.14, -8.77] | falsified | E30 H3 |
| **Adversarial, Ref-Adv-s (E31)** | | | | |
| Spec-Guard − program | acc. | +6.83 [+4.12, +9.63] | holds | E31 H1 |
| Spec-Guard − B0 | acc. | +2.63 [+1.40, +3.94] | reported | E31 |
| Spec-Guard − Qwen3-VL-8B (predicted below) | acc. | -24.78 [-28.02, -21.54] | holds | E31 H2 |
