**fig_architecture.** Overview of the study. (1) Referring expressions from RefCOCO, RefCOCO+ and
RefCOCOg, and compositional queries from OpenRef. (2) The system under study: an open code model writes a
program under one of five prompt conditions (C2 to C4 each add to the previous one; C5 replaces one C4
guideline so that the descriptive phrase reaches find()); the program runs on one ImagePatch API backed by
either the 2021-22 or the 2026 perception stack. (3) Spec-Guard checks the result (G1 contract, G2 query
preservation, G4 whole image, error or non-patch) and routes a flagged sample to the detector baseline
B0; the Output panel traces one such sample. (4) Every system, including the baselines run on the same
samples, is scored by one scorer; intervals are cluster-bootstrap by referent and hypotheses are
registered before each run. Program text and thumbnails are illustrative; G3 was not evaluated.
