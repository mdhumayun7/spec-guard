# Phase 0 Handover — Setup
**Date:** 2026-09-26   **Chat:** 1   **Repository tag:** phase0-complete

## 1. What was done
- Old repository mdhumayun7/Vipergpt tagged v1.0-report-sept2026 and pushed
- Qwen2.5-Coder-1.5B (2.9 GB) deleted from hf_cache; 60 GB now free
- New repository spec-guard created at /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
- Section 15.1 directory layout created
- Code copied from Vipergpt at tag v1.0-report-sept2026: api, eval, legacy tools, exp harness, prompts
- Repository pushed to github-humayun:mdhumayun7/spec-guard.git (private)
- specguard conda environment created (Python 3.10, PyTorch 2.11.0+cu128)
- requirements.lock.txt committed
- docs/licences.md created; models and datasets marked for verification
- RefCOCO and COCO symlinked from vipergpt_store/data/
- Smoke test passed: B0 on 10 samples, 60.00% accuracy, 0 errors, glip_env on node2
- D20 recorded: repository path differs from roadmap
- literature_watch.md created; first search entry dated 2026-09-26

## 2. Final results
- Smoke test: 10 samples, B0, refcoco testA, accuracy 60.00%, mean IoU 0.6007
- No experiment results; this phase is setup only

## 3. Decisions made
- Repository placed at Dessertation/spec-guard instead of ~/research/spec-guard (D20)
- Smoke test run with glip_env, not specguard; execution pipeline requires glip_env
- Symlinks used for data instead of copying (82 GB saved)

## 4. Deviations added
- D20: repository path differs from roadmap (docs/deviations.md)

## 5. Problems found and how they were diagnosed
- pip was using system Python 3.11 instead of specguard Python 3.10; fixed with python -m pip
- srun interactive session detached; fixed by SSH directly to node2
- Smoke test with specguard env failed (ModuleNotFoundError); root cause: execution
  pipeline requires glip_env; fixed by switching to glip_env on node2
- git not available on compute nodes (expected per handover)

## 6. Open items
- SurveillanceVQA-589K and OpenRef licences not yet verified
- laion CLIP-ViT-H-14, bertweet-base, timm CLIP models in hf_cache — confirm
  with Sankarshan whether these belong to his project before deleting
- Three Section 20 questions not yet discussed with Prof. Zaveri:
  1. Is this the official dissertation or separate from ShieldNet?
  2. Exact thesis submission date?
  3. Can edge target be replaced by measured latency?
- literature_watch.md arxiv search fields not yet filled (placeholder only)

## 7. Entry conditions for Phase 1: met / not met
- Phase 0 complete: YES
- Shared scorer copied and smoke-tested: YES
- Section 20 questions answered by Prof. Zaveri: NOT YET (required before Phase 1)
- SurveillanceVQA-589K licence cleared: NOT YET (needed before Phase 4)

## 8. Files changed or created
- /home/mazaveri/hpc-prog/humayun/vipergpt: tag v1.0-report-sept2026
- spec-guard/: full directory structure
- spec-guard/environment/requirements.lock.txt
- spec-guard/docs/licences.md
- spec-guard/docs/deviations.md (D20)
- spec-guard/literature_watch.md
- spec-guard/data/refcoco -> symlink
- spec-guard/data/coco -> symlink
- hf_cache: Qwen2.5-Coder-1.5B deleted
