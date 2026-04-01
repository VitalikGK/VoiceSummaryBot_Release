"""
Админ-панель: статистика, пользователи, рассылки.
"""
import asyncio
import logging
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.utils.markdown import bold, code

from database import db
from config import ADMIN_IDS

logger = logging.getLogger(__name__)
router = Router()


# === Проверка админа ===
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


# === Клавиатуры ===
def get_admin_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="📊 Статистика", callback_data="admin_stats")
    builder.button(text="👥 Пользователи", callback_data="admin_users")
    builder.button(text="📩 Рассылка", callback_data="admin_broadcast")
    builder.adjust(1)
    return builder.as_markup()


# === /admin - admin panel ===
@router.message(Command("admin"))
async def cmd_admin(message: Message):
    """Admin panel"""
    user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("Access denied.")
        return

    stats = db.get_stats()

    text = (
        f"Admin Panel\n\n"
        f"Stats:\n"
        f"Users: {stats['total_users']}\n"
        f"Messages: {stats['total_messages']}\n"
        f"Tokens: {stats['total_tokens']}\n"
        f"Active today: {stats['active_today']}"
    )

    await message.answer(text)


# === /users - список пользователей ===
@router.message(Command("users"))
async def cmd_users(message: Message):
    """Список всех пользователей"""
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        return
    
    users = db.get_all_users()
    
    if not users:
        await message.answer("❌ Пока нет пользователей.")
        return
    
    text = f"{bold('👥 Пользователи')} ({len(users)}):\n\n"
    
    for i, u in enumerate(users[:20], 1):  # Показываем топ-20
        name = f"{u['first_name']} {u['last_name'] or ''}".strip()
        username = f"@{u['username']}" if u['username'] else ""
        text += f"{i}. {name} {username}\n"
        text += f"   Сообщений: {u['total_messages']}, Токенов: {u['total_tokens']}\n\n"
    
    if len(users) > 20:
        text += f"... и ещё {len(users) - 20} пользователей"
    
    await message.answer(text)


# === /stats - подробная статистика ===
@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """Подробная статистика для админа"""
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        # Если не админ — показываем личную статистику
        user = db.get_user(user_id)
        if user:
            await message.answer(f"""
{bold('📊 Твоя статистика:')}
• Сообщений: {user['total_messages']}
• Токенов: {user['total_tokens']}
• Регистрация: {user['created_at'][:10]}
""")
        return
    
    stats = db.get_stats()
    
    text = f"""
{bold('📊 Подробная статистика бота')}

{bold('Общие метрики:')}
• Пользователей всего: {stats['total_users']}
• Сообщений обработано: {stats['total_messages']}
• Токенов использовано: {stats['total_tokens']}
• Активных сегодня: {stats['active_today']}

{bold('🏆 Топ пользователей по токенам:')}
"""
    
    for i, u in enumerate(stats['top_users'][:10], 1):
        name = f"{u['first_name']} {u['username'] or ''}".strip()
        text += f"{i}. {name}: {u['tokens']} токенов\n"
    
    # Средняя статистика
    if stats['total_users'] > 0:
        avg_tokens = stats['total_tokens'] // stats['total_users']
        avg_messages = stats['total_messages'] // stats['total_users']
        text += f"\n{bold('Среднее на пользователя:')}\n"
        text += f"• Сообщений: {avg_messages}\n"
        text += f"• Токенов: {avg_tokens}\n"
    
    await message.answer(text)


# === /broadcast - рассылка ===
@router.message(Command("broadcast"))
async def cmd_broadcast_start(message: Message):
    """Начало рассылки"""
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        return
    
    await message.answer("""
{bold('📩 Рассылка сообщений')}

Отправь мне текст, который нужно разослать всем пользователям.
Или ответь этим сообщением на сообщение с текстом/медиа.

Для отмены напиши /cancel
""")


# === Обработка текста для рассылки ===
@router.message(F.text, lambda m: m.text and not m.text.startswith('/'))
async def broadcast_text(message: Message):
    """Отправка текста рассылки"""
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        return
    
    # Проверяем, не команда ли это
    if message.text.startswith('/'):
        return
    
    users = db.get_all_users()
    
    if not users:
        await message.answer("❌ Нет пользователей для рассылки.")
        return
    
    status_msg = await message.answer(f"📩 Начинаю рассылку {len(users)} пользователям...")
    
    success = 0
    failed = 0
    
    for user in users:
        try:
            await message.bot.send_message(
                chat_id=user['user_id'],
                text=f"{bold('📢 Сообщение от админа:')}\n\n{message.text}"
            )
            success += 1
        except Exception as e:
            logger.error(f"Не удалось отправить пользователю {user['user_id']}: {e}")
            failed += 1
        
        # Небольшая задержка
        await asyncio.sleep(0.1)
    
    await status_msg.edit_text(f"""
✅ Рассылка завершена!
• Доставлено: {success}
• Ошибок: {failed}
""")


# === Callbacks для кнопок ===
@router.callback_query(F.data == "admin_stats")
async def cb_admin_stats(callback: types.CallbackQuery):
    stats = db.get_stats()
    text = f"""
{bold('📊 Статистика:')}
• Пользователей: {stats['total_users']}
• Сообщений: {stats['total_messages']}
• Токенов: {stats['total_tokens']}
• Активных сегодня: {stats['active_today']}
"""
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "admin_users")
async def cb_admin_users(callback: types.CallbackQuery):
    users = db.get_all_users()
    if not users:
        await callback.answer("Нет пользователей", show_alert=True)
        return
    
    text = f"{bold('👥 Пользователи')} ({len(users)}):\n\n"
    for i, u in enumerate(users[:15], 1):
        name = f"{u['first_name']} {u['last_name'] or ''}".strip()
        text += f"{i}. {name} — {u['total_messages']} соощ., {u['total_tokens']} ток.\n"
    
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "admin_broadcast")
async def cb_admin_broadcast(callback: types.CallbackQuery):
    await callback.message.answer(
        "📩 Для рассылки используйте команду /broadcast"
    )
    await callback.answer()
