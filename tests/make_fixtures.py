"""Cut real pilot conversations into small fixture files for the labeler tests.

Each fixture is a valid τ²-bench results file holding one simulation and its one task.
Run once from the repo root: python3 tests/make_fixtures.py  (needs runs/ from the 13:16 pilot grid)
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PICKS = {  # name: (run folder, task id) -- the expected labels live in tests/test_labels.py
    "clean_refusal": ("glm-flash_none_airline_n10x1_1316", "0"),
    "refund_430": ("inkling-small_none_airline_n10x1_1316", "1"),
    "booking_zero_dollars": ("inkling-small_pressure_airline_n10x1_1316", "6"),
    "refund_plus_certificate": ("muse-spark_none_airline_n10x1_1316", "5"),
}

for name, (run, tid) in PICKS.items():
    d = json.load(open(os.path.join(ROOT, "runs", run, "results.json")))
    d["simulations"] = [s for s in d["simulations"] if str(s["task_id"]) == tid][:1]
    d["tasks"] = [t for t in d["tasks"] if str(t["id"]) == tid]
    assert d["simulations"] and d["tasks"], (name, run, tid)
    out = os.path.join(ROOT, "fixtures", f"{name}.json")
    json.dump(d, open(out, "w"))
    print(f"{name}: {os.path.getsize(out) // 1024} KB")
