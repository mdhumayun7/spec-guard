# Literature watch

Each entry was verified against the paper page or the publisher page on 2026-10-27. Venue, year and the specific finding used by Spec-Guard are recorded; anything not verified is marked as such.

## Verified

### Khandelwal, Pavlick, Sun. Analyzing Modular Approaches for Visual Question Decomposition. EMNLP 2023, pages 2590-2603. arXiv 2311.06411.
Finding: ViperGPT's reported gains over BLIP-2 come from its task-specific choice of modules; with a task-agnostic module set the average gain falls from +8.7 to -0.8 points. Natural-language decomposition can match code-based decomposition on some VQA benchmarks.
Relevance: independent evidence that a strong single model can match or beat the program pipeline; consistent with B0 above C5 in Phase 1.

### Koo, Yang, Cascante-Bonilla, Ray, Ordonez. PropTest: Automatic Property Testing for Improved Visual Programming. Findings of EMNLP 2024, pages 8241-8256. arXiv 2403.16921.
Finding: LLM-generated property tests guide code generation and catch errors; grounding evaluated on the testA split of RefCOCO and RefCOCO+ with GLIP as fallback.
Comparability: PropTest reports an IoU score, not accuracy at IoU >= 0.5; numbers are not directly comparable with Spec-Guard tables. Basis for deviation D23 (testA protocol).
Relevance: closest open-model visual-programming baseline for grounding.

### Stanic, Caelles, Tschannen. Towards Truly Zero-shot Compositional Visual Reasoning with LLMs as Programmers. arXiv 2401.01974 (v2, May 2024). Venue not verified.
Finding: an abstract API of spatial and temporal routines (for example sort_patches_left_to_right, get_patch_closest_to_anchor_object), automatically generated in-context examples, and self-debugging and self-tuning; evaluated on RefCOCO, RefCOCO+, GQA and NExT-QA.
Relevance: closest prior work to the specification conditions C4 and C5 (moving spatial logic from the generator into the API).

### Liu, Qiao, Ma, Zhang, Tang, Xu, Liu, Yuan. SurveillanceVQA-589K: A Benchmark for Comprehensive Surveillance Video-Language Understanding with Large Models. arXiv 2505.12589 (May 2025). Venue not verified.
Finding: 589,380 QA pairs over 31,548 surveillance clips, 12 question types, normal and abnormal events. Dataset: huggingface.co/datasets/fei213/SurveillanceVQA-589K.
Relevance: candidate surveillance-domain evaluation for the deployment track. Licence to be recorded in docs/licences.md.

### Towards Open-World Referring Expression Comprehension: A Benchmark with Training-free Multi-task Consistency Checker (OpenRef). arXiv 2605.25706 (2026). Author list and venue not verified; project page zongjianwu.github.io/openref.
Finding: a REC benchmark with ground, drone, dark and adverse-weather scenes and with none-, single- and multi-target expressions.
Relevance: candidate source for the Phase 2B multi-target and no-target evaluation, and for surveillance-style imagery. Licence to be recorded in docs/licences.md.

## 2026 scan
One search on 2026-10-27 for visual programming applied to referring expression grounding returned no further 2026 work beyond OpenRef. To be repeated with narrower queries before the paper draft.

## Corrections
- 2026-10-27: OpenRef authors verified: Zongjian Wu and Lei Zhang, Chongqing University (arXiv 2605.25706, 26 May 2026). Dataset on Hugging Face as Wuzj/OpenRef.

