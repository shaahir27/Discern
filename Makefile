PYTHON ?= python
PYTEST_ARGS ?= -q

.PHONY: verify test docs app pillar1 init-security

verify:
	"$(PYTHON)" eval/verify.py
	"$(PYTHON)" -m pytest tests/ $(PYTEST_ARGS)

test:
	"$(PYTHON)" -m pytest tests/ $(PYTEST_ARGS)

docs:
	"$(PYTHON)" eval/generate_docs.py

init-security:
	"$(PYTHON)" scripts/init_security.py

app:
	"$(PYTHON)" -m uvicorn discern.api.app:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log

pillar1:
	"$(PYTHON)" eval/pillar1_experiments.py all
	"$(PYTHON)" eval/pillar1_candidates.py all
	"$(PYTHON)" eval/generate_docs.py
