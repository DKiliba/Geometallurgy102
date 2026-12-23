@echo off
REM =================================================================
REM Upload ALL Missing Template Files
REM Server: 46.101.81.65
REM =================================================================

echo.
echo ================================================================
echo   UPLOADING ALL TEMPLATE FILES
echo ================================================================
echo.

cd /d "%~dp0"

echo Current directory: %CD%
echo.
echo Uploading all templates to: root@46.101.81.65:/var/www/geometrixpro/templates/
echo.

echo [1/16] Uploading login.html...
pscp templates\login.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 echo ERROR: Failed to upload login.html

echo [2/16] Uploading register.html...
pscp templates\register.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 echo ERROR: Failed to upload register.html

echo [3/16] Uploading base.html...
pscp templates\base.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 echo ERROR: Failed to upload base.html

echo [4/16] Uploading dashboard.html...
pscp templates\dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 echo ERROR: Failed to upload dashboard.html

echo [5/16] Uploading index.html...
pscp templates\index.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 echo ERROR: Failed to upload index.html

echo [6/16] Uploading profile.html...
pscp templates\profile.html root@46.101.81.65:/var/www/geometrixpro/templates/
if errorlevel 1 echo ERROR: Failed to upload profile.html

echo [7/16] Uploading admin_dashboard.html...
if exist templates\admin_dashboard.html (
    pscp templates\admin_dashboard.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload admin_dashboard.html
) else (
    echo SKIP: admin_dashboard.html not found
)

echo [8/16] Uploading pricing.html...
if exist templates\pricing.html (
    pscp templates\pricing.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload pricing.html
) else (
    echo SKIP: pricing.html not found
)

echo [9/16] Uploading consultation.html...
if exist templates\consultation.html (
    pscp templates\consultation.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload consultation.html
) else (
    echo SKIP: consultation.html not found
)

echo [10/16] Uploading forgot_password.html...
if exist templates\forgot_password.html (
    pscp templates\forgot_password.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload forgot_password.html
) else (
    echo SKIP: forgot_password.html not found
)

echo [11/16] Uploading reset_password.html...
if exist templates\reset_password.html (
    pscp templates\reset_password.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload reset_password.html
) else (
    echo SKIP: reset_password.html not found
)

echo [12/16] Uploading subscription_management.html...
if exist templates\subscription_management.html (
    pscp templates\subscription_management.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload subscription_management.html
) else (
    echo SKIP: subscription_management.html not found
)

echo [13/16] Uploading upgrade_subscription.html...
if exist templates\upgrade_subscription.html (
    pscp templates\upgrade_subscription.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload upgrade_subscription.html
) else (
    echo SKIP: upgrade_subscription.html not found
)

echo [14/16] Uploading payment_status.html...
if exist templates\payment_status.html (
    pscp templates\payment_status.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload payment_status.html
) else (
    echo SKIP: payment_status.html not found
)

echo [15/16] Uploading tool_embedded.html...
if exist templates\tool_embedded.html (
    pscp templates\tool_embedded.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload tool_embedded.html
) else (
    echo SKIP: tool_embedded.html not found
)

echo [16/16] Uploading scheduled_tasks.html...
if exist templates\scheduled_tasks.html (
    pscp templates\scheduled_tasks.html root@46.101.81.65:/var/www/geometrixpro/templates/
    if errorlevel 1 echo ERROR: Failed to upload scheduled_tasks.html
) else (
    echo SKIP: scheduled_tasks.html not found
)

echo.
echo ================================================================
echo   ALL TEMPLATES UPLOADED!
echo ================================================================
echo.
echo Next steps:
echo   1. Set permissions (run SET_PERMISSIONS.bat or manually)
echo   2. Restart Flask service
echo   3. Test website: https://localhost:5000/login
echo.
pause

