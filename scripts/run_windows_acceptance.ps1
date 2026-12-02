[CmdletBinding()]
param([string]$EvidenceDir = "acceptance-results")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Evidence = Join-Path $Root $EvidenceDir
New-Item -ItemType Directory -Force -Path $Evidence | Out-Null
$env:GYRO_ACCEPTANCE_EVIDENCE_DIR = $Evidence
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
uv run --project (Join-Path $Root ".workbench") python (Join-Path $PSScriptRoot "windows_acceptance_smoke.py")
$Code = $LASTEXITCODE
Remove-Item Env:\GYRO_ACCEPTANCE_EVIDENCE_DIR -ErrorAction SilentlyContinue
if ($Code -ne 0) { throw "Windows acceptance smoke failed. Inspect $Evidence" }
Write-Host "Acceptance smoke passed. Evidence: $Evidence"
