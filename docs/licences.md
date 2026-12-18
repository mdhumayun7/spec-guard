# Licences

Last updated: 2026-09-25

## Code

| Component | Source | Licence | Commercial use |
|---|---|---|---|
| ViperGPT original code | cvlab-columbia/viper | Apache 2.0 | Yes |
| GLIP-L | microsoft/GLIP | MIT | Yes |

## Models (to verify before download)

| Model | HF ID | Licence | Notes |
|---|---|---|---|
| SAM 3 | facebook/sam3 | Apache 2.0 (expected) | Verify on HF page |
| SigLIP 2 So400m | google/siglip-2-so400m | Apache 2.0 (expected) | Verify on HF page |
| Depth Anything V2 | depth-anything/Depth-Anything-V2-Large | Apache 2.0 (expected) | Verify on HF page |
| Qwen3-VL-8B-Instruct | Qwen/Qwen3-VL-8B-Instruct | Qwen Licence | Check commercial use |
| Qwen3.6-27B | Qwen/Qwen3.6-27B | Qwen Licence | Check commercial use |

## Datasets

| Dataset | Licence | Blocks use? | Notes |
|---|---|---|---|
| RefCOCO / RefCOCO+ / RefCOCOg | UNC / MIT | No | Already downloaded |
| SurveillanceVQA-589K | To check — arXiv:2505.12589 | Unknown | Priority check |
| OpenRef | To check — arXiv:2605.25706 | Unknown | Priority check |
| NExT-QA | MIT | No | Fallback if above blocked |

## Ethics note

SurveillanceVQA-589K contains surveillance video data. An ethics paragraph
is required in both papers per roadmap Section 6.1.

## Datasets update 2026-10-27 (verified by search unless marked)

| Dataset | Licence | Blocks use? | Source and notes |
|---|---|---|---|
| MS COCO 2014 images | Flickr Terms of Use; the COCO Consortium does not own the image copyright | No (research use) | COCO annotations are CC BY 4.0. |
| RefCOCO / RefCOCO+ / RefCOCOg annotations (REFER) | Not verified; the "UNC / MIT" entry above is unconfirmed | Unknown | Check the lichengunc/refer repository. |
| RefCOCOg UMD test via jxu124/refcocog (Hugging Face mirror, D24) | No licence stated on the dataset card (observed) | Unknown | Annotations only. Cite Mao et al. (CVPR 2016) for RefCOCOg and Nagaraja et al. (ECCV 2016) for the UMD split. |
| OpenRef (Hugging Face Wuzj/OpenRef) | apache-2.0 in the dataset card metadata | No, for the card | Zongjian Wu and Lei Zhang, Chongqing University; 32,735 expressions over 17,586 images; boxes normalised to [0, 100]. Licence of the underlying image sources not verified. |
| SurveillanceVQA-589K (Hugging Face fei213/SurveillanceVQA-589K) | Not found | Unknown | Videos come from UCA, MSAD, MEVA and NWPU, each with its own terms; check the dataset card and every source before use. |

## Models update 2026-10-28 (verified from the downloaded repositories)

The "Models (to verify before download)" table above was written before the
weights were obtained and is retained as a record of expectations. The table
below supersedes it. All four models were downloaded to
/home/mazaveri/hf_cache on 2026-10-28.

| Model | HF ID | Size on disk | Licence | Source of the licence |
|---|---|---|---|---|
| SAM 3.1 | facebook/sam3.1 | 3.3 GB | SAM License, Last Updated November 19, 2025 | LICENSE file in the downloaded repository |
| SigLIP 2 So400m patch14-384 | google/siglip2-so400m-patch14-384 | 4.3 GB | Apache 2.0 | license field in the model card metadata; no LICENSE file |
| Depth Anything 3 Mono Large | depth-anything/DA3MONO-LARGE | 1.3 GB | Apache 2.0 | license field in the model card metadata; no LICENSE file |
| Qwen3-VL-8B-Instruct | Qwen/Qwen3-VL-8B-Instruct | 17 GB | Apache 2.0 | license field in the model card metadata; no LICENSE file |

Corrections to the earlier table:

- SAM 3 was recorded as "Apache 2.0 (expected)". This is wrong. The SAM
  License is a custom Meta licence, not an OSI licence, and the repository is
  gated: access must be requested and granted before the weights can be
  downloaded. Access was requested and granted on 2026-10-28. The licence asks
  that use of the SAM Materials be acknowledged in published research.
- The SigLIP 2 identifier was recorded as google/siglip-2-so400m. The correct
  identifier is google/siglip2-so400m-patch14-384.
- Qwen3-VL-8B-Instruct was recorded as "Qwen Licence, check commercial use".
  The model card declares apache-2.0.
- Depth Anything V2 is replaced by Depth Anything 3 Mono Large (D26).

Unresolved: a third-party MLX conversion of DA3MONO-LARGE
(mlx-community/DA3Mono-LARGE-MLX) states that the original weights are
CC-BY-NC-4.0. This is not supported by the model card of
depth-anything/DA3MONO-LARGE, which declares apache-2.0, and the repository
contains no LICENSE file. The model card is treated as the primary source.
If a non-commercial restriction is later confirmed, it does not block academic
use but must be stated in the paper.

Still to verify: Qwen3.6-27B, if it is used.


## Depth model licence, verified 2026-10-28

Depth Anything V2 Large (depth-anything/Depth-Anything-V2-Large-hf) is under
CC-BY-NC-4.0, read from the license field of the model card. The upstream
project states that only the Small model is Apache-2.0; the Base, Large and
Giant models are all CC-BY-NC-4.0. Choosing a smaller variant therefore does
not avoid the non-commercial term unless the Small model (24.8M parameters,
against 335.3M for Large) is used.

Large is adopted. The restriction does not affect academic use, which is the
scope of this work, and the stack already contains one non-OSI licence in SAM
3.1. The Small model was not chosen because depth quality enters the C3, C4 and
C5 conditions directly, and a thirteen-fold reduction in model size risks
confounding the specification effect that E7 measures with a weakness of the
depth model.

Consequence to state in the paper: the depth component is licensed for
non-commercial use only. Any commercial deployment would require substituting
Depth Anything V2 Small or another permissively licensed depth model.

## 2026-11-22 - SAM 3 (facebook/sam3), the detector every image run used

| Model | HF ID | Licence | Source of the licence |
|---|---|---|---|
| SAM 3 | facebook/sam3 | SAM License, Last Updated November 19, 2025 | LICENSE file in the cluster cache (hf_cache/hub/models--facebook--sam3), read 2026-11-22 |

Every modern-stack image run used facebook/sam3, not facebook/sam3.1 (D25
revision). Its LICENSE file carries the same SAM License as the one recorded
above for SAM 3.1 from that repository: a custom Meta licence, not an OSI
licence, gated, and asking that use of the SAM Materials be acknowledged in
published research. The papers and the public demo acknowledge SAM 3 (Carion et
al., arXiv:2511.16719) accordingly. The statement above that the stack contains
one non-OSI licence "in SAM 3.1" applies to SAM 3.

## 2026-11-22 - E30 and E31 data (D40)
| Data | Source | Licence | Status |
|---|---|---|---|
| gRefCOCO annotations (grefs(unc).json, instances.json) | huggingface.co/datasets/FudanCVL/gRefCOCO; github.com/henghuiding/gRefCOCO | not stated on the repository page | unresolved; images are COCO train2014 (already recorded) |
| Ref-Adv-s (1,142 cases, images embedded) | huggingface.co/datasets/dddraxxx/ref-adv-s; code Apache 2.0 | "under its own license" (Hugging Face page), not read yet | unresolved; images from COCO val2017 and Open Images |
Used for research evaluation only; not redistributed (the public demo does not include them).

## 2026-12-13 - Phase 4 data and the Phase 2B benchmarks (Open_Items F5)

Read from each source's own page on 2026-12-12. Research evaluation only; no video or image is redistributed
by this repository; only manifests, hashes and derived records are committed.

| Data | Licence or terms found | Use here |
|---|---|---|
| NExT-GQA annotations (github.com/doc-doc/NExT-GQA) | MIT | Evaluation. Videos are the NExT-QA raw videos, obtained from the unofficial mirror shuzhig/nextgqa; 5 annotation files match the official SHA-256 and 1,557 of 1,557 videos match the official frame counts (deviation to be registered with Phase 4) |
| SurveillanceVQA-589K (HF fei213/SurveillanceVQA-589K) | Repository licence field "mit"; README empty; the repository holds QA annotations only, no videos | Annotations only. Each source video set is used under its own terms, below |
| MEVA (source of SurveillanceVQA clips) | CC BY 4.0 (Kitware / IARPA) | 412 test clips cut locally (eval/sample_ids/svqa_meva_test_clips_v2.csv); clips not committed |
| MSAD (source) | Research-only data-use agreement granted on e-mailed request; no redistribution without written consent | Not used until the agreement is signed |
| NWPU Campus (source) | Research use only | Not yet downloaded |
| UCF-Crime (source) | Terms not yet read | Not used until read |
| UDVideoQA (HF) | MIT | Planned, one set at a time (Open_Items F10) |
| Ref-Adv-s (HF dddraxxx/ref-adv-s) | CC BY 4.0; image copyright stays with COCO and Open Images | Used in E31 |
| gRefCOCO (GitHub henghuiding/gRefCOCO; HF FudanCVL/gRefCOCO) | No licence stated on either page; images are COCO train2014 | Used in E30, E32, E33 as research evaluation, not redistributed |

## 2026-12-18 — Qwen/Qwen3.5-4B (SurveillanceVQA judge, candidate 2 of 2)
- Source: https://huggingface.co/Qwen/Qwen3.5-4B, revision 851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a, downloaded on the login node into HF_HOME=/home/mazaveri/hf_cache.
- Licence: Apache-2.0 (Hugging Face licence tag). Not gated.
- Files verified: model.safetensors-00001-of-00002 (5,329,398,688 bytes) and -00002-of-00002 (3,990,429,408 bytes); sizes equal the Hugging Face listing and each file's SHA-256 equals its LFS object id. Config loads in env specguard (transformers 5.17.0, model_type qwen3_5).
- Use: offline, text-only judge for SurveillanceVQA open-ended answers (Stage 1.10 option A), as the benchmark's own protocol is text-only (VideoGPT+ style, GLM-4-Flash). Second judge, for judge-dependence; it shares a vendor with the system under test Qwen3-VL-8B, so it is not the primary judge. Primary candidate: google/gemma-4-12b-it (Apache-2.0, 23.92 GB), to be downloaded when the UCF fetch has finished. The judge is used only after validation against about 200 manually checked questions (agreement and Cohen's kappa).
- Removal: per roadmap Section 15.4, after the SurveillanceVQA evaluation is archived.

