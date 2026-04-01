import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
PROXY_URL = os.getenv("PROXY_URL", None)

# Настройки
MAX_CONTEXT_MESSAGES = 6  # Сколько сообщений хранить для контекста
WHISPER_MODEL = "medium"  # Whisper модель: tiny, base, small, medium, large

# AI Провайдеры и модели
AI_PROVIDERS = {
    "Qwen Chat": {
        "description": "Без AI — только транскрибация + шаблоны",
        "models": ["base"],
        "auth_type": "none",
        "auth_url": None
    },
    "Google Gemini": {
        "description": "Google Gemini 2.0 Flash (бесплатно)",
        "models": ["gemini-2.0-flash", "gemini-1.5-flash"],
        "auth_type": "api_key",
        "auth_url": "https://aistudio.google.com/app/apikey"
    },
    "DeepSeek": {
        "description": "DeepSeek Chat (дешёвый аналог GPT-4)",
        "models": ["deepseek-chat", "deepseek-coder"],
        "auth_type": "api_key",
        "auth_url": "https://platform.deepseek.com/api_keys"
    },
    "OpenRouter (Qwen)": {
        "description": "Qwen 2.5 через OpenRouter (платно)",
        "models": ["qwen-2.5-72b-instruct"],
        "auth_type": "api_key",
        "auth_url": "https://openrouter.ai/keys"
    },
    "OpenAI": {
        "description": "GPT-4o, GPT-4 Turbo (платно)",
        "models": ["gpt-4o", "gpt-4-turbo", "gpt-4o-mini"],
        "auth_type": "api_key",
        "auth_url": "https://platform.openai.com/api-keys"
    },
    "Local (Ollama)": {
        "description": "Локальные модели (бесплатно)",
        "models": ["llama3", "mistral", "qwen2.5"],
        "auth_type": "none",
        "auth_url": None
    }
}

# Модель по умолчанию
DEFAULT_AI_PROVIDER = "DeepSeek"
DEFAULT_AI_MODEL = "deepseek-chat"

# API ключи
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
