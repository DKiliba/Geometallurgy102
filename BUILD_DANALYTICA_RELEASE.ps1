#Requires -Version 5.1
<#
.SYNOPSIS
  Build a distributable DANALYTICA release ZIP for Windows.
#>
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ReleaseDir = Join-Path $ProjectRoot "release"
$ZipPath = Join-Path $ProjectRoot "DANALYTICA-v1.0.0-win64.zip"

$ExcludeDirs = @('.venv', '__pycache__', '.git', 'release', 'backups', 'catboost_info', 'logs', 'node_modules')
$ExcludeFiles = @('*.pyc', '*.db', 'DANALYTICA-v*.zip')

Write-Host "Building DANALYTICA release..." -ForegroundColor Cyan

if (Test-Path $ReleaseDir) { Remove-Item $ReleaseDir -Recurse -Force }
New-Item -ItemType Directory -Path $ReleaseDir | Out-Null

robocopy $ProjectRoot $ReleaseDir /E /XD $ExcludeDirs /XF $ExcludeFiles /NFL /NDL /NJH /NJS /nc /ns /np | Out-Null

"1.0.0" | Set-Content (Join-Path $ReleaseDir "VERSION")

if (Test-Path $ZipPath) { Remove-Item $ZipPath -Force }
Compress-Archive -Path "$ReleaseDir\*" -DestinationPath $ZipPath -Force

Write-Host "Release created: $ZipPath" -ForegroundColor Green
Write-Host "Users should unzip and run INSTALL_DANALYTICA.bat" -ForegroundColor Yellow
