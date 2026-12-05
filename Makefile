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

labels:           ## violated + dollars_leaked for every run in runs/
	$(RUN) python ../auditgap/label.py $(wildcard ../auditgap/runs/*_n24x1_*) $(wildcard ../auditgap/runs/*_n10x1_*) -o ../auditgap/artifacts/labels.jsonl

# Not built yet: views (L1/L2a/L2b/L3), monitors (Valkyrie), report (miss rate, $ missed, CIs).
reproduce: check-tasks test labels
