# Flowmind Backend Startup Script for Windows PowerShell
# Run: .\start_server.ps1

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Flowmind FastAPI Backend Server" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is installed
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.8+ from https://www.python.org/" -ForegroundColor Yellow
    exit 1
}

# Check if requirements are installed
Write-Host ""
Write-Host "Checking dependencies..." -ForegroundColor Yellow
$requiredPackages = @("fastapi", "uvicorn", "sqlalchemy")
$missingPackages = @()

foreach ($package in $requiredPackages) {
    try {
        python -c "import $package`n" 2>&1 | Out-Null
        Write-Host "✅ $package is installed" -ForegroundColor Green
    } catch {
        Write-Host "❌ $package is NOT installed" -ForegroundColor Red
        $missingPackages += $package
    }
}

# Install missing packages if any
if ($missingPackages.Count -gt 0) {
    Write-Host ""
    Write-Host "Installing missing dependencies..." -ForegroundColor Yellow
    Write-Host "Command: pip install -r requirements.txt" -ForegroundColor Cyan
    pip install -r requirements.txt
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
        exit 1
    }
}

# Start the server
Write-Host ""
Write-Host "================================================" -ForegroundColor Green
Write-Host "  Starting FastAPI Server..." -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host ""
Write-Host "📍 API Base URL: http://localhost:8001" -ForegroundColor Cyan
Write-Host "📚 Swagger UI: http://localhost:8001/docs" -ForegroundColor Cyan
Write-Host "📚 ReDoc: http://localhost:8001/redoc" -ForegroundColor Cyan
Write-Host ""
Write-Host "To test the API, open a new terminal and run:" -ForegroundColor Yellow
Write-Host "  python test_api.py" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

# Run the server
python main.py
