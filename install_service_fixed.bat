@echo off
REM Business Card Reader Service Installation Script (FIXED)
REM Run this as Administrator

echo Installing Business Card Reader Windows Service...
echo.

REM CRITICAL: Paths with spaces must be quoted in NSSM
REM Use short path format or proper quoting

REM Find Python path
for /f "tokens=*" %%i in ('where python') do set PYTHON_PATH=%%i
echo Found Python at: %PYTHON_PATH%

REM Set paths (using quotes for spaces)
set "INSTALL_DIR=C:\CARD Reader"
set "SCRIPT_PATH=C:\CARD Reader\src\main.py"

REM Install the service with quoted paths
nssm install BusinessCardReader "%PYTHON_PATH%" "\"%SCRIPT_PATH%\""

REM Set the working directory (must be quoted)
nssm set BusinessCardReader AppDirectory "%INSTALL_DIR%"

REM Set description
nssm set BusinessCardReader Description "Automated business card reader that monitors Gmail and creates Google Contacts"

REM Set startup type to automatic
nssm set BusinessCardReader Start SERVICE_AUTO_START

REM Configure output logging (quoted paths)
nssm set BusinessCardReader AppStdout "%INSTALL_DIR%\service.log"
nssm set BusinessCardReader AppStderr "%INSTALL_DIR%\service_errors.log"

REM Set log rotation (append mode)
nssm set BusinessCardReader AppStdoutCreationDisposition 4
nssm set BusinessCardReader AppStderrCreationDisposition 4

REM Set restart behavior (restart on failure after 60 seconds)
nssm set BusinessCardReader AppExit Default Restart
nssm set BusinessCardReader AppRestartDelay 60000

REM Set environment variables path
nssm set BusinessCardReader AppEnvironmentExtra "PYTHONPATH=%INSTALL_DIR%"

echo.
echo Service installed!
echo.
echo IMPORTANT: Now configure the service to run under your user account:
echo   1. Open Services (services.msc)
echo   2. Find "BusinessCardReader"
echo   3. Right-click -> Properties -> Log On tab
echo   4. Select "This account" and enter your Windows credentials
echo   5. Click OK
echo.
echo Then start the service:
echo   nssm start BusinessCardReader
echo.
echo To check status:
echo   nssm status BusinessCardReader
echo.
echo To view logs:
echo   type "C:\CARD Reader\service.log"
echo.
pause
