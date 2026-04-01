"""
Обработчик голосовых сообщений.
Транскрибация через Whisper + саммари и рекомендации через AI.
"""
import os
import logging
import tempfile
from pathlib import Path

import whisper
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.utils.markdown import bold, code

from database import db
from config import WHISPER_MODEL, ADMIN_IDS, AI_PROVIDERS, OPENROUTER_API_KEY, GOOGLE_API_KEY, DEEPSEEK_API_KEY

# Инициализация Whisper
logger = logging.getLogger(__name__)
model_stt = whisper.load_model(WHISPER_MODEL)

router = Router()


# === AI Clients ===
async def get_summary_qwen(transcription: str, context: list, token: str = None) -> tuple[str, list, int, str]:
    """
    Отправляет запрос к Qwen AI через OpenRouter (бесплатно).
    Возвращает: (summary, recommendations, tokens, answer)
    """
    import httpx
    import json
    
    logger.info(f"get_summary_qwen вызван с token={'есть' if token else 'пусто'}")
    
    # Формируем контекст из предыдущих сообщений
    context_text = ""
    if context:
        context_text = "\n".join([f"{m['role']}: {m['content']}" for m in context[-5:]])
    
    # Системный промпт
    system_prompt = """Ты — умный ассистент для обработки голосовых заметок и вопросов.
Твоя задача:
1. Ответить на вопрос пользователя (если есть вопрос)
2. Сделать краткое саммари (1-2 предложения)
3. Дать 2-3 рекомендации по дальнейшим шагам

Ответь СТРОГО в формате JSON:
{
    "answer": "Твой ответ на вопрос или комментарий",
    "summary": "Краткое саммари",
    "recommendations": ["рекомендация 1", "рекомендация 2"]
}

Если вопроса нет — просто прокомментируй сообщение и дай рекомендации."""

    # Промпт пользователя
    user_prompt = f"""Контекст беседы:
{context_text if context_text else "Нет предыдущих сообщений"}

Голосовое сообщение (транскрибация):
{transcription}

Дай ответ, саммари и рекомендации."""

    # Проверяем наличие ключа
    api_key = token
    if not api_key:
        logger.error("НЕТ API КЛЮЧА — используем fallback")
        # Fallback — простая обработка без AI
        sentences = [s.strip() for s in transcription.replace('!', '.').replace('?', '.').split('.') if s.strip()]
        summary = ". ".join(sentences[:2]) + "." if sentences else "Нет данных"
        
        recommendations = []
        if "?" in transcription:
            recommendations.append("❓ Это вопрос — запишите ответ голосовым")
            answer = "Я распознал ваш вопрос. Запишите ответ голосовым сообщением."
        else:
            answer = ""
            
        if any(w in transcription.lower() for w in ["встреча", "звонок", "план"]):
            recommendations.append("📅 Добавьте в календарь")
        if any(w in transcription.lower() for w in ["задача", "надо", "нужно"]):
            recommendations.append("✅ Добавьте в список дел")
        
        if not recommendations:
            recommendations = [
                "📝 Сохраните транскрипцию",
                "🔍 Выделите главное"
            ]
        
        return summary, recommendations, len(transcription) // 4, answer
    
    # Есть ключ — отправляем запрос к API
    logger.info(f"Отправка запроса к OpenRouter API (ключ: {api_key[:15]}...)")
    
    try:
        url = "https://openrouter.ai/api/v1/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/voice-bot",
        }
        
        data = {
            "model": "qwen/qwen-2.5-72b-instruct",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 500
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=data)
            logger.info(f"OpenRouter ответ: status={response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                tokens = result.get("usage", {}).get("total_tokens", 0)
                logger.info(f"OpenRouter успех! Токенов: {tokens}")
                
                # Парсим JSON ответ
                try:
                    content = content.replace("```json", "").replace("```", "").strip()
                    ai_response = json.loads(content)
                    
                    answer = ai_response.get("answer", "")
                    summary = ai_response.get("summary", content[:200])
                    recommendations = ai_response.get("recommendations", [])
                    
                    logger.info(f"AI answer: {answer[:50] if answer else 'пусто'}...")
                    return summary, recommendations, tokens, answer
                    
                except json.JSONDecodeError as je:
                    logger.error(f"JSON parse error: {je}")
                    return content[:300], ["Ответ получен в текстовом формате"], tokens, ""
            else:
                logger.error(f"OpenRouter API error: {response.status_code} - {response.text[:200]}")
                raise Exception(f"API error: {response.status_code}")
    
    except Exception as e:
        logger.error(f"Qwen AI error: {e}")
        # Fallback при ошибке API
        sentences = [s.strip() for s in transcription.replace('!', '.').replace('?', '.').split('.') if s.strip()]
        summary = ". ".join(sentences[:2]) + "." if sentences else "Нет данных"
        
        recommendations = ["⚠️ Ошибка AI — попробуйте позже"]
        return summary, recommendations, 0, ""


async def get_summary_google(transcription: str, context: list, api_key: str) -> tuple[str, list, int, str]:
    """
    Получает саммари через Google Gemini API (бесплатно).
    Возвращает: (summary, recommendations, tokens, answer)
    """
    import httpx
    import json
    
    if not api_key:
        logger.error("Нет Google API ключа")
        raise Exception("No Google API key")
    
    # Формируем контекст
    context_text = "\n".join([f"{m['role']}: {m['content']}" for m in context[-5:]]) if context else "Нет предыдущих сообщений"
    
    # Промпт
    prompt = f"""Контекст беседы: {context_text}

Голосовое сообщение (транскрибация): {transcription}

Ты — умный ассистент для обработки голосовых заметок.
Задача:
1. Ответить на вопрос пользователя (если есть)
2. Краткое саммари (1-2 предложения)
3. 2-3 рекомендации

Ответь СТРОГО в JSON формате:
{{
    "answer": "ответ на вопрос",
    "summary": "саммари",
    "recommendations": ["рекомендация 1", "рекомендация 2"]
}}"""

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
        
        headers = {"Content-Type": "application/json"}
        
        data = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 500
            }
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=data)
            logger.info(f"Google Gemini ответ: status={response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                content = result["candidates"][0]["content"]["parts"][0]["text"]
                
                # Считаем токены (примерно)
                tokens = len(content) // 4
                
                logger.info(f"Google Gemini успех! Токенов: {tokens}")
                
                # Парсим JSON
                try:
                    content = content.replace("```json", "").replace("```", "").strip()
                    ai_response = json.loads(content)
                    
                    answer = ai_response.get("answer", "")
                    summary = ai_response.get("summary", content[:200])
                    recommendations = ai_response.get("recommendations", [])
                    
                    logger.info(f"AI answer: {answer[:50] if answer else 'пусто'}...")
                    return summary, recommendations, tokens, answer
                    
                except json.JSONDecodeError as je:
                    logger.error(f"JSON parse error: {je}")
                    return content[:300], ["Ответ в текстовом формате"], tokens, ""
            else:
                logger.error(f"Google API error: {response.status_code} - {response.text[:200]}")
                raise Exception(f"API error: {response.status_code}")
    
    except Exception as e:
        logger.error(f"Google AI error: {e}")
        raise


async def get_summary_deepseek(transcription: str, context: list, api_key: str) -> tuple[str, list, int]:
    """Получает саммари через DeepSeek API"""
    import httpx
    import json
    
    context_text = "\n".join([f"{m['role']}: {m['content']}" for m in context[-5:]])
    
    prompt = f"""Ты — умный ассистент для обработки голосовых заметок.

Контекст:
{context_text if context_text else "Нет предыдущих сообщений"}

Транскрибация:
{transcription}

Сделай:
1. Саммари (2-3 предложения)
2. Рекомендации (3-5 пунктов)

Ответ в JSON:
{{
    "summary": "...",
    "recommendations": ["...", "..."]
}}"""

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.deepseek.com/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "deepseek-chat",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                    "max_tokens": 500
                }
            )
            response.raise_for_status()
            result = response.json()
            
            content = result["choices"][0]["message"]["content"]
            tokens = result.get("usage", {}).get("total_tokens", 0)
            
            # Парсим JSON ответ
            try:
                # Очищаем от markdown
                content = content.replace("```json", "").replace("```", "").strip()
                data = json.loads(content)
                
                summary = data.get("summary", content[:300])
                recommendations = data.get("recommendations", [])
                
                return summary, recommendations, tokens
                
            except json.JSONDecodeError:
                # Если не JSON — возвращаем как есть
                return content[:300], ["Ответ в текстовом формате"], tokens
            
    except Exception as e:
        logger.error(f"DeepSeek API error: {e}")
        return "Ошибка DeepSeek API", [], 0


async def get_summary_openai(transcription: str, context: list, api_key: str) -> tuple[str, list, int]:
    """Получает саммари через OpenAI API"""
    from openai import AsyncOpenAI
    
    client = AsyncOpenAI(api_key=api_key)
    
    # Формируем контекст
    context_text = "\n".join([f"{m['role']}: {m['content']}" for m in context[-5:]])
    
    prompt = f"""Ты — умный ассистент для обработки голосовых заметок.

Контекст предыдущих сообщений:
{context_text}

Новая транскрибация:
{transcription}

Задача:
1. Краткое саммари (2-3 предложения) — о чём речь
2. Рекомендации (3-5 пунктов) — что делать дальше

Ответь в формате JSON:
{{
    "summary": "...",
    "recommendations": ["...", "...", "..."]
}}"""

    try:
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=500
        )
        
        result = response.choices[0].message.content
        tokens = response.usage.total_tokens
        
        # Парсим JSON (упрощённо)
        import json
        try:
            data = json.loads(result)
            summary = data.get("summary", "Не удалось получить саммари")
            recommendations = data.get("recommendations", [])
        except:
            summary = result[:500]
            recommendations = []
        
        return summary, recommendations, tokens
        
    except Exception as e:
        logger.error(f"OpenAI API error: {e}")
        error_msg = str(e)
        
        # Проверяем тип ошибки
        if "insufficient_quota" in error_msg or "429" in error_msg:
            return (
                f"Транскрибация: {transcription[:200]}",
                ["Превышен лимит API — пополните баланс"],
                0
            )
        elif "invalid_api_key" in error_msg or "401" in error_msg:
            return (
                f"Транскрибация: {transcription[:200]}",
                ["Неверный API ключ — проверьте настройки /ai"],
                0
            )
        else:
            return (
                f"Транскрибация: {transcription[:200]}",
                [f"Ошибка API: {error_msg[:100]}"],
                0
            )


async def get_summary_and_recommendations(transcription: str, context: list, user_id: int) -> tuple[str, list, int, str]:
    """
    Получает саммари и рекомендации от выбранного AI провайдера.
    Возвращает: (summary, recommendations, tokens, answer)
    """
    config = db.get_ai_config(user_id)
    provider = config['provider']
    model = config['model']
    token = config.get('token')

    if provider == "Qwen Chat":
        # Без AI — простая обработка
        sentences = [s.strip() for s in transcription.replace('!', '.').replace('?', '.').split('.') if s.strip()]
        summary = ". ".join(sentences[:2]) + "." if sentences else "Нет данных"
        recommendations = ["📝 Сохраните транскрипцию", "🔍 Выделите главное"]
        return summary, recommendations, len(transcription) // 4, ""
    
    elif provider == "Google Gemini":
        # Google Gemini (бесплатно)
        api_key = GOOGLE_API_KEY or token
        if not api_key:
            return "⚠️ Не настроен Google API ключ.", [], 0, ""
        return await get_summary_google(transcription, context, api_key)
    
    elif provider == "DeepSeek":
        # DeepSeek API
        api_key = DEEPSEEK_API_KEY or token
        if not api_key:
            return "⚠️ Не настроен API ключ DeepSeek.", [], 0, ""
        result = await get_summary_deepseek(transcription, context, api_key)
        return result[0], result[1], result[2], ""
    
    elif provider == "OpenRouter (Qwen)":
        if not token:
            return "⚠️ Не настроен API ключ OpenRouter.", [], 0, ""
        result = await get_summary_qwen(transcription, context, token)
        return result[0], result[1], result[2], result[3]
    
    elif provider == "OpenAI":
        if not token:
            return "⚠️ Не настроен API ключ OpenAI.", [], 0, ""
        result = await get_summary_openai(transcription, context, token)
        return result[0], result[1], result[2], ""
    
    elif provider == "Local (Ollama)":
        return "Ollama пока не поддерживается.", [], 0, ""
    
    else:
        # Неизвестный провайдер — используем DeepSeek
        if not DEEPSEEK_API_KEY:
            return "⚠️ Не настроен AI. Используйте /ai для настройки.", [], 0, ""
        result = await get_summary_deepseek(transcription, context, DEEPSEEK_API_KEY)
        return result[0], result[1], result[2], ""


# === Обработчик голосовых ===
@router.message(F.voice)
async def handle_voice(message: Message):
    """Обработка голосового сообщения"""
    user_id = message.from_user.id
    
    # Регистрация пользователя (без проверки ADMIN_IDS)
    db.add_or_update_user(
        user_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name
    )
    
    # Отправляем статус обработки
    status_msg = await message.answer("🎙 Обрабатываю голосовое сообщение...")
    
    try:
        # Скачиваем голосовое через httpx напрямую
        import httpx
        import ssl
        import certifi
        
        file = await message.bot.get_file(message.voice.file_id)
        file_url = f"https://api.telegram.org/file/bot{message.bot.token}/{file.file_path}"
        
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        async with httpx.AsyncClient(verify=ssl_context, timeout=30.0) as client:
            resp = await client.get(file_url)
            resp.raise_for_status()
            voice_bytes = resp.content
        
        # Сохраняем во временный файл
        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
            tmp.write(voice_bytes)
            tmp_path = tmp.name
        
        # Транскрибация
        logger.info(f"Транскрибация для пользователя {user_id}")
        result = model_stt.transcribe(tmp_path, language="ru")
        transcription = result["text"].strip()
        
        if not transcription:
            from aiogram.methods import EditMessageText
            await message.bot(EditMessageText(
                chat_id=status_msg.chat.id,
                message_id=status_msg.message_id,
                text="❌ Не удалось распознать речь."
            ))
            return
        
        # Сохраняем сообщение пользователя
        db.add_message(user_id, "user", transcription)
        db.increment_messages(user_id)
        
        # Получаем контекст
        context = db.get_context(user_id, limit=6)

        # Получаем саммари и рекомендации + ответ AI
        summary, recommendations, tokens, ai_answer = await get_summary_and_recommendations(
            transcription, context, user_id
        )

        # Сохраняем ответ
        db.add_message(user_id, "assistant", f"{summary}\n\n{recommendations}", tokens)
        db.update_tokens(user_id, tokens)

        # Формируем ответ
        response_parts = []
        response_parts.append(f"{bold('📝 Транскрипция:')}")
        response_parts.append(code(transcription))
        
        # Если есть ответ AI на вопрос — показываем первым
        if ai_answer:
            response_parts.append(f"{bold('🤖 Ответ AI:')}")
            response_parts.append(ai_answer)
        
        response_parts.append(f"{bold('📌 Саммари:')}")
        response_parts.append(summary)

        if recommendations:
            rec_text = "\n".join([f"{i+1}. {r}" for i, r in enumerate(recommendations)])
            response_parts.append(f"{bold('💡 Рекомендации:')}")
            response_parts.append(rec_text)

        response_parts.append(f"📊 Токенов: {tokens}")
        
        response_text = "\n\n".join(response_parts)
        
        # Используем явный вызов через бота
        from aiogram.methods import EditMessageText
        await message.bot(EditMessageText(
            chat_id=status_msg.chat.id,
            message_id=status_msg.message_id,
            text=response_text
        ))
        
        # Удаляем временный файл
        os.unlink(tmp_path)
        
    except Exception as e:
        logger.error(f"Ошибка обработки голосового: {e}", exc_info=True)
        from aiogram.methods import EditMessageText
        await message.bot(EditMessageText(
            chat_id=status_msg.chat.id,
            message_id=status_msg.message_id,
            text=f"❌ Ошибка: {e}"
        ))


# === Command /start ===
@router.message(Command("start"))
async def cmd_start(message: Message):
    """Welcome"""
    user_id = message.from_user.id

    db.add_or_update_user(
        user_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name
    )

    text = "Hi!\n\nVoice Summary Bot\n\nCommands:\n/ai - AI settings\n/stats - Statistics\n/help - Help\n\nSend voice message!"

    await message.answer(text)


# === Command /help ===
@router.message(Command("help"))
async def cmd_help(message: Message):
    """Help"""
    text = (
        f"Bot Help\n\n"
        f"Main:\n"
        f"1. Send voice message\n"
        f"2. I transcribe (Whisper)\n"
        f"3. Make summary (AI)\n"
        f"4. Give recommendations\n\n"
        f"Commands:\n"
        f"/start - Welcome\n"
        f"/ai - AI settings\n"
        f"/help - This help\n"
        f"/stats - Your stats\n\n"
        f"Admin:\n"
        f"/admin - Admin panel\n"
        f"/users - Users\n"
        f"/broadcast - Broadcast"
    )
    await message.answer(text)


# === Обработчик текста (НЕ команды!) ===
@router.message(F.text, lambda msg: not msg.text.startswith('/'))
async def handle_text(message: Message):
    """Обработка текстовых сообщений (не команды)"""
    user_id = message.from_user.id

    # Регистрируем пользователя
    db.add_or_update_user(
        user_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name
    )

    # Сохраняем сообщение
    db.add_message(user_id, "user", message.text)
    db.increment_messages(user_id)

    # Получаем контекст и саммари
    context = db.get_context(user_id, limit=6)
    summary, recommendations, tokens, ai_answer = await get_summary_and_recommendations(
        message.text, context, user_id
    )

    # Сохраняем ответ
    db.add_message(user_id, "assistant", f"{summary}\n\n{recommendations}", tokens)
    db.update_tokens(user_id, tokens)

    # Формируем ответ
    response_parts = []
    response_parts.append(f"{bold('📌 Саммари:')}")
    response_parts.append(summary)

    # Если есть ответ AI на вопрос — показываем первым
    if ai_answer:
        response_parts.insert(0, f"{bold('🤖 Ответ AI:')}")
        response_parts.insert(1, ai_answer)

    if recommendations:
        rec_text = "\n".join([f"{i+1}. {r}" for i, r in enumerate(recommendations)])
        response_parts.append(f"{bold('💡 Рекомендации:')}")
        response_parts.append(rec_text)

    response_parts.append(f"📊 Токенов: {tokens}")

    response_text = "\n\n".join(response_parts)

    await message.answer(response_text)
