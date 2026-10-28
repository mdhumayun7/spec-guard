# Experiment Register

Each entry is written before the experiment runs. The prediction and the
falsifier are fixed in advance; the result section is filled in afterwards and
the prediction is never edited to match it.

Entries E1 to E6 (Phase 1) were not pre-registered. Phase 1 results are
documented in results/tables/phase1_results.md and in docs/deviations.md, and
no retrospective predictions are added here.

---

## E7 - Does the Phase 1 diagnosis survive a 2026 perception stack?

**Written:** 2026-10-28, before any modern-stack job was submitted.

**Question.** Phase 1 established that the no-program baseline B0 beats the
best program condition C5 in every cell, and that each added specification
recovers accuracy. Those results used GLIP (2022), CLIP (2021) and MiDaS
(2022). E7 asks whether the same pattern holds when the perception stack is
replaced with SAM 3.1, SigLIP 2 and Depth Anything 3 Mono Large.

**Hypothesis 1 (specification sensitivity is tool-independent).** The ordering
C1 < C2 < C4 < C5 holds on the modern stack for Qwen2.5-Coder-7B and
DeepSeek-Coder-V2-Lite, on all three datasets.

*Falsifier:* if the ordering breaks on the modern stack for either generator on
RefCOCO testA, the specification effect is tool-dependent and the Phase 1
claim must be restricted to the legacy stack.

**Hypothesis 2 (the baseline gap persists).** Modern B0 still exceeds modern
C5 in every cell, with the cluster-bootstrap 95 percent confidence interval of
the difference excluding zero.

*Falsifier:* if any cell shows C5 at or above B0 with a confidence interval
excluding zero, the diagnosis does not generalise and the Phase 2B target
changes.

**Hypothesis 3 (the B0 gain is smaller on RefCOCOg).** The improvement of
modern B0 over legacy B0 is smaller on RefCOCOg test than on RefCOCO testA.

*Reasoning:* B0 passes the entire expression to the detector. The SAM 3 paper
states that the model is not designed for long referring expressions or for
queries requiring reasoning (Carion et al., arXiv:2511.16719). RefCOCOg
expressions average 8.43 words against 3.61 for RefCOCO and 3.53 for
RefCOCO+, and the Phase 1 B0 minus C5 gap was 11.21 to 16.59 points on
RefCOCOg against 3.45 to 6.88 on testA.

*Falsifier:* if the modern B0 gain is of comparable size on all three
datasets, this reasoning is wrong and the long-expression argument for Phase 2B
loses its empirical support on the modern stack.

**Configuration.** Modern stack: SAM 3.1 (facebook/sam3.1), SigLIP 2 So400m
patch14-384, DA3MONO-LARGE. Legacy stack: GLIP-L, CLIP ViT-L/14, MiDaS DPT
hybrid, unchanged from Phase 1. Generators: Qwen2.5-Coder-7B-Instruct and
DeepSeek-Coder-V2-Lite-Instruct on C1 to C5 and B0 across RefCOCO testA,
RefCOCO+ testA and RefCOCOg test; Yi-Coder-9B-Chat on C1, C2 and C5 on
RefCOCO testA only (D27). Generation limit 320 tokens, unchanged from Phase 1
for comparability.

**Control (runs before any modern number is recorded).** Re-run one unmodified
C4 cell on the legacy stack after the mask-to-box change to the tool API, and
confirm it reproduces the archived Phase 1 value. If it does not, the API
change has altered the legacy pipeline and no modern result may be compared
against Phase 1 until the difference is explained.

**Status.** Not started. Wrappers not yet written.

**Result.** To be filled in after the control passes and the runs complete.
