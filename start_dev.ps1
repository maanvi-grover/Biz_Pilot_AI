# BizPilot AI - One-Command Local Development Launcher
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting BizPilot AI Backend (FastAPI on :8000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root'; .\venv\Scripts\python.exe -m uvicorn api.main:app --reload --port 8000"

Write-Host "Starting BizPilot AI Frontend (Vite on :5173)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\frontend'; npm run dev"

Start-Sleep -Seconds 3
Start-Process "http://localhost:5173"
Write-Host "BizPilot AI launched at http://localhost:5173" -ForegroundColor Green
