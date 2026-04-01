# 🚀 Voice Summary Bot - Quick Start

## 1. Установка (5 минут)

### Windows:
```bash
VoiceSummaryBot_Release\install.bat
```

### Linux/macOS:
```bash
cd VoiceSummaryBot_Release
chmod +x install.sh
./install.sh
```

## 2. Настройка (3 минуты)

### Откройте `.env` и заполните:

```env
BOT_TOKEN=1234567890:AABBccDDeeFFggHHiiJJkkLLmmNNooP
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
ADMIN_IDS=1478515584
```

### Где взять:

**BOT_TOKEN:**
1. Откройте @BotFather в Telegram
2. Отправьте `/newbot`
3. Введите имя и username
4. Скопируйте токен

**DEEPSEEK_API_KEY:**
1. Откройте https://platform.deepseek.com/api_keys
2. Зарегистрируйтесь
3. Создайте API Key
4. Скопируйте ключ

**ADMIN_IDS:**
1. Откройте @userinfobot в Telegram
2. Нажмите Start
3. Скопируйте ID

## 3. Запуск (1 минута)

```bash
python main.py
```

## 4. Проверка

Откройте бота в Telegram и отправьте:
- `/start` — должно появиться приветствие
- `/ai` — настройки AI
- `/help` — справка

## ✅ Готово!

Бот работает! Отправьте голосовое сообщение для проверки.

---

**Поддержка:** Создайте issue в репозитории
