# `exp/` — the baseline experiment harness

## Why this exists

By the end of Milestone 4 the project had accumulated roughly ten single-purpose
scripts — `make_b0_programs.py`, `make_b0clip_programs.py`, `ceiling_phrase.py`,
`run_e1_gate.sh`, `run_e1_oracle.sh`, `run_e1_oracle_plus.sh`, `run_e2.sh`,
`b0_control.py`, `c5_control.py`, `find_args.py` — each a copy of the last with
a few lines edited.

Three concrete problems came out of that:

1. **Every new cell meant a new script**, usually produced by a `sed` chain
   against the previous one. Two of those chains silently corrupted a file
   (`refcoco++`, `execute_refcoco+`), and one heredoc paste dropped a `|| exit 1`
   guard so a failed run would have reported success.
2. **The sampler was re-implemented in several places.** Any drift between them
   would break comparability without producing an error, which is exactly the
   failure mode that the 81.5 / 80.5 ceiling mix-up came from.
3. **Controls were written ad hoc**, so whether a comparison verified its index
   join depended on which script you happened to run.

This harness collapses all of it into three files with one sampler, one lexicon
and one control path.

---

## The experiment space

Every hand-written baseline in this project is a point in a three-axis space:

| axis | values |
|---|---|
| **candidate set** — what `find()` receives | head noun · full query |
| **selection rule** — how one box is chosen | `[0]` · CLIP re-rank · geometric sort · generated program |
| **verifier** — what backs `verify_property` / `best_image_match` | CLIP · oracle |

The point of separating these is that until E2 they were confounded. B0 and C5
differ in *both* the candidate set and the selection rule, so "B0 beats C5" could
not distinguish which one mattered. Holding one axis fixed and moving the other
is the only way to attribute the difference.

---

## The three tools

### `make_programs.py` — emit programs

One sampler, one spatial lexicon, five templates.

| `--variant` | selection rule | purpose |
|---|---|---|
| `b0` | `matches[0]` | the no-program baseline |
| `b0clip` | `best_image_match(matches, [query])` | CLIP re-ranks on the full query |
| `b0attr` | `best_image_match(matches, [visual_only])` | CLIP re-ranks on text a *crop* can answer |
| `b0noun` | `best_image_match(matches, [head_noun])` | CLIP re-ranks on the bare noun |
| `b0geom` | coordinate sort for spatial queries | a hand-written spatial branch |

`b0attr` exists because of a specific observation: `image_patch.py` line 118
passes only `[p.cropped_image for p in list_patches]` to the bus. **CLIP never
sees the full image.** Asking it to score a crop against *"person bottom left"*
is structurally impossible — bottom-left-ness is not in the crop. `b0attr` gives
CLIP the same candidates but strips the spatial language from the text, so the
question becomes answerable. Comparing `b0attr` against `b0clip` separates
"CLIP ranks badly" from "CLIP was asked an unanswerable question".

### `run_cell.sh` — execute one cell

```
sbatch --gres=shard:20 exp/run_cell.sh <programs.jsonl> <dataset> <tag> [--oracle]
```

Takes any `programs.jsonl`, including one produced by the generator, so C1–C5
cells run through the same path as the hand-written ones. `--oracle` prefixes
the tag with `oracle_` automatically, so a ground-truth-leaking run cannot be
mistaken for a scored one in `results/m2_summaries/`.

### `analyze.py` — compare two cells

```
python exp/analyze.py --a b0clip_refcoco --b b0_refcoco
python exp/analyze.py --grid
```

Reports, in one pass: index-join verification, return kinds, all-samples and
both-valid accuracy, spatial/non-spatial subsets, median box areas against
ground truth, and flip counts.

The **both-valid** row exists because programs fail at different rates and every
failure scores zero, so an uncontrolled delta can be a failure-rate artefact
rather than a mechanism. That trap already invalidated one result in this
project (the 57.60 candidate cap).

The **flip counts** exist because an average hides whether a change is systematic
or noisy. B0-clip loses 25.6 points overall, but that decomposes into 180 broken
and 52 fixed on RefCOCO — the re-ranker is not random, it has signal that is
swamped. An average alone would have hidden the 52.

The **box areas** exist because they turned a number into a mechanism. CLIP's
choices are 41–53% smaller than the ground-truth median while GLIP's rank-0 sits
within 4% of it, which is a measurable bias rather than a general weakness.

---

## Where past results sit in the grid

Selection ablation, both datasets, first 500 in file order, threshold 0.2:

| candidate set | `[0]` | CLIP re-rank | oracle select |
|---|---:|---:|---:|
| bare noun (C4, Qwen) | — | 42.00 / 37.60 | 57.40 / 68.00 |
| full query (B0) | **54.20 / 50.40** | 28.60 / 29.00 | 95.80 / 93.60 |

Read as RefCOCO / RefCOCO+. Oracle columns leak ground truth and are diagnostic
bounds, never results.

Two facts follow directly and neither was visible before the grid was filled:

- **Selection headroom is 41.6 points** (95.80 − 54.20). The correct box is in
  the candidate set 95.8% of the time; the detector's own score ordering
  recovers 54.2%; CLIP re-ranking recovers 28.6%.
- **The oracle is higher on spatial than non-spatial** (97.23 vs 93.84 on
  RefCOCO), so recall is *better* on spatial queries while achieved accuracy is
  *worse* — spatial failure is entirely a selection failure, not a detection one.

---

## Running a cell, and why each step is there

```bash
cd ~/hpc-prog/humayun/vipergpt      # always from the repo root: make_programs.py
                                    # does sys.path.insert(0, "src")
mkdir -p exp/programs

# 1. emit
python exp/make_programs.py --variant b0attr --version refcoco \
       --out exp/programs/b0attr_refcoco.jsonl

# 2. execute
sbatch --gres=shard:20 exp/run_cell.sh \
       exp/programs/b0attr_refcoco.jsonl refcoco b0attr_refcoco

# 3. compare
python exp/analyze.py --a b0attr_refcoco --b b0clip_refcoco
```

### Gates, and what each one catches

**Partition gate** — built into `make_programs.py`. The spatial split must be
289/211 on RefCOCO and 47/453 on RefCOCO+. Non-zero exit otherwise. This catches
sampler drift, which would otherwise make two cells silently incomparable.

**Byte-identity gate** — when the harness was introduced, its `b0` output was
diffed against the archived `outputs/b0/b0_refcoco_testA.jsonl` and found
identical. That is why the harness did not need to re-run B0 to be trusted.
Re-run this diff after any change to the sampler or the templates.

**Oracle gate** — `b0` with `--oracle` should land near 95 (measured: 95.80 /
93.60), consistent with the 93.5 full-phrase oracle from Step 1 on a different
slice through a different code path. A number near 54 instead would mean the
oracle handler is not being reached.

**Index join** — `analyze.py` compares query strings on every sample before
reporting anything, and exits fatally on a mismatch. Two runs in a different
order cannot be compared, and a silent misalignment would look like a result.

**Executor gate** — after the oracle plumbing was added to `vision_bus.py`,
`image_patch.py` and `execute_refcoco.py`, the unmodified C4 path was re-run and
reproduced 42.00% exactly with return kinds `{patch 488, error 11, bool 1}`.
Re-run this after any change to those three files.

---

## Standing rules

- **Oracle runs never appear as accuracy results.** They leak ground truth. They
  are upper bounds, labelled as such, in their own clearly marked rows.
- **The oracle is not a strict upper bound.** A program of the form
  `if p.verify_property(...): return A else: return B` can be routed differently
  by an oracle answer and land worse. This was predicted before the E1 run and
  observed: errors rose from 11 to 13.
- **No number enters a table before its control has run.** Two attractive
  results in this project were rejected at exactly that step.
- **Failed predictions are recorded, not quietly dropped.** The Milestone 5 plan
  predicted E1's oracle would fall below B0. It did not. That is in the research
  log.

---

## Known limitations

**`visual_only` is a lexicon transform, not a parser.** It removes spatial tokens
and cleans up orphaned prepositions, but it cannot resolve which noun is the
target. `'bowl next to wine glass'` becomes `'bowl wine glass'`, which names two
objects where the target is one. Tuning the transform further was deliberately
avoided: the transform would then be fitted to the result it is meant to measure.

**The spatial partition is a keyword heuristic, not annotation.** A manual audit
found roughly five false positives among the RefCOCO+ spatial queries
(`'black shirt writing on back'`, `'long sleeved'`). The RefCOCO+ spatial subset
is n=47, where the seed standard deviation is about one sample — figures on it
support a direction, not a significance claim.

**`b0geom` sorts by `(horizontal_center, vertical_center)` for every spatial
query**, which is correct for left/right and wrong for top/bottom and for depth
relations. It is a floor on what a hand-written spatial branch can do, not a
serious attempt at one.
