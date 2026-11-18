"""Phase 2B unseen-val table (E21, G4-full, E22), generated only from archived JSON.
Cross-checks that shared quantities agree across the three result files before writing."""
import json
from pathlib import Path

e21 = json.load(open("results/e21/e21_results.json"))
g4 = json.load(open("results/e21/g4full.json"))
e22 = json.load(open("results/e22/e22_results.json"))
SPLITS = [("refcoco", "RefCOCO val"), ("refcoco+", "RefCOCO+ val")]

checks = 0
for s, _ in SPLITS:
    a, g, p = e21[s], g4[s], e22[s]
    assert a["n"] == g["n"] == p["n"], s; checks += 1
    assert a["acc_program"] == g["acc_program"] == p["acc"]["program"], s; checks += 1
    assert a["acc_b0"] == g["acc_b0"] == p["acc"]["b0"], s; checks += 1
    assert a["acc_routed"] == p["acc"]["e21_rule"], s; checks += 1
    assert a["whole_image_returns"] == p["whole_image_returns"] == g["reasons"]["whole image"], s; checks += 1

def ci(t):
    return f"{t[0]:+.2f} ({t[1]:+.2f}, {t[2]:+.2f})"

def f2(x):
    return f"{x:.2f}"

acc_hdr = ["Split", "n", "Program", "G4 whole-image rule (E21)", "G4 full", "PropTest-style (E22)",
           "Rule and PropTest", "Corrected B0"]
acc_rows, dif_rows = [], []
for s, name in SPLITS:
    a, g, p = e21[s], g4[s], e22[s]
    acc_rows.append([name, f"{a['n']:,}", f2(a["acc_program"]), f2(a["acc_routed"]), f2(g["acc_g4"]),
                     f2(p["acc"]["proptest"]), f2(p["acc"]["both"]), f2(a["acc_b0"])])
    dif_rows.append([name, ci(a["routed_minus_program"]), ci(a["routed_minus_b0"]), ci(g["g4_minus_b0"]),
                     ci(p["proptest_minus_b0"]), ci(p["rule_minus_proptest"]), ci(p["both_minus_b0"])])
dif_hdr = ["Split", "Rule - program", "Rule - B0", "G4 full - B0", "PropTest - B0", "Rule - PropTest",
           "Both - B0 (descriptive)"]

def md(h, rows):
    return "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(r) + " |" for r in rows])

def tex(h, rows, cap, lab):
    esc = lambda x: x.replace("%", r"\%")
    body = "\n".join(" & ".join(esc(c) for c in r) + r" \\" for r in rows)
    return (r"\begin{table}[t]\centering\small" + "\n" + r"\caption{" + cap + "}\\label{" + lab + "}\n"
            + r"\begin{tabular}{l" + "r" * (len(h) - 1) + "}\n\\toprule\n" + " & ".join(h) + r" \\" + "\n\\midrule\n"
            + body + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")

note = ("Accuracy at IoU 0.5 on unseen val splits, fresh C5-DeepSeek programs, modern stack after D34. "
        "Intervals: 95 percent ref_id cluster bootstrap, 10,000 draws. E21 and E22 hypotheses were registered "
        "before execution; G4 full and the combination are pre-specified and descriptive. "
        "Sources: results/e21/e21_results.json, results/e21/g4full.json, results/e22/e22_results.json.")
out = Path("results/tables")
(out / "phase2b_val.md").write_text("# Phase 2B unseen-val results\n\n" + md(acc_hdr, acc_rows) + "\n\n"
                                    + md(dif_hdr, dif_rows) + "\n\n" + note + "\n")
(out / "phase2b_val.tex").write_text(
    tex(acc_hdr, acc_rows, "Accuracy on unseen val splits. " + note, "tab:val_acc")
    + "\n" + tex(dif_hdr, dif_rows, "Paired differences with 95\\% cluster-bootstrap intervals.", "tab:val_diff"))
print(f"cross-checks passed: {checks}")
print((out / "phase2b_val.md").read_text())
