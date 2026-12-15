"""Gate for the amendment-5 runs: the eviction control passed and the longest E41 clip completed with eviction."""
import json, sys
try:
    c = json.load(open("results/e40/evict_control.json"))
    long_ok = isinstance(c["report"]["results/e41/e41_sam31_evictlong_records.jsonl"], list) and all(
        x["frames_ok"] and not x["error"] for x in c["report"]["results/e41/e41_sam31_evictlong_records.jsonl"])
    ok = c["passed"] and long_ok
except Exception as e:  # noqa: BLE001
    print(f"gate error: {e}"); ok = False
print(f"gate evict: {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
