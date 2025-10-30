import os
import asyncio
from dotenv import load_dotenv
from typing import cast

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    TypeHandler,
    BaseHandler
)

from .client import FriendAPIClient
from .conversation import add_friend_conv_handler

# --- SETTINGS ---

load_dotenv()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL")

if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN не знайдено у .env файлі!")
if not BACKEND_BASE_URL:
    raise ValueError("BACKEND_BASE_URL не знайдено у .env файлі!")


# --- /commands ---

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник команди /start."""
    await update.message.reply_text(
        "Привіт! Я ваш особистий менеджер списку друзів 🤖\n\n"
        "Доступні команди:\n"
        "/addfriend - додати нового друга\n"
        "/list - показати всіх друзів\n"
        "/friend <id> - показати деталі одного друга"
    )


async def list_friends_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник команди /list."""
    client: FriendAPIClient = context.bot_data['api_client']
    friends = await client.get_friends()

    if not friends:
        await update.message.reply_text("Ваш список друзів порожній. "
                                        "Додайте когось командою /addfriend")
        return

    message = "<b>Ось ваш список друзів:</b>\n\n"
    for friend in friends:
        photo_url = f"{BACKEND_BASE_URL}{friend['photo_url']}"
        message += (
            f"> <a href='{photo_url}'>{friend['name']}</a> "
            f"(<i>{friend['profession']}</i>)\n"
            f"  ID: {friend['id']}\n"
        )

    await update.message.reply_text(
        message,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True
    )


async def friend_detail_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник команди /friend <id>."""
    client: FriendAPIClient = context.bot_data['api_client']

    if not context.args:
        await update.message.reply_text("Потрібно вказати ID "
                                        "Наприклад: /friend <id_друга>")
        return

    friend_id = context.args[0]
    friend = await client.get_friend(friend_id)

    if not friend:
        await update.message.reply_text(f"Друга з ID `{friend_id}` не знайдено")
        return

    description = friend.get('profession_description') or "<i>Опис відсутній</i>"
    caption = (
        f"<b>{friend['name']}</b>\n\n"
        f"<b>Професія:</b> {friend['profession']}\n"
        f"<b>Опис:</b> {description}\n\n"
        f"<b>ID:</b> `{friend['id']}`"
    )

    # Повний URL до фото
    photo_url = f"{BACKEND_BASE_URL}{friend['photo_url']}"

    await update.message.reply_photo(
        photo=photo_url,
        caption=caption,
        parse_mode=ParseMode.HTML
    )


# --- START / STOP ---

async def post_init(app: Application):
    """Ініціалізує API клієнт після запуску"""
    base_url = cast(str, app.bot_data["backend_base_url"])
    app.bot_data['api_client'] = FriendAPIClient(base_url=base_url)
    print("Бот запущений, API клієнт створено.")


async def post_shutdown(app: Application):
    """Закриває API клієнт при зупинці"""
    if 'api_client' in app.bot_data:
        await app.bot_data['api_client'].close()
        print("API клієнт закрито.")


def main():
    """Головна функція запуску бота"""
    print("Запуск бота...")

    app = (
        ApplicationBuilder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    app.bot_data["backend_base_url"] = BACKEND_BASE_URL

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("list", list_friends_command))
    app.add_handler(CommandHandler("friend", friend_detail_command))

    app.add_handler(add_friend_conv_handler)

    print("Бот починає опитування (polling)...")
    app.run_polling()


if __name__ == "__main__":
    main()