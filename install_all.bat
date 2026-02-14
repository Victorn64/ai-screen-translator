@echo off
setlocal EnableExtensions
chcp 65001 > nul
title Screen Translator Setup

set "ROOT=%~dp0"
set "MODEL_NAME=translategemma:4b"
set "VENV_DIR=%ROOT%venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
cd /d "%ROOT%"

echo ==================================================
echo           Screen Translator Full Setup
echo ==================================================
echo.

rem 1) Check Python
echo [1/5] Checking Python...
where python > nul 2>&1
if errorlevel 1 (
    echo [WARN] Python was not found in PATH.
    echo [INFO] Installing Python 3.11 via winget...
    winget install Python.Python.3.11 --source winget --accept-source-agreements --accept-package-agreements
    if errorlevel 1 (
        echo [ERROR] Python installation failed.
        echo [INFO] Install Python manually from https://python.org and rerun this script.
        goto FAIL
    )
    where python > nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python is still unavailable in PATH after installation.
        echo [INFO] Reopen terminal and run install_all.bat again.
        goto FAIL
    )
)
for /f "delims=" %%v in ('python --version 2^>^&1') do set "PY_VER=%%v"
echo [OK] %PY_VER%

rem 2) Check Ollama
echo [2/5] Checking Ollama...
where ollama > nul 2>&1
if errorlevel 1 (
    echo [WARN] Ollama was not found in PATH.
    echo [INFO] Installing Ollama via winget...
    winget install Ollama.Ollama --source winget --accept-source-agreements --accept-package-agreements
    if errorlevel 1 (
        echo [ERROR] Ollama installation failed.
        echo [INFO] Install manually from https://ollama.com and rerun this script.
        goto FAIL
    )
    where ollama > nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Ollama is still unavailable in PATH after installation.
        echo [INFO] Reopen terminal and run install_all.bat again.
        goto FAIL
    )
)
for /f "delims=" %%v in ('ollama --version 2^>^&1') do set "OLLAMA_VER=%%v"
echo [OK] %OLLAMA_VER%

rem 3) Prepare virtual environment
echo [3/5] Preparing virtual environment...
if not exist "%VENV_PY%" (
    echo [INFO] Creating venv...
    python -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        goto FAIL
    )
)
if not exist "%VENV_PY%" (
    echo [ERROR] venv python executable was not found.
    goto FAIL
)
echo [OK] venv is ready.

rem 4) Install Python dependencies
echo [4/5] Installing Python dependencies...
echo [INFO] This may take a few minutes...
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 (
    echo [ERROR] Failed to upgrade pip.
    goto FAIL
)

if exist "%ROOT%requirements.txt" (
    "%VENV_PY%" -m pip install -r "%ROOT%requirements.txt"
    if errorlevel 1 (
        echo [ERROR] Failed to install packages from requirements.txt.
        goto FAIL
    )
) else (
    "%VENV_PY%" -m pip install PyQt6 Pillow requests keyboard pystray langdetect winrt-runtime winrt-Windows.Foundation winrt-Windows.Foundation.Collections winrt-Windows.Globalization winrt-Windows.Media.Ocr winrt-Windows.Graphics.Imaging winrt-Windows.Storage.Streams
    if errorlevel 1 (
        echo [ERROR] Failed to install required Python packages.
        goto FAIL
    )
)
echo [OK] Python dependencies installed.

rem 5) Start Ollama and ensure model exists
echo [5/5] Ensuring model is available...
call :is_ollama_ready
if errorlevel 1 (
    echo [INFO] Ollama server is not running. Starting: ollama serve
    start "Ollama Server" /MIN cmd /c "ollama serve"
    call :wait_for_ollama 30
    if errorlevel 1 (
        echo [ERROR] Ollama server did not become ready.
        echo [INFO] Try running manually: ollama serve
        goto FAIL
    )
)
echo [OK] Ollama server is ready.

echo [INFO] Checking model %MODEL_NAME%...
ollama show %MODEL_NAME% > nul 2>&1
if errorlevel 1 (
    echo [DOWNLOAD] Downloading model %MODEL_NAME%...
    ollama pull %MODEL_NAME%
    if errorlevel 1 (
        echo [ERROR] Failed to download model %MODEL_NAME%.
        goto FAIL
    )
) else (
    echo [OK] Model %MODEL_NAME% already exists.
)

echo.
echo ==================================================
echo [SUCCESS] SETUP COMPLETED
echo ==================================================
echo [INFO] Run start_translator.bat to launch the app.
echo.
pause
exit /b 0

:is_ollama_ready
ollama list > nul 2>&1
exit /b %ERRORLEVEL%

:wait_for_ollama
set /a "TRIES=%~1"
if "%TRIES%"=="" set /a "TRIES=20"
set /a "I=0"
:WAIT_LOOP
call :is_ollama_ready
if not errorlevel 1 exit /b 0
set /a "I+=1"
if %I% geq %TRIES% exit /b 1
timeout /t 1 /nobreak > nul
goto WAIT_LOOP

:FAIL
echo.
echo [FAILED] Setup did not complete.
pause
exit /b 1
