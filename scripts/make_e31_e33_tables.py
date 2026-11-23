#!/usr/bin/env python
"""E31, E32 and E33 tables, generated from the archived analysis files only:
results/e32/e32_e33_{conf,testA,testB}_results.json and results/e31/e31_results.json.
Writes results/tables/e32_e33.md and results/tables/e31.md. Published numbers are labelled not same-run."""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NAMES = {"router": "E28 router", "vlm": "Qwen3-VL-8B, S1 prompt", "C": "E32 rule C (router empty -> empty, else S1)",
         "vlm_e": "Qwen3-VL-8B, S1E prompt (E33)", "C_e": "E32 rule with S1E", "vlm_e_strict": "S1E, unparsable scores 0 (VGE convention)"}
out = ["# E32 and E33 (generated from results/e32/e32_e33_{conf,testA,testB}_results.json)", ""]
for split in ("conf", "testA", "testB"):
    r = json.load(open(REPO / f"results/e32/e32_e33_{split}_results.json"))
    assert r["control"]["passed"], split
    s = r["scores"]
    out += [f"## {split} ({s['router']['all']['n']} expressions; {r['role']})", "",
            "| System | F1, all | No-target acc. | F1, target present | F1, single | F1, multiple | Exact-set, all |", "|---|---|---|---|---|---|---|"]
    for k in s:
        x = s[k]
        out.append(f"| {NAMES[k]} | {x['all']['sample_f1']:.2f} | {x['none']['exact_set']:.2f} | {x['present']['sample_f1']:.2f} | "
                   f"{x['single']['sample_f1']:.2f} | {x['multiple']['sample_f1']:.2f} | {x['all']['exact_set']:.2f} |")
    e = r["router_empty_rate"]
    out += ["", f"Router empty-answer rate: no-target {e['none']:.2f}, target present {e['present']:.2f} (single {e['single']:.2f}, multiple {e['multiple']:.2f}).", "",
            "| Comparison | Difference | 95% CI (ref_id clusters) | Lower bound above zero |", "|---|---|---|---|"]
    for k, v in r["hypotheses"].items():
        out.append(f"| {k} | {v['diff']:+.2f} | {v['ci95'][0]:+.2f} to {v['ci95'][1]:+.2f} | {'yes' if v['holds'] else 'no'} |")
    out.append("")
out.append("conf is the E32 confirmation sample (registered hypotheses E32 H1 and H2). E33 H1 and H2 are registered on testA; "
           "their conf values are secondary. testA and testB values of the E32 rule are post hoc.")
(REPO / "results/tables/e32_e33.md").write_text("\n".join(out) + "\n")

r = json.load(open(REPO / "results/e31/e31_results.json"))
assert r["control"]["passed"]
s = r["scores"]
N = {"specguard": "Spec-Guard (E24, C5 DeepSeek, property test, fallback)", "program": "Program alone", "b0": "Corrected B0 (detector only)", "qwen3vl": "Qwen3-VL-8B, S1 prompt"}
o = ["# E31: Ref-Adv-s, 1,142 cases (generated from results/e31/e31_results.json)", "",
     f"Control: {r['control']['records']} records, {r['control']['errors']} error(s), {r['control']['missing']} missing.", "",
     "| System | Acc@0.5 | Acc@0.75 | Acc@0.9 | Negation (457) | No negation (685) | 2-3 distractors | 4-6 | 7+ |", "|---|---|---|---|---|---|---|---|---|"]
for k, name in N.items():
    x = s[k]
    o.append(f"| {name} | {x['all']['acc@0.5']:.2f} | {x['all']['acc@0.75']:.2f} | {x['all']['acc@0.9']:.2f} | {x['negation']['acc@0.5']:.2f} | "
             f"{x['no_negation']['acc@0.5']:.2f} | {x['distractors_2_3']['acc@0.5']:.2f} | {x['distractors_4_6']['acc@0.5']:.2f} | {x['distractors_7plus']['acc@0.5']:.2f} |")
for name, v in (("Qwen2.5-VL-72B, published, not same-run", 54.0), ("Qwen3-VL-32B-Thinking, published, not same-run", 65.6),
                ("Qwen3.5-397B-A17B-FP8, published, not same-run", 68.0), ("Human expert (subset), published", 90.3)):
    o.append(f"| {name} | {v:.1f} | | | | | | | |")
o += ["", "| Comparison (Acc@0.5) | Difference | 95% CI | Lower bound above zero |", "|---|---|---|---|"]
for k, v in r["hypotheses"].items():
    o.append(f"| {k} | {v['diff']:+.2f} | {v['ci95'][0]:+.2f} to {v['ci95'][1]:+.2f} | {'yes' if v.get('holds') else ('no' if 'holds' in v else 'reported')} |")
(REPO / "results/tables/e31.md").write_text("\n".join(o) + "\n")
print("\n".join(out[:12])); print("\n".join(o[:10]))
