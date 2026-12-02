[CmdletBinding()]
param(
    [int]$Port = 8000,
    [string]$HostAddress = "127.0.0.1",
    [string]$ConfigPath = ""
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    throw "Virtual environment not found. Run .\scripts\install_gyro_windows.ps1 first."
}
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
$LaunchArgs = @("run_web_workbench.py", "--host", $HostAddress, "--port", "$Port")
if ($ConfigPath) { $LaunchArgs += @("--config", $ConfigPath) }
Write-Host ("Starting Gyro R1 at http://" + $HostAddress + ":" + $Port)
& $Python @Args
exit $LASTEXITCODE
