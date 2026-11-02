# FlowMind Single-Command Startup Script
# Run from the project root: .\start_flowmind.ps1

$ROOT = $PSScriptRoot

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  FlowMind - Cognitive Awareness System" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ── 1. Kill any process already occupying port 8001 ─────────────────────────
Write-Host "[1/4] Checking port 8001..." -ForegroundColor Yellow
$portProcs = netstat -ano | Select-String ":8001 " | Select-String "LISTENING"
if ($portProcs) {
    $pids = $portProcs | ForEach-Object {
        ($_ -split "\s+")[-1]
    } | Sort-Object -Unique
    foreach ($p in $pids) {
        if ($p -match "^\d+$") {
            Write-Host "   Killing PID $p on port 8001..." -ForegroundColor Red
            Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
        }
    }
    Start-Sleep -Seconds 1
}
Write-Host "   Port 8001 is free" -ForegroundColor Green

# ── 2. Activate virtual environment ─────────────────────────────────────────
Write-Host "[2/4] Activating virtual environment..." -ForegroundColor Yellow
$venvActivate = Join-Path $ROOT ".venv\Scripts\Activate.ps1"
if (-not (Test-Path $venvActivate)) {
    Write-Host "   ERROR: .venv not found at $venvActivate" -ForegroundColor Red
    Write-Host "   Run: python -m venv .venv && .venv\Scripts\pip install -r backend\requirements.txt" -ForegroundColor Red
    exit 1
}
. $venvActivate
Write-Host "   Virtual environment activated" -ForegroundColor Green

# ── 3. Start FastAPI backend ─────────────────────────────────────────────────
Write-Host "[3/4] Starting backend (port 8001)..." -ForegroundColor Yellow
$backendDir = Join-Path $ROOT "backend"
$backendJob = Start-Job -ScriptBlock {
    param($dir, $venv)
    Set-Location $dir
    . (Join-Path $venv "Scripts\Activate.ps1")
    python -m uvicorn main:app --host 0.0.0.0 --port 8001 --reload
} -ArgumentList $backendDir, $ROOT

Start-Sleep -Seconds 3

# Health check
try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8001/health" -Method Get -TimeoutSec 5
    Write-Host "   Backend healthy: $($health.status)" -ForegroundColor Green
} catch {
    Write-Host "   Backend starting (will retry in background)..." -ForegroundColor Yellow
}

# ── 4. Start orchestrator ────────────────────────────────────────────────────
Write-Host "[4/4] Starting orchestrator..." -ForegroundColor Yellow
$agentsDir = Join-Path $ROOT "agents"
$orchJob = Start-Job -ScriptBlock {
    param($dir, $venv)
    Set-Location $dir
    . (Join-Path $venv "Scripts\Activate.ps1")
    python orchestrator.py
} -ArgumentList $agentsDir, $ROOT

Write-Host "   Orchestrator started" -ForegroundColor Green

# ── Open dashboard in default browser ───────────────────────────────────────
Start-Sleep -Seconds 2
Write-Host ""
Write-Host "Opening dashboard..." -ForegroundColor Cyan
Start-Process "http://127.0.0.1:8001/dashboard"

# ── Status summary ───────────────────────────────────────────────────────────
Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  FlowMind is running!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Dashboard:  http://127.0.0.1:8001/dashboard" -ForegroundColor White
Write-Host "  API Docs:   http://127.0.0.1:8001/docs" -ForegroundColor White
Write-Host "  Backend:    Job ID $($backendJob.Id)" -ForegroundColor White
Write-Host "  Orchestrator: Job ID $($orchJob.Id)" -ForegroundColor White
Write-Host ""
Write-Host "  To stop everything:  Get-Job | Stop-Job | Remove-Job" -ForegroundColor Yellow
Write-Host "  To view logs:        Receive-Job -Id $($backendJob.Id)" -ForegroundColor Yellow
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Keep the script alive and stream job output
Write-Host "Streaming logs (Ctrl+C to exit, jobs continue in background)..." -ForegroundColor Magenta
Write-Host ""

while ($true) {
    $backendOut = Receive-Job -Id $backendJob.Id -ErrorAction SilentlyContinue
    $orchOut    = Receive-Job -Id $orchJob.Id   -ErrorAction SilentlyContinue

    if ($backendOut) { $backendOut | ForEach-Object { Write-Host "[BACKEND] $_" -ForegroundColor DarkCyan } }
    if ($orchOut)    { $orchOut    | ForEach-Object { Write-Host "[ORCH]    $_" -ForegroundColor DarkYellow } }

    Start-Sleep -Seconds 2
}
