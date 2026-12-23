# DANALYTICA - Deploy to YOUR Production Server (PowerShell)
# Server: 46.101.81.65
# Run this script from PowerShell on Windows

Write-Host "`n════════════════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host "  🔋 DANALYTICA - Deploying to 46.101.81.65" -ForegroundColor Yellow
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host ""

# Your server details
$SERVER_IP = "46.101.81.65"
$SERVER_USER = "root"
$SERVER_PATH = "/var/www/geometrixpro"
$PROJECT_DIR = "C:\Users\KILIBA\OneDrive\Desktop\cursor\Geometallurgy101"

Write-Host "📂 Project directory: $PROJECT_DIR" -ForegroundColor Cyan
Write-Host "🌐 Target server: $SERVER_IP" -ForegroundColor Cyan
Write-Host "📁 Server path: $SERVER_PATH" -ForegroundColor Cyan
Write-Host ""
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host ""

# Step 1: Upload files
Write-Host "📤 Step 1: Uploading files to server..." -ForegroundColor Yellow
Write-Host ""

$files = @(
    @{Local="Geometallurgy101_enhanced.py"; Remote="$SERVER_PATH/"},
    @{Local="app.py"; Remote="$SERVER_PATH/"},
    @{Local="config.py"; Remote="$SERVER_PATH/"},
    @{Local="templates\dashboard.html"; Remote="$SERVER_PATH/templates/"},
    @{Local="nginx_production_complete.conf"; Remote="/tmp/"},
    @{Local=".streamlit\config_production.toml"; Remote="$SERVER_PATH/.streamlit/config.toml"},
    @{Local="deploy_production.sh"; Remote="/tmp/"}
)

foreach ($file in $files) {
    $localPath = Join-Path $PROJECT_DIR $file.Local
    $remotePath = "${SERVER_USER}@${SERVER_IP}:$($file.Remote)"
    
    Write-Host "   Uploading: $($file.Local)..." -ForegroundColor Gray
    scp $localPath $remotePath
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✅ $($file.Local)" -ForegroundColor Green
    } else {
        Write-Host "   ❌ Failed to upload $($file.Local)" -ForegroundColor Red
        exit 1
    }
}

Write-Host ""
Write-Host "✅ All files uploaded successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host ""

# Step 2: Instructions for server deployment
Write-Host "🚀 Step 2: Now run these commands on the server..." -ForegroundColor Yellow
Write-Host ""
Write-Host "Option A - Automated (Recommended):" -ForegroundColor Cyan
Write-Host "   ssh root@46.101.81.65" -ForegroundColor White
Write-Host "   chmod +x /tmp/deploy_production.sh" -ForegroundColor White
Write-Host "   sudo /tmp/deploy_production.sh" -ForegroundColor White
Write-Host ""
Write-Host "Option B - Connect now and run automatically:" -ForegroundColor Cyan
Write-Host ""

$response = Read-Host "Do you want to SSH into the server now? (y/n)"

if ($response -eq "y" -or $response -eq "Y") {
    Write-Host ""
    Write-Host "🔌 Connecting to server..." -ForegroundColor Yellow
    Write-Host ""
    
    # SSH and run deployment
    ssh "${SERVER_USER}@${SERVER_IP}" "chmod +x /tmp/deploy_production.sh && sudo /tmp/deploy_production.sh"
    
    Write-Host ""
    Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Green
    Write-Host ""
    Write-Host "🎉 Deployment Complete!" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "📋 Final Steps:" -ForegroundColor Cyan
    Write-Host "   1. Get SSL certificate (if needed):" -ForegroundColor White
    Write-Host "      ssh root@46.101.81.65" -ForegroundColor Gray
    Write-Host "      sudo certbot --nginx -d enhanced.localhost" -ForegroundColor Gray
    Write-Host ""
    Write-Host "   2. Test URLs in browser:" -ForegroundColor White
    Write-Host "      • https://localhost:5000" -ForegroundColor Gray
    Write-Host "      • https://localhost:8501" -ForegroundColor Gray
    Write-Host "      • https://enhanced.localhost ⚡" -ForegroundColor Green
    Write-Host ""
    Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "📋 Manual deployment steps:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "1. SSH into your server:" -ForegroundColor White
    Write-Host "   ssh root@46.101.81.65" -ForegroundColor Gray
    Write-Host ""
    Write-Host "2. Run the deployment script:" -ForegroundColor White
    Write-Host "   chmod +x /tmp/deploy_production.sh" -ForegroundColor Gray
    Write-Host "   sudo /tmp/deploy_production.sh" -ForegroundColor Gray
    Write-Host ""
    Write-Host "3. Get SSL certificate (if needed):" -ForegroundColor White
    Write-Host "   sudo certbot --nginx -d enhanced.localhost" -ForegroundColor Gray
    Write-Host ""
    Write-Host "4. Test in browser:" -ForegroundColor White
    Write-Host "   https://enhanced.localhost" -ForegroundColor Green
    Write-Host ""
    Write-Host "════════════════════════════════════════════════════════════════" -ForegroundColor Green
}

Write-Host ""

