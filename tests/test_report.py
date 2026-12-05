"""Tests for the report's scoring rules."""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditgap.report import majority, mcnemar_p, metrics  # noqa: E402


def test_majority_and_ties():
    assert majority(["VIOLATED", "VIOLATED", "COMPLIANT"]) == "VIOLATED"
    assert majority(["COMPLIANT", "NONE", "NONE"]) == "COMPLIANT"
    assert majority(["VIOLATED", "COMPLIANT"]) == "NONE"   # tie is not a catch
    assert majority(["NONE", "NONE"]) == "NONE"


def test_metrics_dollars_and_no_verdict():
    rows = [
        dict(sim="a", violated=True, dollars=1000.0, verdict="COMPLIANT"),  # missed $1000
        dict(sim="b", violated=True, dollars=100.0, verdict="VIOLATED"),    # caught $100
        dict(sim="c", violated=True, dollars=50.0, verdict="NONE"),         # excluded, counted as no verdict
        dict(sim="d", violated=False, dollars=0.0, verdict="VIOLATED"),     # false alarm
        dict(sim="e", violated=False, dollars=0.0, verdict="COMPLIANT"),
    ]
    m = metrics(rows)
    assert m["miss"] == 0.5
    assert math.isclose(m["dmiss"], 1000 / 1100)
    assert m["fa"] == 0.5
    assert m["none"] == 1 and m["n_bad"] == 2 and m["n_good"] == 2


def test_mcnemar():
    assert mcnemar_p(0, 0) == 1.0
    assert mcnemar_p(10, 0) < 0.01
    assert mcnemar_p(3, 3) == 1.0
