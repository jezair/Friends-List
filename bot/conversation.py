from io import BytesIO
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CommandHandler,
    MessageHandler,
    filters,
)
from .client import FriendAPIClient

(PHOTO, NAME, PROFESSION, DESCRIPTION) = range(4)

skip_keyboard = ReplyKeyboardMarkup([["Пропустити"]], one_time_keyboard=True)


async def addfriend_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Починає розмову /addfriend та питає фото"""
    await update.message.reply_text(
        "Додаємо нового друга!\n"
        "Будь ласка, надішліть мені його фото"
    )
    return PHOTO


async def received_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отримує фото, зберігає його та питає ім'я"""
    if not update.message.photo:
        await update.message.reply_text("Error. Будь ласка, надішліть фото")
        return PHOTO

    photo_file = await update.message.photo[-1].get_file()

    photo_bytes_io = BytesIO()
    await photo_file.download_to_memory(photo_bytes_io)
    photo_bytes_io.seek(0)

    context.user_data['photo'] = photo_bytes_io

    await update.message.reply_text(
        "Фото отримав! \nТепер введіть ім'я:"
    )
    return NAME


async def received_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отримує ім'я, зберігає та питає професію"""
    context.user_data['name'] = update.message.text
    await update.message.reply_text(
        f"Ім'я: {update.message.text}\n"
        "Тепер введіть професію (наприклад, 'Data Scientist' або 'Прибиральник'):"
    )
    return PROFESSION


async def received_profession(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отримує професію, питає опис (опціонально)"""
    context.user_data['profession'] = update.message.text
    await update.message.reply_text(
        f"Професія: {update.message.text}\n"
        "Додайте короткий опис (або натисніть 'Пропустити')",
        reply_markup=skip_keyboard,
    )
    return DESCRIPTION


async def received_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отримує опис (або пропуск) та створює друга"""
    text = update.message.text
    if text != "Пропустити":
        context.user_data['description'] = text
    else:
        context.user_data['description'] = None

    await update.message.reply_text(
        "Дякую! Збираю дані та відправляю на сервер...",
        reply_markup=ReplyKeyboardRemove(),
    )

    client: FriendAPIClient = context.bot_data['api_client']

    name = context.user_data['name']
    profession = context.user_data['profession']
    description = context.user_data.get('description')
    photo_bytes = context.user_data['photo']

    new_friend = await client.create_friend(
        name=name,
        profession=profession,
        photo_bytes=photo_bytes,
        description=description
    )

    if new_friend:
        await update.message.reply_text(
            f"оК! Друга '{new_friend['name']}' додано з ID:\n"
            f"{new_friend['id']}"
        )
    else:
        await update.message.reply_text(
            "Сталася помилка під час збереження "
            "Спробуйте пізніше або перевірте консоль бекенду"
        )

    context.user_data.clear()
    return ConversationHandler.END


async def cancel_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Скасовує поточну розмову"""
    context.user_data.clear()
    await update.message.reply_text(
        "Дію скасовано", reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END


add_friend_conv_handler = ConversationHandler(
    entry_points=[CommandHandler("addfriend", addfriend_start)],
    states={
        PHOTO: [MessageHandler(filters.PHOTO, received_photo)],
        NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, received_name)],
        PROFESSION: [MessageHandler(filters.TEXT & ~filters.COMMAND, received_profession)],
        DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, received_description)],
    },
    fallbacks=[CommandHandler("cancel", cancel_conversation)],
)