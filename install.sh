#!/bin/bash

echo "===================================="
echo "Voice Summary Bot - Installer"
echo "===================================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python not found! Install Python 3.11+ first."
    exit 1
fi
echo "[1/5] Python found! $(python3 --version)"
echo ""

# Check FFmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "[WARNING] FFmpeg not found!"
    echo "Install FFmpeg:"
    echo "  Linux: sudo apt install ffmpeg"
    echo "  macOS: brew install ffmpeg"
    echo ""
else
    echo "[1/5] FFmpeg found!"
fi
echo ""

# Create Virtual Environment
echo "[2/5] Creating virtual environment..."
python3 -m venv .venv
echo ""

# Activate Virtual Environment
echo "[3/5] Activating virtual environment..."
source .venv/bin/activate
echo ""

# Install Dependencies
echo "[4/5] Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo ""

# Copy .env.example
echo "[5/5] Setting up .env file..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "===================================="
    echo "IMPORTANT: Edit .env file!"
    echo "===================================="
    echo "1. Add your BOT_TOKEN from @BotFather"
    echo "2. Add AI API key (DeepSeek recommended)"
    echo "3. Add your ADMIN_IDS (Telegram ID)"
    echo "===================================="
    echo ""
else
    echo ".env already exists, skipping..."
fi

echo ""
echo "===================================="
echo "Installation complete!"
echo "===================================="
echo ""
echo "Next steps:"
echo "  1. Edit .env file with your tokens"
echo "  2. Run: python main.py"
echo ""
