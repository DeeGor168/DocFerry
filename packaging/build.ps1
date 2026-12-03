param([switch]$SkipPackage)

# 原生程序会把日志写到 stderr，这里不能用 Stop，统一靠退出码判断
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"

Write-Host "[1/2] Building exe with PyInstaller..."
& $python -m PyInstaller --noconfirm --clean `
    --distpath (Join-Path $root "dist") `
    --workpath (Join-Path $root "build") `
    (Join-Path $PSScriptRoot "DocFerry.spec")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

if ($SkipPackage) { Write-Host "Skip installer."; exit 0 }

Write-Host "[2/2] Building installer with Inno Setup..."
$isccCandidates = @(
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe"
)
$iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "ISCC.exe not found. Install Inno Setup 6 first." }

& $iscc (Join-Path $PSScriptRoot "installer.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup build failed." }

Write-Host "Done. Output: $root\installer_output"
