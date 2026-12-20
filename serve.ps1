# Discern one-command launcher (Windows PowerShell).   Run:  .\serve.ps1
#
# First run only: installs the dependencies (needs the internet once; the app itself runs offline) and makes the keys and
# the three accounts (technician, reviewer, admin; the passwords are shown once). Later runs just start the app.
# Needs Python 3.12 or newer on the PATH. Set DISCERN_PORT to use another port (default 8000).
Set-Location -Path $PSScriptRoot
$port = if ($env:DISCERN_PORT) { $env:DISCERN_PORT } else { "8000" }

# 1. Dependencies: install from requirements.txt only if something the app needs cannot be imported.
python -c "import fastapi, uvicorn, jinja2, pandas, numpy, scipy, sklearn, joblib, pyarrow, yaml, piezo, bcrypt, jwt, cryptography, reportlab, dotenv" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing the dependencies (one time)..." -ForegroundColor Yellow
    python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "The install failed. Check that Python 3.12 or newer is on the PATH and that the internet is reachable once." -ForegroundColor Red
        exit 1
    }
}

# 2. Keys and accounts: once, when there is no key file yet.
if (-not (Test-Path ".env") -and -not $env:DISCERN_ENV_FILE -and -not $env:DISCERN_SECRET_KEY -and $env:DISCERN_REQUIRE_LOGIN -ne "0") {
    Write-Host "No .env found: running one-time security setup..." -ForegroundColor Yellow
    python scripts/init_security.py
    if ($LASTEXITCODE -ne 0) { Write-Host "The security setup failed." -ForegroundColor Red; exit 1 }
}

# 3. Start.
$env:PYTHONPATH = "src"
Write-Host "Starting Discern at http://127.0.0.1:$port ..." -ForegroundColor Cyan
python -m uvicorn discern.api.app:app --app-dir src --host 127.0.0.1 --port $port --no-access-log
