[CmdletBinding()]
param([switch]$UpgradeUv)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$UvCommand = Get-Command uv -ErrorAction SilentlyContinue
if (-not $UvCommand) {
    Write-Host "uv not found; installing the official Windows uv binary..."
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    $env:Path = (Join-Path $env:USERPROFILE ".local\bin") + ";" + $env:Path
    $UvCommand = Get-Command uv -ErrorAction SilentlyContinue
}
if (-not $UvCommand) { throw "uv installation failed. Install uv from https://docs.astral.sh/uv/ and retry." }

if ($UpgradeUv) {
    uv self update
    if ($LASTEXITCODE -ne 0) { throw "uv self update failed" }
}
if (-not (Test-Path (Join-Path $Root ".workbench\uv.lock"))) {
    throw "Missing .workbench\uv.lock. Use the CI-generated acceptance ZIP, which includes the tested lockfile."
}
uv sync --project (Join-Path $Root ".workbench") --locked --python 3.11
if ($LASTEXITCODE -ne 0) { throw "uv sync failed; the locked Python 3.11 environment was not installed." }
uv run --project (Join-Path $Root ".workbench") python -m compileall -q (Join-Path $Root "gyro_web") (Join-Path $Root "src\system_level") (Join-Path $Root "operator\simulator")
if ($LASTEXITCODE -ne 0) { throw "Python compile check failed" }
Write-Host "Gyro R1 uv environment ready. Next: .\scripts\run_windows_acceptance.ps1"
