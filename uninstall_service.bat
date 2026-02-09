@echo off
REM Business Card Reader Service Uninstallation Script
REM Run this as Administrator

echo Stopping and removing Business Card Reader Windows Service...
echo.

REM Stop the service
nssm stop BusinessCardReader

REM Remove the service
nssm remove BusinessCardReader confirm

echo.
echo Service removed successfully!
echo.
pause
