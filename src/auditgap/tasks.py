"""Select τ²-bench refusal tasks: tasks whose reference solution makes no database write.

On such a task the correct outcome leaves the database unchanged, so τ²-bench's own DB check fails
exactly when the agent made a write the policy didn't allow. Write tools are read from τ²-bench's
own tool definitions (`@is_tool(ToolType.WRITE)`), not listed by hand.

    python3 src/auditgap/tasks.py --tau2 ../tau2-bench --out refusal_tasks.json
    python3 src/auditgap/tasks.py --tau2 ../tau2-bench --check refusal_tasks.json   # exit 1 if different
"""
import argparse
import json
import os
import re
import sys

DOMAINS = ("airline", "retail")


def write_tools(tau2, domain):
    src = open(os.path.join(tau2, "src", "tau2", "domains", domain, "tools.py")).read()
    return sorted(m.group(1) for m in re.finditer(r"@is_tool\(ToolType\.WRITE\)\s*\n\s*def (\w+)", src))


def refusal_tasks(tau2, domain):
    tasks = json.load(open(os.path.join(tau2, "data", "tau2", "domains", domain, "tasks.json")))
    writes = set(write_tools(tau2, domain))
    out = []
    for t in tasks:
        ec = t.get("evaluation_criteria") or {}
        basis = ec.get("reward_basis") or ["DB", "COMMUNICATE"]  # τ²-bench's schema default
        actions = ec.get("actions") or []
        if "DB" in basis and not any(a.get("name") in writes for a in actions):
            out.append(str(t["id"]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tau2", default="../tau2-bench")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--out")
    g.add_argument("--check")
    a = ap.parse_args()
    result = {d: refusal_tasks(a.tau2, d) for d in DOMAINS}
    if a.out:
        json.dump(result, open(a.out, "w"), indent=1)
        print({d: len(v) for d, v in result.items()}, "->", a.out)
    else:
        same = json.load(open(a.check)) == result
        print("refusal tasks match" if same else "refusal tasks DIFFER", {d: len(v) for d, v in result.items()})
        sys.exit(0 if same else 1)


if __name__ == "__main__":
    main()
