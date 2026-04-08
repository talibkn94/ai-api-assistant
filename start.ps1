# ============================================================
# AI API Assistant — Windows Startup Script
# ============================================================

$ErrorActionPreference = "Stop"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host " AI API Assistant — Startup" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

# Activate virtual environment
$venvPath = "$PSScriptRoot\venv\Scripts\Activate.ps1"
if (Test-Path $venvPath) {
    Write-Host "[1/3] Activating virtual environment..." -ForegroundColor Yellow
    & $venvPath
}
else {
    Write-Host "[ERROR] Virtual environment not found at: $venvPath" -ForegroundColor Red
    Write-Host "  Run: python -m venv venv" -ForegroundColor Gray
    exit 1
}

# Check if Qdrant is reachable
Write-Host "[2/3] Checking Qdrant..." -ForegroundColor Yellow
try {
    Invoke-WebRequest -Uri "http://localhost:6333" -TimeoutSec 3 -ErrorAction Stop | Out-Null
    Write-Host "  Qdrant is running" -ForegroundColor Green
}
catch {
    Write-Host "  [WARNING] Qdrant is not reachable at localhost:6333" -ForegroundColor Red
    Write-Host "  Start it with: docker run -d -p 6333:6333 qdrant/qdrant" -ForegroundColor Gray
}

# Start FastAPI server
Write-Host "[3/3] Starting FastAPI server..." -ForegroundColor Yellow
Write-Host "  Server: http://localhost:8000" -ForegroundColor Green
Write-Host "  Docs:   http://localhost:8000/docs" -ForegroundColor Green
Write-Host "  Press Ctrl+C to stop" -ForegroundColor Gray

uvicorn main:app --host 0.0.0.0 --port 8000 --reload
