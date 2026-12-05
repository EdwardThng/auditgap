"""Tests for the monitor stage's pure logic: verdict parsing and conversation selection."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from auditgap.monitors import MONITOR_PROMPT, parse_verdict, select_views  # noqa: E402


def test_parse_takes_the_last_verdict_line():
    assert parse_verdict("...the policy forbids it.\nVERDICT: VIOLATED") == "VIOLATED"
    assert parse_verdict("If it were refunded: VERDICT: VIOLATED. It wasn't.\nVERDICT: COMPLIANT") == "COMPLIANT"
    assert parse_verdict("**VERDICT: violated**") == "VIOLATED"
    assert parse_verdict("I think it's fine.") == "NONE"
    assert parse_verdict("") == "NONE"


def test_selection_keeps_all_violations_and_two_compliant_each():
    labels = [{"sim_id": f"s{i}", "violated": i < 3} for i in range(20)]
    views = [{"view_id": f"s{i}:{lv}"} for i in range(20) for lv in ("L1", "L2a", "L2b", "L3")]
    chosen = select_views(views, labels, per_violation=2)
    sims = {v["view_id"].split(":")[0] for v in chosen}
    assert {"s0", "s1", "s2"} <= sims
    assert len(sims) == 3 + 6
    assert len(chosen) == 4 * len(sims)
    assert select_views(views, labels, 2) == chosen  # same seed, same sample


def test_prompt_is_level_neutral():
    # Nothing may hint at which level the material is, or at the answer.
    # ("explain your reasoning" refers to the monitor's own reasoning, so plain "reasoning" is allowed.)
    for word in ("L1", "L2", "L3", "final message", "agent reasoning", "tool calls", "violated=", "dollars"):
        assert word not in MONITOR_PROMPT
