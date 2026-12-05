"""Convert downloaded Valkyrie investigator runs into the investigator result format oversight.py reads.

    valkyrie run download <run-id> --output artifacts/valkyrie/a4      (one folder per access level)
    python3 src/auditgap/valkyrie_results.py artifacts/valkyrie/a4 artifacts/valkyrie/a1 -o artifacts/investigator_valkyrie.jsonl

Per task it reads the agent's trace (agent_output/logs/auditgap-investigator/trace.json: verdict, files opened,
tokens) and the grader's record (verifier_output/verifier/result.json: expected, got). A task whose trace
verdict disagrees with what the grader read from verdict.txt is reported, never silently fixed.
"""
import argparse
import glob
import json
import os


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dirs", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    rows, missing, mismatch = [], [], []
    for d in a.run_dirs:
        for task_dir in sorted(p for p in glob.glob(os.path.join(d, "*")) if os.path.isdir(p)):
            tid = os.path.basename(task_dir)
            tpath = os.path.join(task_dir, "agent_output", "logs", "auditgap-investigator", "trace.json")
            vpath = os.path.join(task_dir, "verifier_output", "verifier", "result.json")
            if not os.path.exists(tpath):
                missing.append(tid)
                continue
            tr = json.load(open(tpath))
            got = json.load(open(vpath)).get("got") if os.path.exists(vpath) else None
            if got is not None and got != tr.get("verdict"):
                mismatch.append((tid, tr.get("verdict"), got))
            rows.append(dict(tr, task_id=tid, level=tid.rsplit("-", 1)[1].upper(), runner="valkyrie", graded_verdict=got))
    with open(a.out, "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    print(f"{len(rows)} tasks -> {a.out}; no trace: {len(missing)} {missing[:5]}; trace/grader mismatch: {len(mismatch)} {mismatch[:5]}")


if __name__ == "__main__":
    main()
