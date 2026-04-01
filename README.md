# 🎙 Voice Summary Bot - Production Release

Telegram-бот для транскрибации голосовых сообщений с AI-анализом.

## 📦 Комплектация

```
VoiceSummaryBot_Release/
├── main.py              # Точка входа
├── config.py            # Конфигурация
├── database.py          # SQLite БД
├── requirements.txt     # Зависимости
├── .env.example         # Шаблон настроек
├── handlers/
│   ├── __init__.py
│   ├── voice.py         # Обработка голосовых
│   ├── ai_settings.py   # Настройка AI
│   └── admin.py         # Админ-панель
├── install.bat          # Установка (Windows)
├── install.sh           # Установка (Linux/macOS)
└── README.md            # Документация
```

## 🚀 Быстрый старт

### 1. Установка

**Windows:**
```bash
VoiceSummaryBot_Release\install.bat
```

**Linux/macOS:**
```bash
cd VoiceSummaryBot_Release
chmod +x install.sh
./install.sh
```

### 2. Настройка

Откройте `.env` и заполните:

```env
# Telegram Bot Token (от @BotFather)
BOT_TOKEN=1234567890:AABBccDDeeFFggHHiiJJkkLLmmNNooP

# AI Provider (один из):
# Вариант 1: DeepSeek (рекомендуется, дёшево)
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx

# Вариант 2: Google Gemini (бесплатно)
GOOGLE_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxx

# Вариант 3: OpenRouter (Qwen)
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxxxxxx

# Admin IDs (ваш Telegram ID, через запятую)
ADMIN_IDS=1478515584
```

**Как получить BOT_TOKEN:**
1. Откройте @BotFather в Telegram
2. Отправьте `/newbot`
3. Введите имя и username бота
4. Скопируйте токен

**Как узнать свой Telegram ID:**
1. Откройте @userinfobot
2. Нажмите Start
3. Скопируйте ID

**Как получить AI ключ:**
- **DeepSeek:** https://platform.deepseek.com/api_keys
- **Google Gemini:** https://aistudio.google.com/app/apikey
- **OpenRouter:** https://openrouter.ai/keys

### 3. Запуск

```bash
python main.py
```

## 📱 Команды бота

### Для всех пользователей:
- `/start` — Приветствие
- `/ai` — Настройка AI провайдера
- `/stats` — Личная статистика
- `/help` — Справка

### Для админов:
- `/admin` — Админ-панель
- `/users` — Список пользователей
- `/broadcast` — Рассылка
- `/stats` — Общая статистика

## 🔧 Конфигурация

### AI Провайдеры

| Провайдер | Стоимость | Скорость | Качество |
|-----------|-----------|----------|----------|
| **DeepSeek** | ~$0.14/1M токенов | ⚡⚡⚡ | ⭐⭐⭐⭐ |
| **Google Gemini** | Бесплатно (60/мин) | ⚡⚡⚡ | ⭐⭐⭐⭐ |
| **OpenRouter (Qwen)** | ~$0.40/1M токенов | ⚡⚡⚡ | ⭐⭐⭐⭐ |
| **OpenAI** | ~$5/1M токенов | ⚡⚡⚡ | ⭐⭐⭐⭐⭐ |

**Рекомендация:** Используйте **DeepSeek** — лучшее соотношение цена/качество.

### Whisper модели

| Модель | Размер | Скорость | Точность |
|--------|--------|----------|----------|
| `tiny` | 75 MB | ⚡⚡⚡⚡⚡ | ⭐⭐ |
| `base` | 142 MB | ⚡⚡⚡⚡ | ⭐⭐⭐ |
| `small` | 466 MB | ⚡⚡⚡ | ⭐⭐⭐⭐ |
| `medium` | 1.5 GB | ⚡⚡ | ⭐⭐⭐⭐⭐ |

## 💡 Примеры использования

### 1. Голосовая заметка
**Вы:** *"Нужно встретиться с командой в четверг, обсудить запуск проекта"*

**Бот:**
```
📝 Транскрипция:
Нужно встретиться с командой в четверг, обсудить запуск проекта

📌 Саммари:
Пользователь планирует встречу с командой для обсуждения запуска проекта.

💡 Рекомендации:
1. 📅 Добавьте событие в календарь на четверг
2. 📋 Подготовьте повестку встречи
3. 👥 Пригласите участников команды

📊 Токенов: 150
```

### 2. Вопрос к AI
**Вы:** *"Какая погода сегодня? Что мне надеть?"*

**Бот:**
```
📝 Транскрипция:
Какая погода сегодня? Что мне надеть?

🤖 Ответ AI:
К сожалению, я не имею доступа к данным о погоде в реальном времени.
Рекомендую проверить погодное приложение или сайт.

📌 Саммари:
Пользователь интересуется погодой и рекомендациями по одежде.

💡 Рекомендации:
1. 🌤 Проверьте Яндекс.Погоду или Gismeteo
2. 🧥 Выберите одежду по температуре
3. ☂️ Возьмите зонт если возможны осадки

📊 Токенов: 310
```

## 🛠 Troubleshooting

### Ошибка: "No module named 'whisper'"
```bash
pip install openai-whisper
```

### Ошибка: "ffmpeg not found"
**Windows:** `winget install ffmpeg`
**Linux:** `sudo apt install ffmpeg`
**macOS:** `brew install ffmpeg`

### Ошибка: "Cannot connect to api.telegram.org"
1. Включите VPN
2. Или добавьте прокси в `.env`:
   ```
   PROXY_URL=socks5://user:pass@host:port
   ```

### Ошибка: "Insufficient credits" (DeepSeek/OpenRouter)
Пополните баланс:
- DeepSeek: https://platform.deepseek.com/billing
- OpenRouter: https://openrouter.ai/settings/credits

## 📊 Мониторинг

### Логи
Бот выводит логи в консоль:
```
2026-03-31 18:00:00 - INFO - Бот запущен: @MyBot
2026-03-31 18:00:10 - INFO - Транскрибация для пользователя 123456789
2026-03-31 18:00:15 - INFO - DeepSeek успех! Токенов: 310
```

### Статистика через /admin
```
Admin Panel

Stats:
Users: 10
Messages: 256
Tokens: 15420
Active today: 5
```

## 🔒 Безопасность

- ✅ Проверка ADMIN_IDS для админ-команд
- ✅ Токены хранятся в SQLite БД
- ✅ Нет передачи данных третьим лицам (кроме API провайдеров)
- ✅ .env в .gitignore

## 📄 Лицензия

MIT License — используйте на здоровье!

## 🤝 Поддержка

Вопросы и предложения: создайте issue в репозитории.

---

**Сделано с ❤️ для VoiceBot**
