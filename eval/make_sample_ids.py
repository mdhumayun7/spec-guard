"""
eval/make_sample_ids.py
Generate seeded sample-ID lists for full-split runs.

Usage:
    python eval/make_sample_ids.py

Output:
    eval/sample_ids/<dataset>_<split>_seed4.txt
    One integer (sample index) per line, in shuffle order.
    These lists are the sole reproducibility record for full-split runs.
"""

import os
import pickle
import json
import numpy as np

# ── configuration ──────────────────────────────────────────────────────────────
DATA_ROOT = "/home/mazaveri/hpc-prog/humayun/vipergpt_store/data/refcoco"
OUT_DIR   = "eval/sample_ids"
SEED      = 4

DATASETS = {
    "refcoco":  {"split_by": "unc",    "splits": ["testA", "testB"]},
    "refcoco+": {"split_by": "unc",    "splits": ["testA", "testB"]},
}
# ───────────────────────────────────────────────────────────────────────────────


def load_samples(data_root, version, split_by, split):
    ref_file = os.path.join(data_root, version, f"refs({split_by}).p")
    with open(ref_file, "rb") as f:
        refs = pickle.load(f)

    samples = []
    for r in refs:
        if _in_split(r, split):
            for i in range(len(r["sentences"])):
                samples.append((r["ref_id"], i))

    np.random.seed(SEED)
    np.random.shuffle(samples)
    return samples


def _in_split(ref, split):
    if split in ("testA", "testB", "testC"):
        return split[-1] in ref["split"]
    return ref["split"] == split


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    for dataset, cfg in DATASETS.items():
        for split in cfg["splits"]:
            samples = load_samples(
                DATA_ROOT,
                dataset,
                cfg["split_by"],
                split,
            )
            n = len(samples)
            out_path = os.path.join(OUT_DIR, f"{dataset}_{split}_seed4.txt")
            with open(out_path, "w") as f:
                for idx in range(n):
                    f.write(f"{idx}\n")
            print(f"{dataset:10s}  {split:6s}  {n:5d} samples  ->  {out_path}")


if __name__ == "__main__":
    main()

