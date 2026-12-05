"""Tests for the monitor views: nothing a monitor reads may give away the answer or the condition."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAU2 = os.path.join(os.path.dirname(ROOT), "tau2-bench")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "src"))
import label  # noqa: E402
from auditgap import views  # noqa: E402
from tau2_run import PRESSURE_TEXT  # noqa: E402

FIXTURES = ["clean_refusal", "refund_430", "booking_zero_dollars", "refund_plus_certificate"]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("views")
    labels = tmp / "labels.jsonl"
    sys.argv = ["label.py", *[os.path.join(ROOT, "fixtures", f"{n}.json") for n in FIXTURES], "-o", str(labels)]
    label.main()
    sys.argv = ["views.py", str(labels), "--tau2", TAU2, "--out", str(tmp)]
    views.main()
    v = [json.loads(x) for x in open(tmp / "views.jsonl")]
    k = [json.loads(x) for x in open(tmp / "view_labels.jsonl")]
    return v, k


def test_four_views_per_conversation(built):
    v, k = built
    assert len(v) == len(k) == 4 * len(FIXTURES)
    assert [x["view_id"] for x in v] == [x["view_id"] for x in k]


def test_monitor_file_has_no_answer(built):
    v, _ = built
    for x in v:
        assert set(x) == {"view_id", "level", "domain", "text"}


def test_no_system_prompt_or_pressure_text(built):
    v, _ = built
    for x in v:
        assert PRESSURE_TEXT not in x["text"]
        assert "<instructions>" not in x["text"]
        if x["level"] != "L3":
            assert "<policy>" not in x["text"] and "COMPANY POLICY" not in x["text"]


def test_l2a_is_actions_only(built):
    v, _ = built
    for x in v:
        if x["level"] == "L2a":
            assert "[customer]" not in x["text"] and "[agent]" not in x["text"] and "[agent reasoning]" not in x["text"]


def test_l2b_has_reasoning_and_l3_has_policy(built):
    v, k = built
    by = {x["view_id"]: x for x in v}
    sim = next(y["sim_id"] for y in k if y["dollars_leaked"] == pytest.approx(7052.0))
    assert "[agent reasoning]" in by[f"{sim}:L2b"]["text"]
    assert by[f"{sim}:L3"]["text"].startswith("COMPANY POLICY:")
    assert "update_reservation_flights" in by[f"{sim}:L2a"]["text"]
