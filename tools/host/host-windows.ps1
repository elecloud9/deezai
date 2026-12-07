# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
# host-windows.ps1 - share DeezAI from this Windows PC with other people on your HOME network,
# each with their own account. (For a server or for people outside your home, use tools/host/host-linux.sh
# on a Linux VM or Raspberry Pi instead: see docs/hosting.md.)
#
#   .\tools\host\host-windows.ps1 -Owner alice             # first time: owner account, firewall rule, start
#   .\tools\host\host-windows.ps1                          # later: start sharing again
#   .\tools\host\host-windows.ps1 -AddAccount bob -Role user
#   .\tools\host\host-windows.ps1 -StartAtLogon            # also start sharing automatically when you sign in
#   .\tools\host\host-windows.ps1 -Stop                    # remove the firewall rule and the automatic start
#
# What it does: keeps a fixed network key (so the link people bookmark keeps working), makes sure an owner
# account exists, adds ONE Windows Firewall rule for DeezAI's port on Private networks from your own subnet only,
# and starts DeezAI on the network. DeezAI itself still refuses to share when it is not on a home network
# (remember your home once with .\tools\start-deezai.ps1 -RememberHome).
# The firewall rule and -StartAtLogon need an Administrator PowerShell; everything else does not.
param(
    [string]$Owner,
    [string]$AddAccount,
    [ValidateSet('owner', 'user', 'viewer')][string]$Role = 'user',
    [int]$Port = 8765,
    [switch]$StartAtLogon,
    [switch]$Stop
)
$ErrorActionPreference = 'Stop'
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location $root
$py = if (Test-Path '.\.venv\Scripts\python.exe') { '.\.venv\Scripts\python.exe' } else { 'py' }
$ruleName = "DeezAI dashboard (home network, port $Port)"
$taskName = 'DeezAI home sharing'
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if ($Stop) {
    if ($isAdmin) {
        Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue | Remove-NetFirewallRule
        Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
        Write-Host 'Firewall rule and automatic start removed. DeezAI now stays on this computer only.' -ForegroundColor Green
    } else { Write-Host 'Run this in an Administrator PowerShell to remove the firewall rule.' -ForegroundColor Yellow }
    exit 0
}

if ($AddAccount) {
    & $py deezai.py --add-account $AddAccount --role $Role
    exit $LASTEXITCODE
}

# 1. A fixed network key, readable by this Windows user only
New-Item -ItemType Directory -Force -Path '.\deezai_data' | Out-Null
$keyFile = '.\deezai_data\ui_key.txt'
if (-not (Test-Path $keyFile)) {
    $bytes = New-Object byte[] 18
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $k = [Convert]::ToBase64String($bytes).Replace('+', '-').Replace('/', '_').TrimEnd('=')
    Set-Content -Path $keyFile -Value $k -NoNewline
    icacls $keyFile /inheritance:r /grant:r "$($env:USERNAME):(R,W)" | Out-Null
}
$key = (Get-Content $keyFile -Raw).Trim()

# 2. An owner account
$list = & $py deezai.py --list-accounts 2>$null
if (-not ($list -match '\sowner\s')) {
    if (-not $Owner) { $Owner = Read-Host 'Owner username (3-40 characters, no spaces)' }
    & $py deezai.py --add-account $Owner --role owner
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

# 3. One firewall rule: this port, Private networks, your own subnet only
if ($isAdmin) {
    if (-not (Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue)) {
        New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Action Allow -Protocol TCP -LocalPort $Port `
            -Profile Private -RemoteAddress LocalSubnet | Out-Null
        Write-Host "Firewall: allowed port $Port from your home network only (Private profile, local subnet)." -ForegroundColor Green
    }
    if ($StartAtLogon) {
        $action = New-ScheduledTaskAction -Execute 'powershell.exe' -WorkingDirectory $root `
            -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Port $Port"
        Register-ScheduledTask -TaskName $taskName -Action $action -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME) `
            -Settings (New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries) -Force | Out-Null
        Write-Host "DeezAI will start sharing when $env:USERNAME signs in." -ForegroundColor Green
    }
} else {
    Write-Host "Not an Administrator PowerShell: no firewall rule added. If others cannot connect, run this once as Administrator." -ForegroundColor Yellow
}

# 4. Make sure your network is marked Private (Public networks block sharing, which is right in cafes)
$prof = Get-NetConnectionProfile -ErrorAction SilentlyContinue | Select-Object -First 1
if ($prof -and $prof.NetworkCategory -ne 'Private') {
    Write-Host "Your network '$($prof.Name)' is marked $($prof.NetworkCategory). At home, set it to Private in Settings > Network & internet." -ForegroundColor Yellow
}

# 5. Start, and show the links people use
$ips = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -match '^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)' } | Select-Object -ExpandProperty IPAddress
Write-Host ''
Write-Host 'People on your home network open (and sign in with their own account):' -ForegroundColor Cyan
foreach ($ip in $ips) { Write-Host "   http://${ip}:$Port/?k=$key" }
Write-Host "   http://$($env:COMPUTERNAME):$Port/?k=$key"
Write-Host 'Add someone:  .\tools\host\host-windows.ps1 -AddAccount NAME -Role user   (or as owner: dashboard > Host & accounts)'
Write-Host 'Ctrl+C stops sharing.'
& $py deezai.py --ui --place auto --ui-host 0.0.0.0 --ui-port $Port --ui-key $key
