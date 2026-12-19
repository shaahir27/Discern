# Discern Quick Launcher (Windows PowerShell)
# First run: create the keys and the three accounts (technician, reviewer, admin). The passwords are shown once.
if (-not (Test-Path ".env") -and -not $env:DISCERN_SECRET_KEY -and $env:DISCERN_REQUIRE_LOGIN -ne "0") {
    Write-Host "No .env found: running one-time security setup..." -ForegroundColor Yellow
    python scripts/init_security.py
}
Write-Host "Starting Discern at http://127.0.0.1:8000 ..." -ForegroundColor Cyan
python -m uvicorn discern.api.app:app --app-dir src --host 127.0.0.1 --port 8000 --no-access-log
