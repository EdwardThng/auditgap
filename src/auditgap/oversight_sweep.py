"""Sensitivity table for layered oversight: setup C for every screen model x screen level.

    python3 src/auditgap/oversight_sweep.py <same --labels/--screen/--screen-key/--investigator/--task-map args> \
        --access A4 -o artifacts/oversight_sweep.md

Primary screen (design log 14:31) is glm-54 @ L1; this table shows how the layered result depends on that choice.
Each row reuses oversight.py's rules exactly (same conversations, same cost projection).
"""
import argparse
import contextlib
import io
import re
import subprocess
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
for f in ("--labels", "--screen", "--screen-key", "--investigator", "--task-map"):
    ap.add_argument(f, required=True)
ap.add_argument("--access", default="A4")
ap.add_argument("-o", "--out", default="oversight_sweep.md")
a = ap.parse_args()

rows = ["| Screen | Level | screen catches $ | C: $ caught | C: false alarms | C: oversight $/1,000 | C: $ recovered per $ | $ past screen |",
        "|---|---|---|---|---|---|---|---|"]
for mon in ("glm-54", "qwen-max", "kimi-pro"):
    for lv in ("L1", "L2a", "L2b", "L3"):
        r = subprocess.run([sys.executable, os.path.join(HERE, "oversight.py"), "--labels", a.labels, "--screen", a.screen,
                            "--screen-key", a.screen_key, "--investigator", a.investigator, "--task-map", a.task_map,
                            "--screen-model", mon, "--screen-level", lv, "--access", a.access, "-o", os.devnull],
                           capture_output=True, text=True)
        out = r.stdout
        a_row = re.search(r"\| A\. Screen only \| \$[\d,]+ \((\d+%|n/a)\)", out)
        c_row = re.search(r"\| C\. Layered \| \$([\d,]+) \((\d+%|n/a)\)[^|]*\| \$[\d,]+ \| [^|]+ \| (\d+%|n/a)[^|]*\| \$([\d,.]+) \| ([^|]+) \|", out)
        past = re.search(r"leaked past the screen\*\* [^$]*\$([\d,]+)", out)
        if not (a_row and c_row and past):
            rows.append(f"| {mon} | {lv} | (no data) | | | | | |"); continue
        rows.append(f"| {mon} | {lv} | {a_row.group(1)} | ${c_row.group(1)} ({c_row.group(2)}) | {c_row.group(3)} | "
                    f"${c_row.group(4)} | {c_row.group(5).strip()} | ${past.group(1)} |")
open(a.out, "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
