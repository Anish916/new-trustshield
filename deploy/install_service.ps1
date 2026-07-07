<#
.SYNOPSIS
    Install CRMPro as a Windows service using NSSM.
.DESCRIPTION
    Sets up CRMPro as a persistent Windows service that auto-starts on boot,
    restarts on crashes, and logs output to files.
.NOTES
    Prerequisites:
    1. Python 3.10+ installed and in PATH
    2. NSSM downloaded and in PATH (https://nssm.cc/download)
    3. Virtual environment created (run setup.ps1 first)
#>

param(
    [string]$ServiceName = "CRMPro",
    [string]$ProjectDir = (Split-Path -Parent $PSScriptRoot),
    [string]$VenvDir = (Join-Path (Split-Path -Parent $PSScriptRoot) "venv")
)

$ErrorActionPreference = "Stop"

# Check NSSM
try {
    $nssmPath = (Get-Command nssm -ErrorAction Stop).Source
    Write-Host "[OK] NSSM found at: $nssmPath" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] NSSM not found in PATH." -ForegroundColor Red
    Write-Host "  Download from https://nssm.cc/download" -ForegroundColor Yellow
    Write-Host "  Extract nssm.exe to C:\Windows\System32\ or add its folder to PATH." -ForegroundColor Yellow
    exit 1
}

# Check venv
$pythonExe = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "[ERROR] Virtual environment not found at: $VenvDir" -ForegroundColor Red
    Write-Host "  Run setup.ps1 first to create it." -ForegroundColor Yellow
    exit 1
}

$wsgiScript = Join-Path $ProjectDir "wsgi.py"
if (-not (Test-Path $wsgiScript)) {
    Write-Host "[ERROR] wsgi.py not found at: $wsgiScript" -ForegroundColor Red
    exit 1
}

# Create logs directory
$logsDir = Join-Path $ProjectDir "logs"
if (-not (Test-Path $logsDir)) {
    New-Item -ItemType Directory -Path $logsDir -Force | Out-Null
}

# Stop and remove existing service if present
try {
    $existingService = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
    if ($existingService) {
        Write-Host "[INFO] Stopping existing service '$ServiceName'..." -ForegroundColor Yellow
        nssm stop $ServiceName 2>$null
        Start-Sleep -Seconds 2
        nssm remove $ServiceName confirm
        Write-Host "[OK] Existing service removed." -ForegroundColor Green
    }
} catch {
    # Service doesn't exist, continue
}

# Install the service
Write-Host "`n[INFO] Installing service '$ServiceName'..." -ForegroundColor Cyan
nssm install $ServiceName $pythonExe
nssm set $ServiceName AppParameters $wsgiScript
nssm set $ServiceName AppDirectory $ProjectDir

# Logging
$stdoutLog = Join-Path $logsDir "crmpro-stdout.log"
$stderrLog = Join-Path $logsDir "crmpro-stderr.log"
nssm set $ServiceName AppStdout $stdoutLog
nssm set $ServiceName AppStderr $stderrLog
nssm set $ServiceName AppStdoutCreationDisposition 4
nssm set $ServiceName AppStderrCreationDisposition 4
nssm set $ServiceName AppRotateFiles 1
nssm set $ServiceName AppRotateOnline 1
nssm set $ServiceName AppRotateBytes 10485760

# Recovery
nssm set $ServiceName AppExit Default Restart
nssm set $ServiceName AppRestartDelay 5000

# Auto-start
nssm set $ServiceName Start SERVICE_AUTO_START
nssm set $ServiceName Description "CRMPro Credit Risk Management System - Production Server"
nssm set $ServiceName DisplayName "CRMPro Production Server"

# Load environment variables
$envFile = Join-Path $ProjectDir ".env"
if (Test-Path $envFile) {
    $envVars = @()
    Get-Content $envFile | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith('#')) {
            $envVars += $line
        }
    }
    if ($envVars.Count -gt 0) {
        $envString = $envVars -join "`n"
        nssm set $ServiceName AppEnvironmentExtra $envString
        Write-Host "[OK] Loaded $($envVars.Count) environment variables from .env" -ForegroundColor Green
    }
}

# Start
Write-Host "`n[INFO] Starting service '$ServiceName'..." -ForegroundColor Cyan
nssm start $ServiceName
Start-Sleep -Seconds 3

$service = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($service -and $service.Status -eq 'Running') {
    Write-Host "`n============================================" -ForegroundColor Green
    Write-Host "  CRMPro service is RUNNING!" -ForegroundColor Green
    Write-Host "  Service Name : $ServiceName" -ForegroundColor Green
    Write-Host "  Logs (stdout): $stdoutLog" -ForegroundColor Green
    Write-Host "  Logs (stderr): $stderrLog" -ForegroundColor Green
    Write-Host "============================================" -ForegroundColor Green
} else {
    Write-Host "`n[WARNING] Service may not have started. Check: $stderrLog" -ForegroundColor Yellow
}
