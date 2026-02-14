@echo off
setlocal EnableDelayedExpansion
chcp 65001 > nul
title Screen Translator Launcher

echo [INFO] Запускаю Screen Translator...

:: 1. Пробуем активировать venv (если есть)
if exist "venv\Scripts\activate.bat" (
    echo [INFO] Использую виртуальное окружение...
    call venv\Scripts\activate
) else (
    echo [INFO] Виртуальное окружение не найдено. Использую системный Python...
)

:: 2. Проверяем Ollama
tasklist /FI "IMAGENAME eq ollama.exe" 2>NUL | find /I /N "ollama.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo [OK] Ollama уже работает.
) else (
    echo [INFO] Запускаю Ollama...
    start "" "ollama" serve
    timeout /t 5 > nul
)

:: 3. Проверка модели (быстрая)
ollama list | findstr "translategemma:4b" > nul
if errorlevel 1 (
    echo [WARNING] Модель translategemma:4b не найдена! Скачиваю...
    ollama pull translategemma:4b
)

:: 4. Запуск скрипта
echo [INFO] Интерфейс готов! Нажмите Ctrl+Q для перевода.
python main.py

if %errorlevel% neq 0 (
    echo [ERROR] Скрипт завершился с ошибкой.
    pause
)
