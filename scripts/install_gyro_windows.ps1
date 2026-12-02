[CmdletBinding()]
param([switch]$UpgradePip)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Venv = Join-Path $Root ".venv"
if (-not (Test-Path (Join-Path $Venv "Scripts\python.exe"))) {
    py -3.11 -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "Python 3.11 is required. Install Python 3.11 x64 and retry." }
}
$Python = Join-Path $Venv "Scripts\python.exe"
if ($UpgradePip) {
    & $Python -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }
}
& $Python -m pip install -r (Join-Path $Root "requirements-workbench.txt")
if ($LASTEXITCODE -ne 0) { throw "Gyro workbench dependency installation failed" }
& $Python -m compileall -q (Join-Path $Root "gyro_web") (Join-Path $Root "src\system_level") (Join-Path $Root "operator\simulator")
if ($LASTEXITCODE -ne 0) { throw "Python compile check failed" }
Write-Host "Gyro R1 environment ready. Next: .\scripts\run_windows_acceptance.ps1"
