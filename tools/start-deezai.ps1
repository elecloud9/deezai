# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
# Start DeezAI's dashboard, home-aware.
#
#   .\tools\start-deezai.ps1                  # auto: full features on your home router, away rules anywhere else
#   .\tools\start-deezai.ps1 -RememberHome    # run once at home: remember this router as home
#   .\tools\start-deezai.ps1 -Tablet          # at home: also open it from your phone/tablet (key link)
#   .\tools\start-deezai.ps1 -Place away      # force away rules (university, cafe, work)
#   .\tools\start-deezai.ps1 -Place home      # force home rules
param(
    [ValidateSet('auto', 'home', 'away')][string]$Place = 'auto',
    [switch]$Tablet,
    [switch]$RememberHome,
    [switch]$ForgetHomes
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$py = if (Test-Path '.\.venv\Scripts\python.exe') { '.\.venv\Scripts\python.exe' } else { 'py' }

if ($RememberHome) { & $py deezai.py --remember-home; exit $LASTEXITCODE }
if ($ForgetHomes)  { & $py deezai.py --forget-homes;  exit $LASTEXITCODE }

$argv = @('deezai.py', '--ui', '--place', $Place)
if ($Tablet) { $argv += @('--ui-host', '0.0.0.0') }   # ignored away from home: the dashboard then stays on this computer
Write-Host "Starting DeezAI ($Place). Open http://127.0.0.1:8765/ - Ctrl+C stops it." -ForegroundColor Cyan
& $py @argv
