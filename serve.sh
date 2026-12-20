#!/usr/bin/env sh
# Discern one-command launcher (macOS, Linux, Git Bash).   Run:  sh serve.sh      (or: make start)
#
# First run only: installs the dependencies (needs the internet once; the app itself runs offline) and makes the keys and
# the three accounts (technician, reviewer, admin; the passwords are shown once). Later runs just start the app.
# Needs Python 3.12 or newer. Set PYTHON to pick the interpreter and DISCERN_PORT to use another port (default 8000).
cd "$(dirname "$0")" || exit 1
PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python
PORT="${DISCERN_PORT:-8000}"

# 1. Dependencies: install from requirements.txt only if something the app needs cannot be imported.
if ! "$PY" -c "import fastapi, uvicorn, jinja2, pandas, numpy, scipy, sklearn, joblib, pyarrow, yaml, piezo, bcrypt, jwt, cryptography, reportlab, dotenv" >/dev/null 2>&1; then
    echo "Installing the dependencies (one time)..."
    "$PY" -m pip install -r requirements.txt || { echo "The install failed. Check that Python 3.12 or newer is installed and that the internet is reachable once."; exit 1; }
fi

# 2. Keys and accounts: once, when there is no key file yet.
if [ ! -f .env ] && [ -z "$DISCERN_ENV_FILE" ] && [ -z "$DISCERN_SECRET_KEY" ] && [ "$DISCERN_REQUIRE_LOGIN" != "0" ]; then
    echo "No .env found: running one-time security setup..."
    "$PY" scripts/init_security.py || { echo "The security setup failed."; exit 1; }
fi

# 3. Start.
echo "Starting Discern at http://127.0.0.1:$PORT ..."
PYTHONPATH=src exec "$PY" -m uvicorn discern.api.app:app --app-dir src --host 127.0.0.1 --port "$PORT" --no-access-log
