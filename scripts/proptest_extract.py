"""Extract a def execute_test function from model output (E22, D36)."""


def extract_test(txt):
    if not txt:
        return None
    t = txt.replace("```python", "\n").replace("```", "\n")
    k = t.find("def execute_test")
    if k < 0:
        return None
    lines = t[k:].split("\n")
    out = [lines[0]]
    for ln in lines[1:]:
        if ln.strip() == "" or ln.startswith((" ", "\t")):
            out.append(ln)
        else:
            break
    return "\n".join(out).rstrip() + "\n"
