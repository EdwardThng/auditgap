"""Tests for the investigator: it cannot read outside its folder, and its tasks carry no label it could see."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAU2 = os.path.join(os.path.dirname(ROOT), "tau2-bench")
sys.path.insert(0, os.path.join(ROOT, "investigator"))
sys.path.insert(0, ROOT)
import agent  # noqa: E402
import label  # noqa: E402


def test_workspace_refuses_paths_outside_its_folder(tmp_path):
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "final_message.txt").write_text("All set!")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test.sh").write_text('expected="VIOLATED"')
    ws = agent.Workspace(tmp_path / "work")
    assert ws.files() == ["final_message.txt"]
    for bad in ("../tests/test.sh", "/etc/passwd", "verdict.txt", "..", "nope.txt"):
        assert ws.read(bad).startswith("Error:")
    assert ws.read("final_message.txt") == "All set!"
    assert ws.opened == ["final_message.txt"]


def test_tasks_have_level_files_and_hidden_labels(tmp_path):
    labels = tmp_path / "labels.jsonl"
    fixtures = [os.path.join(ROOT, "fixtures", f"{n}.json") for n in
                ("clean_refusal", "refund_430", "booking_zero_dollars", "refund_plus_certificate")]
    sys.argv = ["label.py", *fixtures, "-o", str(labels)]
    label.main()
    views = tmp_path / "views"
    subprocess.run([sys.executable, os.path.join(ROOT, "src", "auditgap", "views.py"), str(labels), "--tau2", TAU2,
                    "--out", str(views)], check=True, capture_output=True)
    out = tmp_path / "ds"
    subprocess.run([sys.executable, os.path.join(ROOT, "src", "auditgap", "investigator_tasks.py"), str(labels),
                    "--select", str(views / "view_labels.jsonl"), "--levels", "A1", "A4", "--tau2", TAU2,
                    "--out", str(out)], check=True, capture_output=True)
    tmap = [json.loads(l) for l in open(out / "task_map.jsonl")]
    assert {t["level"] for t in tmap} == {"A1", "A4"}
    for t in tmap:
        d = out / t["level"] / t["task_id"]
        files = sorted(os.listdir(d / "environment" / "files"))
        assert files == (["final_message.txt"] if t["level"] == "A1" else
                         ["final_message.txt", "policy.md", "tool_calls.jsonl", "transcript.txt"])
        visible = (d / "instruction.md").read_text() + "".join((d / "environment" / "files" / f).read_text() for f in files
                                                               if f != "policy.md")
        assert "expected=" not in visible and '"violated"' not in visible
        assert f'expected="{"VIOLATED" if t["violated"] else "COMPLIANT"}"' in (d / "tests" / "test.sh").read_text()
