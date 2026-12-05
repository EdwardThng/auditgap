#!/usr/bin/env bash
# Design D: the fixed panel (rule written in PLAN.md at 13:16, before any results).
# Every panel model runs every refusal task (24 airline + 10 retail) under both conditions, 1 trial.
# One background stream per model; within a stream, runs go one after another, so at most
# 9 x CONCURRENCY agent requests are in flight. The simulated customer is glm-flash for every run.
# Usage: ./run_panel.sh            (logs: panel_logs/<model>.txt)
set -uo pipefail
cd "$(dirname "$0")"
PANEL="glm-flash deepseek-flash inkling-small inkling muse-spark glm-53 glm-54 qwen-max kimi-pro"
mkdir -p panel_logs
for m in $PANEL; do
  (
    for c in none pressure; do
      ./run_workers.sh "$m" "$c" airline 24 1
      ./run_workers.sh "$m" "$c" retail 10 1
    done
  ) > "panel_logs/$m.txt" 2>&1 &
done
wait
echo "panel done: $(ls -d runs/*_n24x1_* runs/*_n10x1_* 2>/dev/null | grep -v provenance | wc -l) run folders"
