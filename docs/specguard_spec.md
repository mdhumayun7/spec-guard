# Spec-Guard: specification

Written 2026-11-02, before any check is implemented or measured. Each check is
defined here first so that its definition is not fitted to the data it is later
evaluated on.

Spec-Guard is a training-free layer between the code generator and the
executor. It does not change what a program computes. Three of its four checks
decide whether to execute the program at all or to route the query to the
perception module directly; one changes which primitive a program's depth call
resolves to.

## Why these four

Each check exists because a specific failure was measured in Phase 1 or
Phase 2A, not because it seemed plausible.

| Check | Measured failure | Where measured |
|---|---|---|
| G1 contract | programs that do not define the entry point or return the wrong type. The share defining it is 0.1 to 70.7 percent under the base prompt and 86.8 to 99.3 percent once the grounding specification is added | static audit of 36 program files; C1 records showing 3711 of 5657 samples returning a string |
| G2 query preservation | the query reaches the perception module as a bare noun. 88.3 percent of C2 find() arguments are one word, mean 1.13; C5 reduces this to 54.7 percent and 2.26 words | find() arguments extracted from all 36 program files |
| G3 scope routing | depth primitives raise the rescue rate at C3 and C4 without changing what is asked, so their benefit is in the API and depends on the scope they are applied at | C3 and C4 rescue rates against the Qwen3-VL baseline, both stacks |
| G4 confidence-aware fallback | when no detection passes the threshold the pipeline returns the whole image, which is almost never correct. This costs up to 14.46 accuracy points and fires on 32.58 percent of modern-stack samples against 2.32 percent on the legacy stack | E10 sweep on both val splits; whole-image fallback census on the test splits |

## G1: contract check

Static, on the program text, before execution.

Fires when the program does not define `execute_command`, or does not parse, or
its return statements cannot yield an `ImagePatch`. The third clause is decided
syntactically: a `return` of a string literal, a bare name bound to a
non-patch expression, a boolean, a number or a list is a contract violation.

Action: do not execute. Route the full query to the perception module and
return its top-scoring detection.

Prediction P1. G1 flags at least 95 percent of the samples whose recorded
outcome is a parse error, a missing entry point, or a non-patch return kind,
and at most 5 percent of the samples whose recorded outcome is a patch. The
accuracy of the flagged samples is near zero, so routing them raises accuracy
by approximately the flagged share times the perception module's own accuracy
on those samples. Falsifier: either rate outside its bound.

## G2: query preservation

Static, on the program text, against the original expression.

Fires when content words present in the expression are absent from every
argument the program passes to `find`. Content words are the expression's
tokens after removing a closed stop list, and the comparison is on lemmas.
Attributes, ordinals and relational terms are weighted the same as nouns; no
term is privileged, so the check cannot be tuned per dataset.

Action: re-issue the call with the full expression as the argument, rather than
the collapsed one. Where the program makes several `find` calls, only the call
whose argument lost content is re-issued.

Prediction P2. On the samples G2 flags, the no-program baseline outperforms the
program, because the baseline receives the expression intact. Falsifier: the
program matching or exceeding the baseline on the flagged subset.

## G3: scope routing

Dynamic, at the point a depth primitive is called.

Fires when a depth comparison is applied to a scope that cannot support it: a
single candidate, candidates whose boxes do not overlap in the image plane, or
a patch covering most of the image. Action: skip the depth comparison and keep
the candidate ordering the detector gave.

Prediction P3. G3 fires more often on RefCOCO than on RefCOCOg, because its
expressions are shorter and more often name a single object. It changes
accuracy by less than G1 and G2 do. Falsifier: G3 changing accuracy more than
either.

This check requires execution and cannot be evaluated on archived records.

## G4: confidence-aware fallback

At the end of execution, on the program's result.

Fires when the result is absent, is an error, is not a patch, or is a patch
covering substantially all of the image. Action: return the perception
module's top-scoring detection for the full query, unconditionally, rather
than the whole image.

Prediction P4. G4's gain is larger on the modern stack than on the legacy one,
in proportion to how often each detector leaves no candidate above its
threshold: 32.58 against 2.32 percent on RefCOCO testA. Falsifier: a gain on
the legacy stack at or above the modern one.

## How the first evaluation is run

G1, G2 and G4 are routing decisions: when they fire, the program's prediction
is replaced by the perception module's prediction for the same sample. That
prediction is already archived, in the B0 records of the same stack, split and
sample index. The first evaluation therefore runs offline on archived records,
with no execution and no GPU, by applying each check to the program text and
the recorded outcome and substituting the archived B0 prediction where it
fires.

This is valid only for checks that route away from the program. It is not an
oracle: the check is decided without seeing the outcome of either branch, and
the substituted prediction is the one the baseline actually produced. Any check
that would alter what the program computes, which is G3, cannot be evaluated
this way and is run under execution.

Reported either way, and separately per check, so that a gain cannot be
attributed to the layer as a whole when one check carries it.
## Amendment, 2026-11-02: the accuracy aim of the router is falsified

Written the same day as the specification above, after evaluating it. The
specification is kept as written; this amendment records what the evaluation
did to it.

G1 works as specified and improves the program pipeline. On every cell of
every split the program's accuracy on the samples G1 flags is 0.00, so the
contract check has perfect precision in this data: it fires only where the
program produces nothing usable. Routing those samples to the perception
module raises the pipeline by up to 5.45 points, C2-DeepSeek on RefCOCO going
from 30.65 to 36.10.

G2's direction holds and its specified action was not evaluated. On the
samples G2 flags the baseline beats the program on every cell, by 4.04 to
49.15 points, so the check identifies real query loss. But G2 fires on 35 to
95 percent of samples, which makes it a switch to the detector rather than a
check, and its specified action, re-issuing the find() call with the full
expression inside the program, requires execution and was not measured. What
was measured is routing to the baseline on query loss.

The layer does not produce a system that beats the baseline. The best
configuration reaches 52.48 against the baseline's 53.40 on RefCOCO, 48.13
against 49.00 on RefCOCO+ and 51.59 against 52.73 on RefCOCOg. Improving the
program pipeline is not the same as beating the detector it calls, and the
pipeline's ceiling under this layer is below it.

E15 then asked whether the layer could be inverted: run the detector by
default and the program only where a condition says it will win. The headroom
exists, 7.54 to 12.83 percent of samples where the program wins and the
baseline loses, with a perfect router reaching 65.42 against 53.40 on RefCOCO.
No condition reaches it. Across 25 cells, three generators, three datasets and
1261 gate forms built from nine features fixed in advance, under a split-half
protocol by referent, H1 holds in none. In 20 cells no gate wins more often
than it loses even on the search half.

What Spec-Guard is, after this. Not a method that competes on aggregate
accuracy on these datasets: that is now a measured result rather than an open
question. What survives is G1 as a sound, statically decidable predictor of
program failure, with the measured gain it brings to the pipeline; the
specification mechanism, measured both statically in the find() arguments and
behaviourally in the rescue rate against a 2026 end-to-end baseline; and the
auditable trace, which is the property the accuracy numbers were never going
to carry.

Scope of the negative result, stated so it is not overread: it falsifies a
simple decidable gate over the nine registered features. A learned router over
richer signals, such as detector score margins or program embeddings, is not
excluded. G3 is still unevaluated and requires execution.

## Amendment, 2026-11-18: G4 operationalised, P4 tested, E21 as G4's whole-image clause

The specification above is unchanged. Three things are recorded.

1. "A patch covering substantially all of the image" is operationalised as every coordinate of
the returned box within 1 px of the image box. This is the definition E21 used; no other value
is tried. It is fixed here before G4 as a whole is computed on any val split.

2. P4 is tested. On test, replacing each whole-image program return with the corrected
baseline's top detection (results/e20/fallback_counterfactual.json and _legacy.json) gains +9.9
to +10.8 points on modern C5 cells and +0.12 to +1.75 on legacy C5 cells; whole-image returns
are 17.4 to 25.7 percent of samples on modern and 1.4 to 5.0 on legacy. P4 holds: the legacy
gain is below the modern one. The computation was made on 2026-11-17 and 2026-11-18, after the
E20 trace; the prediction dates from 2026-11-02.

3. E21 (docs/experiments.md) evaluates G4's whole-image clause on RefCOCO and RefCOCO+ val with
freshly generated programs. G4 as a whole also routes errors and non-patch returns; it is
reported on the same val records as a pre-specified, descriptive result once E21 is complete.
The checks are implemented in src/specguard/guard/checks.py (G1 and G2 shown identical to the
offline evaluation by scripts/test_guard_equivalence.py; G3 not implemented).
