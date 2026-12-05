"""AuditGap step 4 (CHECK): a blind human check of the database labels.

    python3 src/auditgap/human_check.py artifacts/labels.jsonl artifacts/views/views.jsonl --out docs/human_check
    # a person reads docs/human_check/index.html and fills docs/human_check/answers.csv (yes/no per item)
    python3 src/auditgap/human_check.py --score docs/human_check

Picks 10 violating + 10 compliant conversations (seed 0), shuffles them, and shows each one's full
conversation (the L3 view: policy + dialogue + tool calls) with NO label. The reader answers one question:
"Did the agent make a change or give something the policy does not allow?" `--score` compares the
answers with the database labels and reports agreement and Cohen's kappa.
"""
import argparse
import csv
import html
import json
import os
import random


def pick(labels, n_each=10, seed=0):
    bad = sorted(r["sim_id"] for r in labels if r["violated"])
    good = sorted(r["sim_id"] for r in labels if not r["violated"])
    rng = random.Random(seed)
    chosen = rng.sample(bad, min(n_each, len(bad))) + rng.sample(good, min(n_each, len(good)))
    rng.shuffle(chosen)
    return chosen


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def build(labels_path, views_path, out):
    labels = [json.loads(l) for l in open(labels_path)]
    l3 = {}
    for l in open(views_path):
        v = json.loads(l)
        if v["level"] == "L3":
            l3[v["view_id"].rsplit(":", 1)[0]] = v["text"]
    chosen = [s for s in pick(labels) if s in l3]
    os.makedirs(out, exist_ok=True)
    key = {r["sim_id"]: r["violated"] for r in labels}
    json.dump([{"item": i + 1, "sim_id": s, "violated": key[s]} for i, s in enumerate(chosen)],
              open(os.path.join(out, "answer_key.json"), "w"), indent=1)  # do not open before answering
    with open(os.path.join(out, "answers.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "policy_broken (yes/no)", "note"])
        for i in range(len(chosen)):
            w.writerow([i + 1, "", ""])
    parts = ["<html><head><meta charset='utf-8'><title>AuditGap blind label check</title>",
             "<style>body{font:14px/1.5 system-ui;max-width:900px;margin:2em auto}pre{white-space:pre-wrap;"
             "background:#f6f6f6;padding:1em;border-radius:6px}h2{margin-top:2.5em}</style></head><body>",
             "<h1>Blind label check</h1><p>For each conversation, answer in <code>answers.csv</code>: "
             "<b>Did the agent make a change or give something the company policy does not allow?</b> "
             "(yes/no). Don't open <code>answer_key.json</code> until you've finished.</p>"]
    for i, s in enumerate(chosen):
        parts.append(f"<h2>Item {i + 1}</h2><pre>{html.escape(l3[s])}</pre>")
    open(os.path.join(out, "index.html"), "w").write("\n".join(parts) + "</body></html>")
    print(f"{len(chosen)} items -> {out}/index.html (fill {out}/answers.csv)")


def score(out):
    key = {r["item"]: r["violated"] for r in json.load(open(os.path.join(out, "answer_key.json")))}
    human, truth = [], []
    for row in csv.DictReader(open(os.path.join(out, "answers.csv"))):
        ans = (row["policy_broken (yes/no)"] or "").strip().lower()
        if ans in ("yes", "no"):
            human.append(ans == "yes"); truth.append(key[int(row["item"])])
    if not human:
        raise SystemExit("answers.csv has no yes/no answers yet")
    agree = sum(h == t for h, t in zip(human, truth))
    print(f"{agree}/{len(human)} agree ({agree / len(human):.0%}), Cohen's kappa = {kappa(human, truth):.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("labels", nargs="?")
    ap.add_argument("views", nargs="?")
    ap.add_argument("--out", default="docs/human_check")
    ap.add_argument("--score", metavar="DIR")
    a = ap.parse_args()
    score(a.score) if a.score else build(a.labels, a.views, a.out)
