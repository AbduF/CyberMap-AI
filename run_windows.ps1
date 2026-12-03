# CyberMap AI - Windows PowerShell launcher
# -----------------------------------------
# Usage (from the repo root):
#   .\run_windows.ps1                 default port 8000
#   .\run_windows.ps1 -Port 8010      custom port
#   .\run_windows.ps1 -SkipInstall    skip the dependency check
#
# First run only, if PowerShell blocks the script:
#   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

param(
    [int]$Port = 8000,
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

# 1. Check Python
try {
    $pyVersion = (python --version) 2>&1
} catch {
    Write-Error "Python was not found. Install Python 3.9+ (winget install Python.Python.3.12) and reopen the terminal."
}

Write-Host ""
Write-Host "CyberMap AI launcher - $pyVersion" -ForegroundColor Cyan
Write-Host ""

# 2. Create the virtual environment on first run
if (-not (Test-Path ".\.venv\Scripts\Activate.ps1")) {
    Write-Host "Creating virtual environment (.venv)..." -ForegroundColor Yellow
    python -m venv .venv
}

Write-Host "Activating virtual environment..." -ForegroundColor DarkGray
& ".\.venv\Scripts\Activate.ps1"

# 3. Dependencies
if (-not $SkipInstall) {
    Write-Host "Checking dependencies..." -ForegroundColor DarkGray
    python -m pip install --upgrade pip --quiet
    pip install -r requirements.txt --quiet
}

# 4. Start the dashboard
$env:CYBERMAP_PORT = "$Port"
Write-Host ""
Write-Host "Starting CyberMap AI on http://localhost:$Port ..." -ForegroundColor Green
Write-Host ""
python app.py
