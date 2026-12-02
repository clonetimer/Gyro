[CmdletBinding()]
param([string]$EvidenceDir = "acceptance-results")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { throw "Run .\scripts\install_gyro_windows.ps1 first." }
$Evidence = Join-Path $Root $EvidenceDir
New-Item -ItemType Directory -Force -Path $Evidence | Out-Null
$env:GYRO_ACCEPTANCE_EVIDENCE_DIR = $Evidence
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
& $Python (Join-Path $PSScriptRoot "windows_acceptance_smoke.py")
$Code = $LASTEXITCODE
Remove-Item Env:\GYRO_ACCEPTANCE_EVIDENCE_DIR -ErrorAction SilentlyContinue
if ($Code -ne 0) { throw "Windows acceptance smoke failed. Inspect $Evidence" }
Write-Host "Acceptance smoke passed. Evidence: $Evidence"
