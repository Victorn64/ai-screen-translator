@echo off
setlocal EnableDelayedExpansion
chcp 65001 > nul
title Screen Translator Launcher

:: 1. Указываем путь к моделям для текущего сеанса
set "OLLAMA_MODELS=G:\OllamaModels"

echo [INFO] Запускаю Screen Translator...

:: 2. Проверка окружения
if exist "venv\Scripts\activate.bat" (
    echo [OK] Использую виртуальное окружение.
    call venv\Scripts\activate
) else (
    echo [INFO] Виртуальное окружение не найдено, использую глобальный Python.
)

:: 3. Проверка Ollama
netstat -ano | findstr :11434 > nul
if %ERRORLEVEL% equ 0 (
    echo [OK] Ollama уже работает.
    goto CHECK_MODEL
)

echo [INFO] Запускаю Ollama (появится в трее)...
:: Запускаем без 'serve', чтобы открылось GUI-приложение с иконкой
start "" "ollama"

echo [INFO] Ожидание инициализации...
set retry_count=0
:WAIT_OLLAMA
timeout /t 2 > nul
netstat -ano | findstr :11434 > nul
if %ERRORLEVEL% equ 0 (
    echo [OK] Ollama готова.
    goto CHECK_MODEL
)
set /a retry_count+=1
if %retry_count% gtr 15 (
    echo [ERROR] Не удалось дождаться запуска Ollama.
    pause
    exit /b
)
goto WAIT_OLLAMA

:CHECK_MODEL
:: 4. Проверка модели
ollama show translategemma:4b > nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [WARNING] Модель translategemma:4b не найдена.
    echo [INFO] Проверьте путь: %OLLAMA_MODELS%
    pause
) else (
    echo [OK] Модель подтверждена.
)

:: 5. Запуск программы
echo [INFO] Запускаю main.py...
python main.py

if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Код ошибки Python: %ERRORLEVEL%.
    pause
)
pause