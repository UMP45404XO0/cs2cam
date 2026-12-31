@echo off
setlocal EnableExtensions
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
pushd "%~dp0" >nul
set "ROOT=%CD%"

echo ============================================================
echo   CS2 INSIGHT Studio - cs2cam WebUI Portable Auto-Setup
echo   Mode: Tier 0 Offline Ready / Optional DeepSeek ^& Gemini
echo   Safety: R18 Steam Isolation ^& -insecure Only
echo ============================================================

set "PY_EXE="

REM 1. Prefer bundled standalone portable Python
if exist "%ROOT%\runtime\python\python.exe" (
    call :validate_python "%ROOT%\runtime\python\python.exe"
)
if defined PY_EXE goto :run_with_python

REM 2. Local .venv inside project folder
if exist "%ROOT%\.venv\Scripts\python.exe" (
    call :validate_python "%ROOT%\.venv\Scripts\python.exe"
)
if defined PY_EXE goto :run_with_python

REM 3. Bundled standalone uv.exe
if exist "%ROOT%\runtime\uv\uv.exe" (
    echo [ENV] Bundled uv detected, provisioning Python environment...
    "%ROOT%\runtime\uv\uv.exe" sync --extra mesh --extra style
    if exist "%ROOT%\.venv\Scripts\python.exe" (
        call :validate_python "%ROOT%\.venv\Scripts\python.exe"
    )
)
if defined PY_EXE goto :run_with_python

REM 4. System uv on PATH
where uv >nul 2>nul
if not errorlevel 1 (
    uv --version >nul 2>nul
    if not errorlevel 1 goto :run_sys_uv
)

REM 5. System python.exe on PATH - skip Microsoft Store WindowsApps stub
for /f "delims=" %%I in ('where python 2^>nul') do (
    echo "%%~I" | findstr /i "\WindowsApps\" >nul
    if errorlevel 1 call :validate_python "%%~I"
    if defined PY_EXE goto :run_with_python
)

REM 6. Windows py launcher
where py >nul 2>nul
if not errorlevel 1 (
    for /f "delims=" %%I in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do (
        call :validate_python "%%~I"
        if defined PY_EXE goto :run_with_python
    )
)

echo.
echo [ERROR] No usable Python 3.11+ or bundled runtime found.
echo [HINT-1] Download cs2cam-*-win64-portable.zip with bundled Python and deps.
echo [HINT-2] Or install uv in PowerShell: irm https://astral.sh/uv/install.ps1 ^| iex
echo.
popd >nul
pause
exit /b 1

:run_sys_uv
echo [ENV] System uv detected, launching cs2cam-studio...
uv run cs2cam-studio %*
set "RC=%errorlevel%"
if "%RC%"=="0" (
    popd >nul
    exit /b 0
)
echo [SETUP] Syncing dependencies via uv...
uv sync --extra mesh --extra style
if not errorlevel 1 (
    uv run cs2cam-studio %*
    set "RC=%errorlevel%"
    if "%RC%"=="0" (
        popd >nul
        exit /b 0
    )
)
goto :failed

:validate_python
if defined PY_EXE exit /b 0
"%~1" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
if not errorlevel 1 set "PY_EXE=%~1"
exit /b 0

:run_with_python
set "PYTHONPATH=%ROOT%\src;%PYTHONPATH%"
if exist "%ROOT%\scripts\bootstrap_studio.py" (
    "%PY_EXE%" "%ROOT%\scripts\bootstrap_studio.py" --root "%ROOT%"
)
set "RC=%errorlevel%"
if not "%RC%"=="0" goto :failed
"%PY_EXE%" -m cs2cam.webui %*
set "RC=%errorlevel%"
if "%RC%"=="0" (
    popd >nul
    exit /b 0
)

:failed
echo.
echo [ERROR] Studio exited with code %RC%.
echo [HINT] Ensure the portable zip is fully extracted including runtime\python.
popd >nul
pause
exit /b %RC%
