@echo off
setlocal EnableExtensions
chcp 65001 > nul
title Screen Translator Launcher

set "ROOT=%~dp0"
set "MODEL_NAME=translategemma:4b"
cd /d "%ROOT%"

echo [INFO] Starting Screen Translator...

rem 1) Select Python executable
set "PYTHON_EXE="
if exist "%ROOT%venv\Scripts\python.exe" (
    set "PYTHON_EXE=%ROOT%venv\Scripts\python.exe"
    echo [OK] Using venv Python.
) else (
    where python > nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python is not found in PATH.
        echo [INFO] Run install_all.bat first.
        goto FAIL
    )
    set "PYTHON_EXE=python"
    echo [WARN] venv is missing, using system Python.
)

rem 2) Check Ollama CLI
where ollama > nul 2>&1
if errorlevel 1 (
    echo [ERROR] Ollama is not found in PATH.
    echo [INFO] Install Ollama or run install_all.bat.
    goto FAIL
)

rem 3) Ensure Ollama server is ready
call :is_ollama_ready
if not errorlevel 1 (
    echo [OK] Ollama server is already running.
    goto CHECK_MODEL
)

echo [INFO] Ollama server is not responding. Starting: ollama serve
start "Ollama Server" /MIN cmd /c "ollama serve"

echo [INFO] Waiting for Ollama (up to 20 sec)...
call :wait_for_ollama 20
if errorlevel 1 (
    echo [ERROR] Ollama did not become ready in time.
    echo [INFO] Try running manually: ollama serve
    goto FAIL
)
echo [OK] Ollama server is ready.

rem 4) Check model
:CHECK_MODEL
echo [INFO] Checking model %MODEL_NAME%...
ollama show %MODEL_NAME% > nul 2>&1
if errorlevel 1 (
    echo [WARN] Model %MODEL_NAME% was not found.
    echo [INFO] Running: ollama pull %MODEL_NAME%
    ollama pull %MODEL_NAME%
    if errorlevel 1 (
        echo [ERROR] Failed to download model %MODEL_NAME%.
        goto FAIL
    )
)
echo [OK] Model is ready.

rem 5) Start application
echo [INFO] Starting main.py...
"%PYTHON_EXE%" "%ROOT%main.py"
set "APP_EXIT=%ERRORLEVEL%"

if not "%APP_EXIT%"=="0" (
    echo.
    echo [ERROR] Application exited with code %APP_EXIT%.
    goto FAIL
)

echo [INFO] Application exited successfully.
exit /b 0

:is_ollama_ready
ollama list > nul 2>&1
exit /b %ERRORLEVEL%

:wait_for_ollama
set /a "TRIES=%~1"
if "%TRIES%"=="" set /a "TRIES=15"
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
echo [FAILED] Launch was not completed.
pause
exit /b 1
