#Requires -Version 5.1
<#
.SYNOPSIS
  Sign DANALYTICA executables to reduce Windows SmartScreen warnings.

.DESCRIPTION
  Requires a code signing certificate installed in CurrentUser\My or LocalMachine\My.
  Set env var DANALYTICA_CERT_THUMBPRINT to your certificate thumbprint, or pass -Thumbprint.

.EXAMPLE
  $env:DANALYTICA_CERT_THUMBPRINT = "YOUR_CERT_THUMBPRINT"
  .\tools\SIGN_DANALYTICA.ps1

.EXAMPLE
  .\tools\SIGN_DANALYTICA.ps1 -Thumbprint "YOUR_CERT_THUMBPRINT" -SignInstaller
#>
param(
    [string]$Thumbprint = $env:DANALYTICA_CERT_THUMBPRINT,
    [switch]$SignInstaller,
    [string]$DistDir = (Join-Path (Split-Path -Parent $PSScriptRoot) "dist\DANALYTICA")
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

function Find-SignTool {
    $kits = "${env:ProgramFiles(x86)}\Windows Kits\10\bin"
    if (Test-Path $kits) {
        $latest = Get-ChildItem $kits -Directory | Sort-Object Name -Descending | Select-Object -First 1
        $tool = Join-Path $latest.FullName "x64\signtool.exe"
        if (Test-Path $tool) { return $tool }
    }
    $cmd = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

if (-not $Thumbprint) {
    Write-Host "No certificate thumbprint provided." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "To reduce SmartScreen warnings you need an Authenticode code signing certificate."
    Write-Host "Options:"
    Write-Host "  1. Purchase from DigiCert, Sectigo, SSL.com (~`$200-400/year)"
    Write-Host "  2. Azure Trusted Signing (Microsoft, pay-as-you-go)"
    Write-Host ""
    Write-Host "After installing the certificate:"
    Write-Host '  $env:DANALYTICA_CERT_THUMBPRINT = "PASTE_THUMBPRINT_HERE"'
    Write-Host "  .\tools\SIGN_DANALYTICA.ps1"
    Write-Host ""
    Write-Host "List installed code-signing certs:"
    Write-Host '  Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert | Format-Table Subject, Thumbprint'
    exit 1
}

$signtool = Find-SignTool
if (-not $signtool) {
    Write-Error "signtool.exe not found. Install Windows SDK (Signing Tools for Desktop Apps)."
}

$files = @()
$exe = Join-Path $DistDir "DANALYTICA.exe"
if (Test-Path $exe) { $files += $exe }

if ($SignInstaller) {
    $setup = Get-ChildItem (Join-Path $Root "dist") -Filter "DANALYTICA_Setup_Standalone.exe" -ErrorAction SilentlyContinue
    if ($setup) { $files += $setup.FullName }
}

if ($files.Count -eq 0) {
    Write-Error "No files to sign. Run BUILD_DANALYTICA_STANDALONE.ps1 first."
}

$ts = "http://timestamp.digicert.com"
foreach ($f in $files) {
    Write-Host "Signing: $f" -ForegroundColor Cyan
    & $signtool sign /sha1 $Thumbprint /tr $ts /td sha256 /fd sha256 /a $f
    if ($LASTEXITCODE -ne 0) { Write-Error "Signing failed for $f" }
    & $signtool verify /pa $f
    Write-Host "  Verified OK" -ForegroundColor Green
}

Write-Host "Signing complete." -ForegroundColor Green
