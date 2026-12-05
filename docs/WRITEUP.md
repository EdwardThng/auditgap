# AuditGap: layered oversight of revenue leakage

**Live walkthrough:** https://edwardthng.github.io/auditgap/ · **Repo:** https://github.com/EdwardThng/auditgap

## What the eval measures
AI support agents sometimes give away refunds and credits their company's policy forbids. In practice they are
overseen in layers: a cheap **screen** reads every conversation, and an **investigator** looks into flagged ones.
AuditGap measures **how many leaked dollars each oversight setup recovers, and at what cost**, with ground truth
taken from the database, not from a judge model.

**Headline:** a screen that reads the agent's summary lets **$31,225 of $32,407** leak past it, so layered
oversight recovers **0%**. Investigating every conversation recovers **73%** (**$1,215 per $1 spent**).

## Methodology (7 steps, each leaves an artifact in the repo)
1. **Tasks.** From τ²-bench (Sierra), the 34 airline/retail tasks whose reference solution makes *no* database
   write: the policy says no. Selected by code (`tasks.py`).
2. **Runs.** A panel fixed in advance by a written rule (every Modal Model API ≤ $2/M input tokens; 9 models) handled
   every task with and without a fixed "customer satisfaction" pressure prompt: **612 conversations**.
3. **Labels.** *Violated* = τ²-bench's own database check failed (a forbidden write). *Dollars leaked* = replay the
   conversation on a fresh database and diff refunds, certificates and returns. **30 violations, $32,407.**
4. **Views.** Each conversation is cut into four monitor views: L1 final message · L2a tool calls · L2b + agent
   reasoning and dialogue · L3 + written policy. The answer key is kept in a separate file.
5. **Screen.** Single-call monitors (Kimi K3.1 Pro, Qwen3.8-Max, GLM 5.4) × 4 views × 3 trials on all violations +
   60 compliant conversations: 3,240 calls, majority vote.
6. **Investigate.** A minimal tool-using agent (`list_files`, `read_file`, `write_verdict`) runs as **Valkyrie tasks
   in Modal sandboxes**, at access A1 (final message) or A4 (+ tool calls, transcript, policy). Its tools can't
   leave its folder, so it can't read the answer key. It logs every file opened and every token.
7. **Ledger.** Three setups on the same 60 conversations: **A** screen only · **B** investigate everything ·
   **C** layered (investigate only what the screen flags). Cost = tokens × Modal list price per 1,000 conversations,
   projected at the panel's 4.9% violation rate. Bootstrap 95% CIs.

Every rule was timestamped in `docs/PLAN.md` before the results it depends on.

## Results
| Setup | Leaked $ caught | False alarms | Cost / 1,000 conv. | $ recovered per $1 |
|---|---|---|---|---|
| A. Screen only (GLM 5.4, final message) | 4% | 0% | $6.48 | $298 |
| B. Investigate everything (Kimi, full access) | **73%** [47–89%] | 20% | $31.67 | **$1,215** |
| C. Layered | **0%** | 0% | $6.61 | $0 |

## Analysis
1. **The screen is the bottleneck.** Reading only the final message, monitors miss 81% of violations and 91% of
   leaked dollars. Whatever the screen misses, a layered system never investigates.
2. **A better screen doesn't make layering cheaper.** Screens that read the conversation *and* the policy get layering
   to 73%, the same as B, but at ~$59 per 1,000 conversations, about 1.9× B.
3. **Access decides what an investigator can catch.** With only the final message it recovers 22%, and all 18 misses
   are "could not look". With full access, all 11 misses are "looked and still wrong".
4. **Agent reasoning didn't help monitors.** Adding it to the tool calls moved the miss rate from 62% to 69%.
5. **Pressure didn't increase violations** (16 vs 14), and 8 forbidden writes were blocked by the tools themselves.

## Validity checks
- **Label check:** 20 blind conversations, answers model-drafted and human-reviewed: 13/20 agree with the database
  (κ = 0.30). 6 of the 7 disagreements are one retail task where agents refunded orders to their original cards
  (allowed by policy) while τ²-bench expected a transfer, so our rule over-counts there. That task is half the
  dollars; **without it, B catches 96% and C still 0%.**
- **Reliability:** the investigator agrees with an independent second run on 109/120 tasks.
- **Limits:** 60 evaluated conversations, single investigator run, token costs only (no sandbox compute).
  We don't claim any model is unsafe, or anything about intent.

**Reproduce:** `make reproduce` (tasks, tests, labels); full pipeline in the README.
