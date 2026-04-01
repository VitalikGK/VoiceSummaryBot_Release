@echo off
echo ====================================
echo Voice Summary Bot - Installer
echo ====================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! Install Python 3.11+ first.
    pause
    exit /b 1
)
echo [1/5] Python found!
echo.

REM Check FFmpeg
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo [WARNING] FFmpeg not found!
    echo Install FFmpeg:
    echo   Windows: winget install ffmpeg
    echo   Linux: sudo apt install ffmpeg
    echo   macOS: brew install ffmpeg
    echo.
) else (
    echo [1/5] FFmpeg found!
)
echo.

REM Create Virtual Environment
echo [2/5] Creating virtual environment...
python -m venv .venv
echo.

REM Activate Virtual Environment
echo [3/5] Activating virtual environment...
call .venv\Scripts\activate.bat
echo.

REM Install Dependencies
echo [4/5] Installing dependencies...
pip install --upgrade pip
pip install -r requirements.txt
echo.

REM Copy .env.example
echo [5/5] Setting up .env file...
if not exist .env (
    copy .env.example .env
    echo.
    echo ====================================
    echo IMPORTANT: Edit .env file!
    echo ====================================
    echo 1. Add your BOT_TOKEN from @BotFather
    echo 2. Add AI API key (DeepSeek recommended)
    echo 3. Add your ADMIN_IDS (Telegram ID)
    echo ====================================
    echo.
) else (
    echo .env already exists, skipping...
)

echo.
echo ====================================
echo Installation complete!
echo ====================================
echo.
echo Next steps:
echo   1. Edit .env file with your tokens
echo   2. Run: python main.py
echo.
pause
