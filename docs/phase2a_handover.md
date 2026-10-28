# Phase 2A Handover

Written: 2026-10-28, end of day 1 of Week 3.
Status: in progress. Setup and documentation complete; wrapper work not started.
Repository: github.com/mdhumayun7/spec-guard, main at c7741d6, all work pushed.
Executing code: vipergpt_repro in ~/hpc-prog/humayun/vipergpt (see D28 below).

## 1. What was completed

Modern weights downloaded to /home/mazaveri/hf_cache, all verified complete
with no partial files:

| Model | HF ID | Size |
|---|---|---|
| SAM 3.1 | facebook/sam3.1 | 3.3 GB |
| SigLIP 2 So400m patch14-384 | google/siglip2-so400m-patch14-384 | 4.3 GB |
| Depth Anything V2 Large | depth-anything/Depth-Anything-V2-Large-hf | 1.3 GB |
| Qwen3-VL-8B-Instruct | Qwen/Qwen3-VL-8B-Instruct | 17 GB |

Licences verified from the downloaded repositories or model cards: SAM 3.1
under the SAM License of 19 November 2025 (gated, not OSI); SigLIP 2 and
Qwen3-VL-8B under Apache 2.0; Depth Anything V2 Large under CC-BY-NC-4.0.
Three entries in the earlier expectations table were wrong and are corrected.

Storage: OpenCoder-8B-Instruct removed (15 GB, never run in Phase 1). Quota
472G of 500G used, about 28 GB free. Only models belonging to this project are
removed; the cache is shared with another user of the account.

Deviations D25 (SAM 3.1), D26 (depth model, with a revision), D27 (Yi reduced
grid in E7). Four decisions recorded. E7 pre-registered in docs/experiments.md
with three hypotheses, each with a falsifier.

## 2. Two findings that change the plan

Both came from the E7 migration control and were not anticipated.

Generation is not deterministic at temperature 0. Across three runs of the same
prompt, model, decoding settings and shard count on the same day, 10 to 13
percent of generated programs differ (RefCOCO+ pairwise: 58, 65, 51 of 500).
This matches He and Thinking Machines Lab, "Defeating Nondeterminism in LLM
Inference" (September 2025): kernels that are not batch-invariant make one
element's result depend on the rest of the batch, and temperature 0 removes
only sampling randomness. Batch-invariant kernels exist as a vLLM proof of
concept and are not available in the HuggingFace generate path used here.

Execution is deterministic, but the executor has changed. The August 2026 C4
RefCOCO+ programs, re-executed unchanged on today's code, give 47 / 21.28,
453 / 39.29, overall 37.60, bit-identical across two jobs on two nodes. The
archived August execution of the same programs gave 47 / 19.15, 453 / 37.09,
overall 35.40. The 2.2 point difference is a code difference, not noise; the
depth API, GLIP score and D12 work all postdate August.

Consequence: the archived Phase 1 tables do not reproduce under today's code.

## 3. Open decision for the supervisor

A. Re-run the legacy stack under today's code and refresh the Phase 1 tables.
   Clean comparison in E7; costs the full C1 to C5 grid again.
B. Keep the archived tables as the Phase 1 record and make E7 self-contained,
   running both stacks under today's code, stating the provenance of every
   number in the paper. Cheaper; requires explicit disclosure.

No table is changed and no number is reported until this is decided. This joins
the two open questions already with the supervisor: final submission date and
official dissertation topic.

## 4. Next actions, in order

1. Measure the accuracy-level spread of generation variance: execute the two
   remaining RefCOCO+ generation runs and report the three accuracies as a
   band. Pre-register the band before it is used to judge any gap.
2. Resolve the A or B decision above.
3. Record D28, covering both the repository migration and the requirement that
   every reported gap be compared against the measured generation variance.
4. Write tools/modern wrappers: depth first (model_name switch only, the
   existing MiDaS wrapper handles the rest), then SAM 3.1, then SigLIP 2.
5. Before any modern number: measure how much of any accuracy change comes
   from converting SAM masks to boxes rather than from detection quality.
6. Build the per-job GPU memory logger before the first E7 job, or the memory
   column in the Phase 2A deliverable cannot be filled without re-running.

## 5. Practical notes

The SLURM account is shared. Two jobs were cancelled externally after about 11
minutes each with no error and no limit reached. Job names now carry a hum_
prefix. The two-job queue limit applies to both users together.

The Hugging Face stored login belongs to the other user. Downloads are made by
exporting HF_TOKEN for the session only, so that stored login is not
overwritten. The token must be re-exported in each new shell.

depth_anything_3 cannot be installed into glip_env: it resolves torch 2.14.1
against the pinned 2.1.2 that the GLIP fork requires. This is why Depth
Anything V2 was adopted (D26 revision). A pip freeze backup of glip_env is at
~/glip_env_backup_20261028.txt.
