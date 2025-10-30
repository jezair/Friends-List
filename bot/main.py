import os
import asyncio
from dotenv import load_dotenv
from typing import cast

from telegram import Update, ReplyKeyboardMarkup
from telegram.constants import ParseMode, ChatAction
from telegram.ext import (
    Application,
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    filters,
)

from .client import FriendAPIClient
from .conversation import add_friend_conv_handler, ADD_FRIEND_BUTTON_TEXT


# --- Setup ---

load_dotenv()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL")

if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN not found in .env file!")
if not BACKEND_BASE_URL:
    raise ValueError("BACKEND_BASE_URL not found in .env file!")

LIST_FRIENDS_BUTTON_TEXT = "My Friends 📇"


# --- Bot Commands ---

async def send_start_menu(update: Update):
    """Sends the main menu with keyboard buttons"""
    keyboard = [
        [ADD_FRIEND_BUTTON_TEXT],
        [LIST_FRIENDS_BUTTON_TEXT]
    ]
    reply_markup = ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True,
        one_time_keyboard=False
    )

    await update.message.reply_text(
        "Hi! I'm your personal friend list manager 🤖\n\n"
        "Choose an action from the keyboard or use a command:\n"
        "/friend <id> - Show details for one friend\n"
        "/cancel - Cancel the current action",
        reply_markup=reply_markup
    )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the /start command."""
    await send_start_menu(update)


async def list_friends_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the 'My Friends' button or /list command."""
    client: FriendAPIClient = context.bot_data['api_client']

    friends = await client.get_my_friends(update.effective_user.id)

    if not friends:
        await update.message.reply_text("Your friend list is empty. "
                                        "Add someone!")
        return

    message = "<b>Here is YOUR friend list:</b>\n\n"
    for friend in friends:
        photo_link = f"{BACKEND_BASE_URL}{friend['photo_url']}"

        message += (
            f"• <a href='{photo_link}'>{friend['name']}</a> "
            f"(<i>{friend['profession']}</i>)\n"
            f"  ID: <code>{friend['id']}</code>\n"
        )

    await update.message.reply_text(
        message,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True
    )


async def friend_detail_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler for the /friend <id> command"""
    client: FriendAPIClient = context.bot_data['api_client']

    if not context.args:
        await update.message.reply_text("You need to provide an ID. "
                                        "Example: /friend <friend_id>")
        return

    friend_id = context.args[0]

    friend = await client.get_friend(friend_id)

    if not friend:
        await update.message.reply_text(f"Friend with ID <code>{friend_id}</code> not found.",
                                        parse_mode=ParseMode.HTML)
        return

    photo_path = friend['photo_url']
    photo_bytes = await client.get_photo_bytes(photo_path)

    if not photo_bytes:
        await update.message.reply_text(f"Failed to load photo for {friend['name']}.")
        return

    description = friend.get('profession_description') or "<i>No description</i>"
    caption = (
        f"<b>{friend['name']}</b>\n\n"
        f"<b>Profession:</b> {friend['profession']}\n"
        f"<b>Description:</b> {description}\n\n"
        f"<b>ID:</b> <code>{friend['id']}</code>"
    )

    await update.message.reply_photo(
        photo=photo_bytes,
        caption=caption,
        parse_mode=ParseMode.HTML
    )

    await send_start_menu(update)


async def ask_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Processor command /ask <id> <question>
    """
    client: FriendAPIClient = context.bot_data['api_client']

    if len(context.args) < 2:
        await update.message.reply_text(
            "Incorrect format\n"
            "Example: '/ask <id> What are the main challenges in this profession?'",
            parse_mode=ParseMode.MARKDOWN_V2
        )
        return

    friend_id = context.args[0]
    question = " ".join(context.args[1:])

    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action=ChatAction.TYPING
    )

    response_data = await client.ask_friend_question(friend_id, question)

    if response_data and "answer" in response_data:
        answer = response_data['answer']
        await update.message.reply_text(f"AI response:\n\n{answer}")
    else:
        await update.message.reply_text("No response was received. "
                                        "Check your friend's ID and the status of the backend.")


# --- Application Setup ---

async def post_init(app: Application):
    """Initializes the API client after startup"""
    base_url = cast(str, app.bot_data["backend_base_url"])
    app.bot_data['api_client'] = FriendAPIClient(base_url=base_url)
    print("Bot started, API client created.")


async def post_shutdown(app: Application):
    """Closes the API client on shutdown"""
    if 'api_client' in app.bot_data:
        await app.bot_data['api_client'].close()
        print("API client closed.")


def main():
    """Main function to run the bot"""
    print("Starting bot...")

    app = (
        ApplicationBuilder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    app.bot_data["backend_base_url"] = BACKEND_BASE_URL

    # --- Register Handlers ---

    app.add_handler(add_friend_conv_handler)

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("friend", friend_detail_command))
    app.add_handler(CommandHandler("ask", ask_command))

    app.add_handler(MessageHandler(
        filters.Text(LIST_FRIENDS_BUTTON_TEXT),
        list_friends_command
    ))


    print("Bot is polling...")
    app.run_polling()


if __name__ == "__main__":
    main()