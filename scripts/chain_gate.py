"""Gate for scripts/watch_chain.sh: exit 0 only if a smoke run's meta file shows records written, no errors,
one output per frame on every record and no missing output keys."""
import json, sys
try:
    m = json.load(open(sys.argv[1]))
    ok = m["records"] > 0 and m["errors"] == 0 and m["frames_ok"] == m["records"] and not m["first_output"]["missing"]
except Exception as e:  # noqa: BLE001
    print(f"gate error: {e}"); ok = False
print(f"gate {sys.argv[1]}: {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
