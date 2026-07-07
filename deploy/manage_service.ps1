<#
.SYNOPSIS
    Manage the CRMPro Windows service.
.PARAMETER Action
    start, stop, restart, status, logs
#>

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('start', 'stop', 'restart', 'status', 'logs')]
    [string]$Action,

    [string]$ServiceName = "CRMPro",
    [int]$LogLines = 50
)

$ProjectDir = Split-Path -Parent $PSScriptRoot
$logsDir = Join-Path $ProjectDir "logs"

switch ($Action) {
    'start' {
        Write-Host "Starting $ServiceName..." -ForegroundColor Cyan
        nssm start $ServiceName
    }
    'stop' {
        Write-Host "Stopping $ServiceName..." -ForegroundColor Cyan
        nssm stop $ServiceName
    }
    'restart' {
        Write-Host "Restarting $ServiceName..." -ForegroundColor Cyan
        nssm restart $ServiceName
    }
    'status' {
        $service = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
        if ($service) {
            Write-Host "`nService: $ServiceName" -ForegroundColor Cyan
            Write-Host "Status : $($service.Status)" -ForegroundColor $(if ($service.Status -eq 'Running') { 'Green' } else { 'Red' })
            Write-Host "Start  : $($service.StartType)" -ForegroundColor White
            $stderrLog = Join-Path $logsDir "crmpro-stderr.log"
            if (Test-Path $stderrLog) {
                $size = (Get-Item $stderrLog).Length
                Write-Host "`nStderr log size: $([math]::Round($size/1KB, 1)) KB" -ForegroundColor White
            }
        } else {
            Write-Host "Service '$ServiceName' not found." -ForegroundColor Red
        }
    }
    'logs' {
        $stdoutLog = Join-Path $logsDir "crmpro-stdout.log"
        $stderrLog = Join-Path $logsDir "crmpro-stderr.log"
        Write-Host "=== Last $LogLines lines of STDOUT ===" -ForegroundColor Cyan
        if (Test-Path $stdoutLog) {
            Get-Content $stdoutLog -Tail $LogLines
        } else {
            Write-Host "(no stdout log yet)"
        }
        Write-Host "`n=== Last $LogLines lines of STDERR ===" -ForegroundColor Yellow
        if (Test-Path $stderrLog) {
            Get-Content $stderrLog -Tail $LogLines
        } else {
            Write-Host "(no stderr log yet)"
        }
    }
}
