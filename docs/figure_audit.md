# Paper 1 figure audit (2026-11-23)

Every figure in results/figures was checked for: printed size against the ACL page (one column 3.2 in, text
width 6.3 in) and the smallest text at that size (floor used: about 6 pt); font embedding (Type 3 fonts are
flagged by ACL's submission checks); plotted values against the archived JSON; colour (the categorical palette
was run through the dataviz validator); encoding that could mislead; naming consistency; captions.

## Findings and fixes

| Figure | Finding | Fix | Status |
|---|---|---|---|
| fig_components | Type 3 fonts; legend "Whole-image rule" and "Property test" read as cumulative | TrueType fonts; "... only" labels; 6.3 in | Fixed, regenerated |
| fig_risk_coverage | Type 3 fonts; the four points per benchmark were joined by a line, which reads as a threshold sweep, but they are four different acceptance rules; points not identifiable | Points only, marker per rule, colour per benchmark, two legends; 3.2 in column | Fixed, regenerated |
| fig_no_target | Type 3 fonts; 4.2 in wide, about 5.8 pt in a column; "Confirmation sample" unclear | TrueType; 3.2 in; label "gRefCOCO train sample (untouched)" | Fixed, regenerated |
| fig_openref | 7.6 in wide, about 5.8 pt at text width | 6.6 in (6.7 pt) | Fixed, regenerated (62 cross-checks pass; tables and captions unchanged) |
| fig_router | 5.0 pt text, layout drawn at 78% of its grid | Canvas fills a 6.3 in figure; 6 to 6.6 pt; S1 named "original" as elsewhere | Fixed, regenerated |
| fig_walkthrough_* | Width 7.2 in; small target invisible; code broken inside string literals and a character dropped at a bracket break; titles overlapping; IoU text in series colours | Two 6.3 in figures; zoomed answer panel; breaks only outside literals with a control that the wrapped code equals the program; measured title placement; text in ink | Fixed; rendered on the cluster with the real images (93f2f2c) after a first render drew grey panels, now an error instead |
| fig_qualitative_v2 | 13.4 in wide, 3.8 pt at text width | 6.3 in, titles in three lines on one baseline, 6 to 6.6 pt | Fixed, rendered on the cluster (93f2f2c) |
| fig_qualitative | 5.2 pt at text width | 6.3 in, 6.2 to 6.6 pt | Fixed, rendered on the cluster (88e1bd1); selection file unchanged |
| fig_architecture | 4.4 pt at text width; drawn before E28, so it shows neither the router nor gRefCOCO and Ref-Adv-s | Not patched: redesign as the paper's overview figure in Phase 3 together with fig_router | Open |
| fig_gap, fig_rescue, fig_val, fig_cost_accuracy | Sizes and fonts acceptable (6.6 to 8.9 pt at their width); values guarded by cross-checks or controls | None | Pass |

Palette (blue, orange, aqua, yellow, magenta): lightness, chroma, colour-vision separation and normal-vision
separation pass; contrast against white is below 3:1 for aqua, yellow and magenta, so these colours are never
used for text, and every figure carries a legend or labels.

## Values
All plotted values are read from archived JSON by the figure scripts. Guards: make_paper_figures_e23.py (62
cross-checks), make_cost_figure.py (timing control), make_qualitative_v2.py and make_qualitative_figure.py
(selection rules and record checks), make_walkthrough_figure.py (route and answer equal the archived runs;
grouping recomputed on every logged box; returned patch and B0 checked; wrapped code equals the program).

## Notes for captions and text
- Use one name per component across figures and text: "property test (PropTest-style)" (fig_val says
  "PropTest-style check"), "2021-22 stack" and "2026 stack" (fig_gap says "perception stack").
- fig_risk_coverage must be read with Note A of docs/paper1_evidence.md: on RefCOCO testB the detector alone
  is more accurate than the accepted programs on the same rows.
- fig_walkthrough_*: cases were chosen by a rule committed before the run (scripts/walkthrough_run.py); they are
  illustrations, not evidence.
