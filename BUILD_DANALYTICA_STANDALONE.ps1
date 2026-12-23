#Requires -Version 5.1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "DANALYTICA Standalone Build" -ForegroundColor Cyan
Write-Host "This may take 10-20 minutes on first run..." -ForegroundColor Yellow

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating virtual environment..."
    python -m venv .venv
}

$needsDeps = $false
& .\.venv\Scripts\python.exe -c "import flask, pandas, streamlit" 2>$null
if ($LASTEXITCODE -ne 0) { $needsDeps = $true }

if ($needsDeps) {
    Write-Host "Installing dependencies..."
    & .\.venv\Scripts\python.exe -m pip install --upgrade pip | Out-Null
    & .\.venv\Scripts\pip.exe install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Some dependencies failed; continuing if core packages exist in .venv"
    }
} else {
    Write-Host "Using existing .venv dependencies"
}

& .\.venv\Scripts\pip.exe install pyinstaller pillow -q 2>$null

if (-not (Test-Path "assets\danalytica.ico")) {
    Write-Host "Generating icon..."
    & .\.venv\Scripts\python.exe tools\make_icon.py
}

if (-not (Test-Path "static")) {
    New-Item -ItemType Directory -Path "static" | Out-Null
}

Write-Host "Stopping DANALYTICA processes and cleaning old build..."
Get-Process DANALYTICA -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
Remove-Item -Recurse -Force (Join-Path $Root "dist\DANALYTICA") -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force (Join-Path $Root "build") -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1

Write-Host "Running PyInstaller..."
& .\.venv\Scripts\pyinstaller.exe --noconfirm --clean danalytica.spec

$OutDir = Join-Path $Root "dist\DANALYTICA"
if ((Test-Path $OutDir) -and (Test-Path (Join-Path $OutDir "_internal\base_library.zip")) -and (Test-Path (Join-Path $OutDir "_internal\streamlit\static\index.html"))) {
    Copy-Item "DANALYTICA_DISTRIBUTION.md" $OutDir -ErrorAction SilentlyContinue
    Copy-Item "VERSION" $OutDir -Force
    "Contact: danfordkiliba@gmail.com" | Set-Content (Join-Path $OutDir "CONTACT.txt")
    Write-Host ""
    Write-Host "SUCCESS: Standalone build ready at:" -ForegroundColor Green
    Write-Host "  $OutDir\DANALYTICA.exe" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next: compile installer\danalytica_standalone.iss in Inno Setup" -ForegroundColor Yellow

    if ($env:DANALYTICA_CERT_THUMBPRINT) {
        Write-Host "Signing with certificate..." -ForegroundColor Cyan
        & (Join-Path $Root "tools\SIGN_DANALYTICA.ps1") -DistDir $OutDir
    } else {
        Write-Host "Tip: Set DANALYTICA_CERT_THUMBPRINT to auto-sign (see CODE_SIGNING.md)" -ForegroundColor DarkYellow
    }
} else {
    throw "Build failed: missing base_library.zip or streamlit static files. Close DANALYTICA.exe and retry."
}
