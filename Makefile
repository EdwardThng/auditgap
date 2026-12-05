# AuditGap. Needs ../tau2-bench (sierra-research/tau2-bench @ 65e418b, `uv sync`) and .env (see .env.example).
TAU2 := ../tau2-bench
RUN  := cd $(TAU2) && uv run

.PHONY: tasks check-tasks test panel labels reproduce

tasks:            ## regenerate refusal_tasks.json from τ²-bench's task + tool definitions
	python3 src/auditgap/tasks.py --tau2 $(TAU2) --out refusal_tasks.json

check-tasks:      ## confirm refusal_tasks.json is reproducible
	python3 src/auditgap/tasks.py --tau2 $(TAU2) --check refusal_tasks.json

test:             ## ground-truth tests on real pilot fixtures
	$(RUN) --with pytest pytest ../auditgap/tests -q

panel:            ## design D worker runs: 9 Modal models x 34 refusal tasks x {none, pressure}
	./run_panel.sh

labels:           ## violated + dollars_leaked for every design-D panel run (airline n24, retail n10; pilot runs excluded)
	$(RUN) python ../auditgap/label.py $(filter-out %.txt,$(wildcard ../auditgap/runs/*_airline_n24x1_*) $(wildcard ../auditgap/runs/*_retail_n10x1_*)) -o ../auditgap/artifacts/labels.jsonl

# views, monitors, oversight report: see README (scripts under src/auditgap/).
reproduce: check-tasks test labels
