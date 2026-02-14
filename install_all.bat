@echo off
setlocal EnableDelayedExpansion
chcp 65001 > nul
title Установка Screen Translator (Full Setup)

echo ==================================================
echo      Установка окружения для Screen Translator
echo ==================================================
echo.

:: 1. Проверка Python
echo [1/5] Проверка Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Python не найден!
    echo [INFO] Устанавливаю Python 3.11 через Winget...
    winget install Python.Python.3.11 --source winget --accept-source-agreements --accept-package-agreements
    if %errorlevel% neq 0 (
        echo [ERROR] Не удалось установить Python автоматически. Пожалуйста, установите его вручную с python.org.
        pause
        exit
    )
    echo [INFO] Python установлен. Возможно, потребуется перезапуск скрипта.
) else (
    echo [OK] Python найден.
)

:: 2. Проверка Ollama
echo [2/5] Проверка Ollama...
ollama --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Ollama не найдена!
    echo [INFO] Устанавливаю Ollama...
    winget install Ollama.Ollama --source winget --accept-source-agreements --accept-package-agreements
    if %errorlevel% neq 0 (
        echo [ERROR] Не удалось установить Ollama. Скачайте её с ollama.com.
        pause
        exit
    )
) else (
    echo [OK] Ollama найдена.
)

:: 3. Настройка виртуального окружения
echo [3/5] Настройка виртуального окружения...
if not exist "venv" (
    echo [INFO] Создаю папку venv...
    python -m venv venv
)
call venv\Scripts\activate

:: 4. Установка библиотек
echo [4/5] Установка библиотек Python...
echo Это может занять пару минут...

:: Устанавливаем всё необходимое одной командой
pip install --upgrade pip
pip install PyQt6 Pillow requests keyboard pystray langdetect
:: Пакеты WinRT (важен порядок и полнота)
pip install winrt-runtime winrt-Windows.Foundation winrt-Windows.Foundation.Collections winrt-Windows.Globalization winrt-Windows.Media.Ocr winrt-Windows.Graphics.Imaging winrt-Windows.Storage.Streams

:: 5. Загрузка нейросети
echo [5/5] Загрузка модели ИИ...
echo [INFO] Запускаю сервер Ollama в фоне...
start /B ollama serve >nul 2>&1
timeout /t 5 >nul

echo [INFO] Проверяю наличие translategemma:4b...
ollama list | findstr "translategemma:4b" > nul
if errorlevel 1 (
    echo [DOWNLOAD] Скачиваю модель (1.6 ГБ)...
    ollama pull translategemma:4b
) else (
    echo [OK] Модель уже загружена.
)

echo.
echo ==================================================
echo [SUCCESS] УСТАНОВКА ЗАВЕРШЕНА!
echo ==================================================
echo.
echo ВАЖНО: 
echo 1. Если вы хотите распознавать Китайский/Японский/Корейский:
echo    Зайдите в "Параметры Windows" -> "Время и язык" -> "Язык и регион".
echo    Добавьте нужный язык и убедитесь, что компонент "OCR" скачан.
echo.
echo 2. Для запуска используйте файл: start_translator.bat
echo.
pause
