from io import BytesIO
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.constants import ParseMode
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CommandHandler,
    MessageHandler,
    filters,
)
from .client import FriendAPIClient

(PHOTO, NAME, PROFESSION, DESCRIPTION) = range(4)

skip_keyboard = ReplyKeyboardMarkup([["Skip"]], one_time_keyboard=True)

ADD_FRIEND_BUTTON_TEXT = "Add Friend 🤝"


async def addfriend_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Starts the /addfriend conversation and asks for a photo."""
    await update.message.reply_text(
        "Great, let's add a new friend! 🤝\n"
        "Please send me their photo.",

        reply_markup=ReplyKeyboardRemove()
    )
    return PHOTO


async def received_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Receives photo, stores it, and asks for a name"""
    if not update.message.photo:
        await update.message.reply_text("That doesn't look like a photo. Please send a photo")
        return PHOTO


    photo_file = await update.message.photo[-1].get_file()


    photo_bytes_io = BytesIO()
    await photo_file.download_to_memory(photo_bytes_io)
    photo_bytes_io.seek(0)

    context.user_data['photo'] = photo_bytes_io

    await update.message.reply_text(
        "Got the photo! \nNow, please enter their name:"
    )
    return NAME


async def received_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Receives name, stores it, and asks for profession."""
    context.user_data['name'] = update.message.text
    await update.message.reply_text(
        f"Name: {update.message.text}\n"
        "Now, enter their profession (e.g., 'Data Scientist' or 'Baker'):"
    )
    return PROFESSION


async def received_profession(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Receives profession, asks for optional description"""
    context.user_data['profession'] = update.message.text
    await update.message.reply_text(
        f"Profession: {update.message.text}\n"
        "One last step: add a short description (or press 'Skip')",
        reply_markup=skip_keyboard,
    )
    return DESCRIPTION


async def received_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Receives description (or skip) and creates the friend"""
    text = update.message.text
    if text != "Skip":
        context.user_data['description'] = text
    else:
        context.user_data['description'] = None

    await update.message.reply_text(
        "Thank you! Compiling data and sending to the server...",
        reply_markup=ReplyKeyboardRemove(),
    )


    client: FriendAPIClient = context.bot_data['api_client']


    name = context.user_data['name']
    profession = context.user_data['profession']
    description = context.user_data.get('description')
    photo_bytes = context.user_data['photo']
    telegram_user_id = update.effective_user.id


    new_friend = await client.create_friend(
        name=name,
        profession=profession,
        photo_bytes=photo_bytes,
        telegram_user_id=telegram_user_id,
        description=description
    )

    if new_friend:

        await update.message.reply_text(
            f"Success! Friend '{new_friend['name']}' was added\n"
            f"ID: <code>{new_friend['id']}</code>",
            parse_mode=ParseMode.HTML
        )
    else:
        await update.message.reply_text(
            "Oops, an error occurred while saving "
            "Please try again later or check the backend console"
        )


    context.user_data.clear()


    from .main import send_start_menu
    await send_start_menu(update)

    return ConversationHandler.END


async def cancel_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancels the current conversation"""
    context.user_data.clear()
    await update.message.reply_text(
        "Action cancelled.", reply_markup=ReplyKeyboardRemove()
    )


    from .main import send_start_menu
    await send_start_menu(update)

    return ConversationHandler.END


add_friend_conv_handler = ConversationHandler(
    entry_points=[
        CommandHandler("addfriend", addfriend_start),
        MessageHandler(filters.Text(ADD_FRIEND_BUTTON_TEXT), addfriend_start)
    ],
    states={
        PHOTO: [MessageHandler(filters.PHOTO, received_photo)],
        NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, received_name)],
        PROFESSION: [MessageHandler(filters.TEXT & ~filters.COMMAND, received_profession)],
        DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, received_description)],
    },
    fallbacks=[CommandHandler("cancel", cancel_conversation)],
)