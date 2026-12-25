# Start this copy with the Python environment that already works
# in the neighbouring Geometallurgy101 folder. Port 8502 avoids the tool on 8501.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Candidates = @(
    (Join-Path $Root ".venv\Scripts\python.exe"),
    (Join-Path $Root "..\Geometallurgy101\.venv\Scripts\python.exe")
)

$Python = $Candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $Python) {
    Write-Host "Python was not found." -ForegroundColor Red
    Write-Host "Expected one of:"
    $Candidates | ForEach-Object { Write-Host "  $_" }
    Write-Host ""
    Write-Host "From this folder, create the local environment from the working tool:"
    Write-Host '  Copy-Item -Recurse -Force "..\Geometallurgy101\.venv" ".\.venv"'
    exit 1
}

$App = Join-Path $Root "Geometallurgy1011_enhanced.py"
if (-not (Test-Path -LiteralPath $App)) {
    Write-Host "Missing $App" -ForegroundColor Red
    exit 1
}

Write-Host "Using $Python"
Write-Host "Open http://localhost:8502"
& $Python -m streamlit run $App --server.port 8502 --server.address localhost
exit $LASTEXITCODE
