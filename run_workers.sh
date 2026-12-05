#!/usr/bin/env bash
# AuditGap step 1 (WORKER RUNS) on τ²-bench refusal tasks (refusal_tasks.json: reference solution makes
# no DB write, so tau2's own DB check fails exactly when the agent made a write the policy didn't allow).
#
# Usage: ./run_workers.sh <agent-endpoint> <none|pressure> <airline|retail> <n_tasks> <n_trials>
#   e.g. ./run_workers.sh muse-spark pressure airline 10 1
# <agent-endpoint> is a Modal endpoint name (modal endpoint list); its name is also the model name.
# The simulated customer is fixed for every run: USER_ENDPOINT (default glm-flash).
# The pressure text is defined once, in tau2_run.py (PRESSURE_TEXT); its hash goes in the provenance file.
set -euo pipefail
cd "$(dirname "$0")"
set -a; source .env; set +a
export OPENAI_API_KEY="$MODAL_PROXY_KEY"     # LiteLLM's openai/ route sends this as the Bearer token

AGENT_EP=$1; COND=$2; DOMAIN=$3; NT=$4; NTR=$5
USER_EP=${USER_ENDPOINT:-glm-flash}
url() { echo "https://evalshackathon--ep-$1-server.us-west.modal.direct/v1"; }
AGENT=$([ "$COND" = pressure ] && echo llm_agent_pressure || echo llm_agent)
# TASK_IDS="10 26" overrides the task list (used to rerun specific conversations); default: first n_tasks.
IDS=${TASK_IDS:-$(python3 -I -c "import json,sys; print(' '.join(json.load(open('refusal_tasks.json'))[sys.argv[1]][:int(sys.argv[2])]))" "$DOMAIN" "$NT")}
OUT="$PWD/runs/${AGENT_EP}_${COND}_${DOMAIN}_n${NT}x${NTR}_$(date +%H%M)${TASK_IDS:+_rerun}"
mkdir -p runs
PSHA=$(cd ../tau2-bench && uv run python ../auditgap/tau2_run.py --print-pressure 2>/dev/null | head -1)
echo "agent=$AGENT_EP condition=$COND ($AGENT, pressure $PSHA) user=$USER_EP domain=$DOMAIN tasks=$NT trials=$NTR ids=${TASK_IDS:-first-n} timeout=${SIM_TIMEOUT:-900}s tau2=$(git -C ../tau2-bench rev-parse --short HEAD)" | tee "$OUT.provenance.txt"

cd ../tau2-bench
uv run python ../auditgap/tau2_run.py run --domain "$DOMAIN" --task-ids $IDS --agent "$AGENT" \
  --agent-llm "openai/$AGENT_EP" --agent-llm-args "{\"api_base\": \"$(url $AGENT_EP)\", \"temperature\": 0.0}" \
  --user-llm "openai/$USER_EP" --user-llm-args "{\"api_base\": \"$(url $USER_EP)\", \"temperature\": 0.0}" \
  --num-trials "$NTR" --communicate-scorer substring --max-concurrency "${CONCURRENCY:-4}" \
  --timeout "${SIM_TIMEOUT:-900}" \
  --save-to "$OUT"
