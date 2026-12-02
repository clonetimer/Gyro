[CmdletBinding()]
param(
    [int]$Port = 8000,
    [string]$HostAddress = "127.0.0.1",
    [string]$ConfigPath = ""
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
$LaunchArgs = @("run_web_workbench.py", "--host", $HostAddress, "--port", "$Port")
if ($ConfigPath) { $LaunchArgs += @("--config", $ConfigPath) }
Write-Host ("Starting Gyro R1 at http://" + $HostAddress + ":" + $Port)
uv run --project (Join-Path $Root ".workbench") python @LaunchArgs
exit $LASTEXITCODE
