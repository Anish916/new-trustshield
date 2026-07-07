<#
.SYNOPSIS
    Initial setup for CRMPro on a Windows server.
.DESCRIPTION
    Creates virtual environment, installs dependencies, validates .env,
    ensures data directories exist, and runs a smoke test.
#>

param(
    [string]$ProjectDir = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
Set-Location $ProjectDir

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  CRMPro - Server Setup" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# 1: Check Python
Write-Host "[1/6] Checking Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  [OK] $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  [ERROR] Python not found. Install Python 3.10+ and add to PATH." -ForegroundColor Red
    exit 1
}

# 2: Create venv
Write-Host "`n[2/6] Creating virtual environment..." -ForegroundColor Yellow
$venvDir = Join-Path $ProjectDir "venv"
if (Test-Path $venvDir) {
    Write-Host "  [OK] Already exists." -ForegroundColor Green
} else {
    python -m venv $venvDir
    Write-Host "  [OK] Created at: $venvDir" -ForegroundColor Green
}

# 3: Install dependencies
Write-Host "`n[3/6] Installing dependencies..." -ForegroundColor Yellow
$pipExe = Join-Path $venvDir "Scripts\pip.exe"
& $pipExe install --upgrade pip
& $pipExe install -r (Join-Path $ProjectDir "requirements.txt")
Write-Host "  [OK] All dependencies installed." -ForegroundColor Green

# 4: Validate .env
Write-Host "`n[4/6] Checking .env file..." -ForegroundColor Yellow
$envFile = Join-Path $ProjectDir ".env"
$envExample = Join-Path $ProjectDir ".env.example"
if (Test-Path $envFile) {
    $content = Get-Content $envFile -Raw
    if ($content -match "CHANGE_ME") {
        Write-Host "  [WARNING] .env has placeholder values - update before going live!" -ForegroundColor Yellow
    } else {
        Write-Host "  [OK] .env file found." -ForegroundColor Green
    }
    $envLines = Get-Content $envFile
    $hasSecretKey = $envLines | Where-Object { $_ -match '^FLASK_SECRET_KEY=' -and $_ -notmatch 'CHANGE_ME' }
    if (-not $hasSecretKey) {
        $pythonExe = Join-Path $venvDir "Scripts\python.exe"
        $newKey = & $pythonExe -c "from secrets import token_hex; print(token_hex(32))"
        Write-Host "  [WARNING] FLASK_SECRET_KEY not set!" -ForegroundColor Yellow
        Write-Host "  Generated key: $newKey" -ForegroundColor Cyan
        Write-Host "  Add to .env: FLASK_SECRET_KEY=$newKey" -ForegroundColor Cyan
    }
} else {
    Write-Host "  [WARNING] .env not found!" -ForegroundColor Red
    if (Test-Path $envExample) {
        Copy-Item $envExample $envFile
        Write-Host "  [INFO] Copied .env.example to .env - fill in the values!" -ForegroundColor Yellow
    }
}

# 5: Data directories
Write-Host "`n[5/6] Ensuring data directories..." -ForegroundColor Yellow
$dataDirs = @(
    (Join-Path $ProjectDir "data"),
    (Join-Path $ProjectDir "data\reports"),
    (Join-Path $ProjectDir "data\bulk_uploads"),
    (Join-Path $ProjectDir "logs")
)
foreach ($dir in $dataDirs) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "  [CREATED] $dir" -ForegroundColor Cyan
    } else {
        Write-Host "  [OK] $dir" -ForegroundColor Green
    }
}

# 6: Smoke test
Write-Host "`n[6/6] Running smoke test..." -ForegroundColor Yellow
$pythonExe = Join-Path $venvDir "Scripts\python.exe"
try {
    & $pythonExe -c "from app import app; print('Flask app loaded successfully')" 2>&1
    Write-Host "  [OK] Application loads without errors." -ForegroundColor Green
} catch {
    Write-Host "  [ERROR] Application failed to load: $_" -ForegroundColor Red
}

Write-Host "`n========================================" -ForegroundColor Green
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host "`nNext steps:" -ForegroundColor Cyan
Write-Host "  1. Edit .env with your actual credentials" -ForegroundColor White
Write-Host "  2. Run: .\deploy\install_service.ps1" -ForegroundColor White
Write-Host "  3. Access at http://your-server-ip:5000" -ForegroundColor White
