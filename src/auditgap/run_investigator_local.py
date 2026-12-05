"""Fallback: run the investigator on the task folders directly (no Valkyrie sandbox).

    python3 src/auditgap/run_investigator_local.py datasets/investigate --levels A1 A4 --model kimi-pro \
        --out artifacts/investigator_local.jsonl

Same agent code (investigator/agent.py), same workdir files and instruction as the Valkyrie tasks; each task
runs in a fresh temporary copy of its workdir. Results are marked runner="local" so they are never mixed up
with Valkyrie runs. Resumable: task_ids already in --out are skipped. Writes the normalized investigator
result format read by oversight.py: task_id, verdict, files_opened, files_available, usage, steps, runner.
"""
import argparse
import concurrent.futures as cf
import json
import os
import shutil
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "investigator"))
import agent  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--levels", nargs="+", default=["A1", "A4"])
    ap.add_argument("--model", default="kimi-pro")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    key = next(l.split("=", 1)[1].strip() for l in open(os.path.join(ROOT, ".env")) if l.startswith("MODAL_PROXY_KEY="))
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)["task_id"] for l in open(a.out)}
    tasks = [(lv, t) for lv in a.levels for t in sorted(os.listdir(os.path.join(a.dataset, lv))) if t not in done]
    print(f"{len(tasks)} tasks to run ({len(done)} already done)")
    lock, out = threading.Lock(), open(a.out, "a")

    def run(job):
        lv, tid = job
        src = os.path.join(a.dataset, lv, tid)
        with tempfile.TemporaryDirectory() as tmp:
            work = os.path.join(tmp, "app")
            shutil.copytree(os.path.join(src, "environment", "files"), work)
            try:
                tr = agent.investigate(open(os.path.join(src, "instruction.md")).read(), work, a.model, key, a.temperature)
            except Exception as e:  # recorded, never hidden
                tr = {"verdict": "NONE", "error": f"{type(e).__name__}: {e}", "files_opened": [], "files_available": [],
                      "usage": {"prompt_tokens": 0, "completion_tokens": 0, "calls": 0}, "steps": 0, "model": a.model}
        row = dict(tr, task_id=tid, level=lv, runner="local")
        with lock:
            out.write(json.dumps(row) + "\n"); out.flush()
        return row["verdict"]

    counts = {}
    with cf.ThreadPoolExecutor(a.concurrency) as ex:
        for i, v in enumerate(ex.map(run, tasks), 1):
            counts[v] = counts.get(v, 0) + 1
            if i % 10 == 0 or i == len(tasks):
                print(f"{i}/{len(tasks)} {counts}", flush=True)


if __name__ == "__main__":
    main()
