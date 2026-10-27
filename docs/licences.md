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
