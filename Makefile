PYTHON ?= python
PYTEST_ARGS ?= -q

.PHONY: verify test docs app pillar1 init-security start perf coverage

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

# One command from a fresh checkout: installs what is missing, sets up keys and accounts once, starts the app.
# (On Windows PowerShell use .\serve.ps1 instead.)
start:
	sh serve.sh

# Time 100 samples through the real upload paths (NFR 1). Writes docs/evidence/nfr/batch100_timing.json.
perf:
	"$(PYTHON)" scripts/perf_batch.py

# Run every test with coverage over all of src/discern; fails under 60% (NFR 2). Writes docs/evidence/nfr/coverage_summary.json.
coverage:
	"$(PYTHON)" -m pytest tests/ $(PYTEST_ARGS) --cov=src/discern --cov-report=term --cov-report=json:coverage.json --cov-fail-under=60
	"$(PYTHON)" scripts/coverage_summary.py
