@echo off
setlocal
rem Usage: setup_runtime.bat [cuda or cpu] [shared]
rem   shared - install the all-users runtime into the app folder (asks for administrator rights).
set "MODE=%~1"
if "%MODE%"=="" set "MODE=cuda"
set "SCOPE_ARGS="
if /I "%~2"=="shared" set "SCOPE_ARGS=-Shared"

echo ========================================================
echo   BS-RoFormer Infer Studio - AI Runtime Setup (%MODE%)
echo ========================================================
echo.

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_runtime.ps1" -Mode "%MODE%" -ProjectDir "%~dp0.." %SCOPE_ARGS%
if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Runtime installation failed with exit code %ERRORLEVEL%.
    if /I not "%CI%"=="true" pause
    exit /b %ERRORLEVEL%
)

echo.
echo Done! You can now launch BS-RoFormer-Infer Studio.exe.
if /I not "%CI%"=="true" pause
