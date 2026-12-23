# Push DANALYTICA to GitHub
# 1. Create a new empty repo at https://github.com/new (name: danalytica)
# 2. Do NOT initialize with README (this project already has one)
# 3. Run this script and enter your GitHub username when prompted

param(
    [string]$GitHubUser = "",
    [string]$RepoName = "danalytica"
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".git")) {
    Write-Error "No git repository here. Run from the DANALYTICA project folder."
}

if (-not $GitHubUser) {
    $GitHubUser = Read-Host "Enter your GitHub username"
}

if (-not $GitHubUser) {
    Write-Error "GitHub username is required."
}

$remoteUrl = "https://github.com/$GitHubUser/$RepoName.git"

Write-Host "Remote will be: $remoteUrl" -ForegroundColor Cyan

$existing = git remote get-url origin 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "Origin already set to: $existing"
    $ans = Read-Host "Replace with $remoteUrl ? (y/N)"
    if ($ans -eq "y" -or $ans -eq "Y") {
        git remote set-url origin $remoteUrl
    }
} else {
    git remote add origin $remoteUrl
}

Write-Host "`nPushing to GitHub (you may be asked to sign in)..." -ForegroundColor Green
git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nSuccess! Repository: https://github.com/$GitHubUser/$RepoName" -ForegroundColor Green
} else {
    Write-Host "`nPush failed. Common fixes:" -ForegroundColor Yellow
    Write-Host "  - Create the repo first at https://github.com/new"
    Write-Host "  - Sign in: Git Credential Manager or Personal Access Token"
    Write-Host "  - Or use SSH: git remote set-url origin git@github.com:$GitHubUser/$RepoName.git"
}
