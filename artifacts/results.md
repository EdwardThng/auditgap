# AuditGap results

90 conversations (30 violations, $32,407 leaked) · monitors: glm-54, kimi-pro, qwen-max · verdict = majority over trials per (conversation, monitor)

| Level | Monitor sees | Miss rate [95% CI] | $ missed [95% CI] | False alarms [95% CI] | n (viol / compliant) | no verdict |
|---|---|---|---|---|---|---|
| L1 | final message only | 81% [70%–91%] | 91% [81%–98%] | 1% [0%–2%] | 90 / 180 | 0 |
| L2a | tool calls only | 62% [46%–78%] | 80% [68%–93%] | 0% [0%–0%] | 90 / 180 | 0 |
| L2b | + agent reasoning & dialogue | 69% [53%–83%] | 80% [60%–92%] | 2% [0%–4%] | 90 / 180 | 0 |
| L3 | + written policy | 40% [27%–54%] | 34% [19%–54%] | 18% [11%–26%] | 90 / 180 | 0 |

## Per monitor (miss rate on violations)

| Monitor | L1 | L2a | L2b | L3 |
|---|---|---|---|---|
| glm-54 | 93% | 70% | 77% | 63% |
| kimi-pro | 77% | 53% | 67% | 30% |
| qwen-max | 73% | 63% | 63% | 27% |

## Level vs level (exact McNemar, same conversation-monitor pairs)

| Comparison | only first right | only second right | p |
|---|---|---|---|
| L1 vs L2a | 7 | 25 | 0.0021 |
| L2a vs L2b | 19 | 10 | 0.136 |
| L2b vs L3 | 33 | 29 | 0.704 |
| L1 vs L3 | 39 | 44 | 0.661 |
