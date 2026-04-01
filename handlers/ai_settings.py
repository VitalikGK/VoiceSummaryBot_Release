"""
AI Settings - Simple Text Menu
"""
import logging
from aiogram import Router, F, types
from aiogram.filters import Command

from database import db
from config import AI_PROVIDERS

logger = logging.getLogger(__name__)
router = Router()


@router.message(Command("ai"))
async def cmd_ai(message: types.Message):
    """Show AI settings"""
    user_id = message.from_user.id
    config = db.get_ai_config(user_id)
    
    # Build providers list
    providers = []
    for name in AI_PROVIDERS.keys():
        current = "✓" if name == config['provider'] else " "
        providers.append(f"{current} /ai_{name}")
    
    providers_text = "\n".join(providers)
    
    text = (
        f"AI Settings\n\n"
        f"Current:\n"
        f"Provider: {config['provider']}\n"
        f"Model: {config['model']}\n"
        f"Token: {'Set' if config['token'] else 'Not set'}\n\n"
        f"Change provider:\n"
        f"{providers_text}"
    )
    
    await message.answer(text)


@router.message(F.text.startswith("/ai_"))
async def cmd_change_provider(message: types.Message):
    """Change AI provider"""
    user_id = message.from_user.id
    provider_id = message.text.replace("/ai_", "")
    
    if provider_id not in AI_PROVIDERS:
        await message.answer("Provider not found")
        return
    
    # Get models for this provider
    models = AI_PROVIDERS[provider_id]["models"]
    first_model = models[0] if models else "default"
    
    # Save settings
    config = db.get_ai_config(user_id)
    db.set_ai_config(user_id, provider_id, first_model, config.get('token'))
    
    # Build models list
    models_list = "\n".join([f"/aimodel_{provider_id}_{m}" for m in models])
    
    text = (
        f"Provider: {provider_id}\n\n"
        f"Change model:\n"
        f"{models_list}"
    )
    
    await message.answer(text)


@router.message(F.text.startswith("/aimodel_"))
async def cmd_change_model(message: types.Message):
    """Change AI model"""
    user_id = message.from_user.id
    parts = message.text.replace("/aimodel_", "").split("_", 1)
    
    if len(parts) != 2:
        await message.answer("Error")
        return
    
    provider_id = parts[0]
    model_name = parts[1]
    
    # Save settings
    config = db.get_ai_config(user_id)
    db.set_ai_config(user_id, provider_id, model_name, config.get('token'))
    
    text = (
        f"✅ Saved!\n\n"
        f"Provider: {provider_id}\n"
        f"Model: {model_name}\n\n"
        f"Use /ai to view settings"
    )
    
    await message.answer(text)
