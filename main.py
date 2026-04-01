import asyncio
import logging
import sys
import ssl
import certifi
import httpx
import json

# SelectEventLoop для Windows
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.methods.base import TelegramMethod
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN, ADMIN_IDS
from handlers import voice, admin, ai_settings

# Логирование
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class HttpxSession(BaseSession):
    """Кастомная сессия на основе httpx для работы с VPN"""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.api_url = "https://api.telegram.org/bot"
        self._client: httpx.AsyncClient | None = None
        self._bot: Bot | None = None
    
    def bind_bot(self, bot: Bot):
        """Привязываем бота к сессии"""
        self._bot = bot
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            ssl_context = ssl.create_default_context(cafile=certifi.where())
            self._client = httpx.AsyncClient(
                verify=ssl_context,
                timeout=httpx.Timeout(30.0, connect=10.0),
                follow_redirects=True,
            )
        return self._client
    
    async def make_request(self, bot: Bot, method: TelegramMethod, timeout: int = None):
        client = await self._get_client()
        
        # Получаем URL и данные метода
        url = f"{self.api_url}{bot.token}/{method.__api_method__}"
        
        # Сериализуем данные, обрабатывая Default значения
        from aiogram.client.default import Default
        raw_data = method.model_dump()
        
        # Очищаем данные от Default объектов
        data = {}
        for key, value in raw_data.items():
            if isinstance(value, Default):
                continue  # Пропускаем Default значения
            if value is None:
                continue  # Пропускаем None
            data[key] = value
        
        try:
            response = await client.post(url, json=data)
            response.raise_for_status()
            result = response.json()
            
            # Парсим ответ
            if result.get("ok"):
                # Конвертируем dict обратно в JSON строку для pydantic
                from aiogram.types import User, Update, Message
                
                if method.__api_method__ == "getMe":
                    # Для getMe создаём User объект
                    user_data = result["result"]
                    return User(**user_data)
                
                elif method.__api_method__ == "getUpdates":
                    # Для getUpdates возвращаем список Update объектов
                    updates = result["result"]
                    return [Update(**u) if isinstance(u, dict) else u for u in updates]
                
                elif method.__api_method__ in ["sendMessage", "editMessageText", "editMessageCaption"]:
                    # Для сообщений возвращаем Message или True
                    msg_data = result["result"]
                    if isinstance(msg_data, dict) and "message_id" in msg_data:
                        return Message(**msg_data)
                    return msg_data  # Возвращаем True если сообщение не редактируется
                
                # Для остальных методов пытаемся использовать model_validate_json
                try:
                    return method.model_validate_json(json.dumps(result["result"]))
                except Exception:
                    # Если не получилось, возвращаем dict
                    return result["result"]
            else:
                raise Exception(f"Telegram error: {result}")
        except httpx.HTTPError as e:
            raise Exception(f"HTTP error: {e}")
    
    async def stream_content(self, bot: Bot, method: TelegramMethod, timeout: int = None):
        """Скачивание файлов - используется для загрузки файлов с Telegram"""
        client = await self._get_client()
        
        # Для download_file метод передаётся напрямую URL
        url = f"{self.api_url}{bot.token}/{method.__api_method__}"
        data = method.model_dump()
        
        # Очищаем данные от Default объектов
        from aiogram.client.default import Default
        clean_data = {}
        for key, value in data.items():
            if not isinstance(value, Default) and value is not None:
                clean_data[key] = value
        
        async with client.stream('POST', url, json=clean_data) as response:
            async for chunk in response.aiter_bytes():
                yield chunk
    
    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


async def main():
    # Используем кастомную httpx сессию
    session = HttpxSession()
    
    bot = Bot(token=BOT_TOKEN, session=session)
    # Привязываем бота к сессии
    session.bind_bot(bot)
    
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Подключаем роутеры (сначала команды, потом текст)
    dp.include_router(admin.router)
    dp.include_router(ai_settings.router)
    dp.include_router(voice.router)

    # Проверка подключения
    max_retries = 3
    for attempt in range(max_retries):
        try:
            logger.info(f"Попытка подключения {attempt + 1}/{max_retries}...")
            me = await bot.me()
            logger.info(f"✅ Бот запущен: @{me.username} ({me.first_name})")
            logger.info(f"👥 Администраторы: {ADMIN_IDS}")
            break
        except Exception as e:
            logger.warning(f"⚠️ Ошибка: {e}")
            if attempt == max_retries - 1:
                logger.error("❌ Не удалось подключиться к Telegram API")
                raise
            await asyncio.sleep(2 ** attempt)

    logger.info("🚀 Запускаю polling...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
