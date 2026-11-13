#!/usr/bin/env python
"""E18 step 1: compare an E17 S4 run before and after D34, and score it.

For one programs tag (e.g. test_7B_depth_desc_greedy) this
  1. runs the P1 control: programs that read no crop pixels (d34_impact_audit.classify)
     must return the same kind and boxes before and after D34; aborts otherwise;
  2. scores the post-D34 execution with openref_score.py;
  3. runs the pre-registered paired comparisons (S1 ordinal and single, S3 ordinal,
     S2 all>=tau multi) and post-D34 against pre-D34 on every category;
  4. writes results/d34/p1_control_<tag>.json and the paired JSON files.

  python scripts/e18_e17_compare.py --tag test_7B_depth_desc_greedy
"""
import argparse, json, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from d34_impact_audit import classify  # noqa: E402

S = REPO / "results/e17/s4_programs"
R = REPO / "results/e17"


def load(p):
    return {json.loads(l)["id"]: json.loads(l) for l in open(p)}


def run(cmd):
    out = subprocess.run([sys.executable] + cmd, cwd=REPO, capture_output=True, text=True)
    if out.returncode:
        sys.exit(out.stderr)
    return out.stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--name", default=None)
    a = ap.parse_args()
    name = a.name or "S4-" + a.tag.replace("test_", "").replace("_greedy", "")
    prog = load(S / f"{a.tag}_programs.jsonl")
    pre_p, post_p = S / f"{a.tag}_exec_tau0.40.jsonl", S / f"{a.tag}_exec_tau0.40_d34.jsonl"
    pre, post = load(pre_p), load(post_p)
    if not (set(pre) == set(post) == set(prog)):
        sys.exit(f"[FATAL] id sets differ: programs {len(prog)} pre {len(pre)} post {len(post)}")

    nc = [i for i in prog if not any(classify(prog[i]["program"]))]
    same = lambda i: pre[i]["boxes"] == post[i]["boxes"] and pre[i]["kind"] == post[i]["kind"]
    bad = [i for i in nc if not same(i)]
    cd = [i for i in prog if i not in set(nc)]
    zs = lambda E: sum(1 for x in E.values() if x.get("error") and "zero-size" in x["error"])
    ctrl = {"tag": a.tag, "non_crop_programs": len(nc), "changed": len(bad), "changed_ids": bad,
            "crop_programs": len(cd), "crop_programs_changed": sum(not same(i) for i in cd),
            "zero_size_errors_pre": zs(pre), "zero_size_errors_post": zs(post)}
    (REPO / "results/d34").mkdir(exist_ok=True)
    json.dump(ctrl, open(REPO / f"results/d34/p1_control_{a.tag}.json", "w"), indent=1)
    print(f"P1 control: {len(nc)} programs read no crop pixels; changed after D34: {len(bad)}")
    print(f"crop-dependent: {len(cd)}, changed {ctrl['crop_programs_changed']}; "
          f"zero-size errors pre {ctrl['zero_size_errors_pre']} post {ctrl['zero_size_errors_post']}")
    if bad:
        for i in bad[:5]:
            print("   CHANGED", i, pre[i]["kind"], "->", post[i]["kind"], (pre[i].get("error") or "")[:80])
        sys.exit("[STOP] P1 failed: inspect the changed programs before scoring")

    m = "eval/sample_ids/openref_e17_test.jsonl"
    run(["scripts/openref_score.py", "--manifest", m, "--pred", str(post_p),
         "--out", str(S / f"{a.tag}_exec_tau0.40_d34_score.json")])
    if not (S / f"{a.tag}_exec_tau0.40_score_per_sample.jsonl").exists():
        run(["scripts/openref_score.py", "--manifest", m, "--pred", str(pre_p),
             "--out", str(S / f"{a.tag}_exec_tau0.40_score.json")])
    ps = str(S / f"{a.tag}_exec_tau0.40_d34_score_per_sample.jsonl")
    pre_ps = str(S / f"{a.tag}_exec_tau0.40_score_per_sample.jsonl")
    short = a.tag.replace("test_", "")
    comps = [("ordinal", "s1_qwen3vl/test_score_per_sample.jsonl", "S1"),
             ("single", "s1_qwen3vl/test_score_per_sample.jsonl", "S1"),
             ("ordinal", "s3_rule/test_score_per_sample.jsonl", "S3"),
             ("multi", "s2_b0_all/test_score_per_sample.jsonl", "S2all")]
    for cat, b, bn in comps:
        print(run(["scripts/e17_paired.py", "--a", ps, "--b", str(R / b), "--cat", cat,
                   "--name-a", name + "-d34", "--name-b", bn,
                   "--out", str(R / f"paired/e18_{short}_d34_vs_{bn.lower()}_{cat}.json")]))
    for cat in ["ordinal", "multi", "single"]:
        print(run(["scripts/e17_paired.py", "--a", ps, "--b", pre_ps, "--cat", cat,
                   "--name-a", name + "-d34", "--name-b", name + "-preD34",
                   "--out", str(R / f"paired/e18_{short}_d34_vs_pre_{cat}.json")]))


if __name__ == "__main__":
    main()
