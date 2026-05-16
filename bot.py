import logging
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    CallbackQueryHandler, ConversationHandler, ContextTypes, filters,
)

# ─── Настройки ───────────────────────────────────────────────
BOT_TOKEN    = os.getenv("BOT_TOKEN")
ADMIN_ID     = 8673511677
SUPPORT_LINK = "https://t.me/krstcrd_buy"
REVIEWS_LINK = "https://t.me/KrustyCardReviews"
# ─────────────────────────────────────────────────────────────

# Состояния диалога
(
    CHOOSE_COUNTRY,
    CHOOSE_BANK,
    PHOTO_DOCS,
    CARD_NUMBER,
    LOGIN,
    PASSWORD,
    CODE_WORD,
    PIN_CODE,
) = range(8)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

MOLDOVAN_BANKS = [
    "Opt bank", "Micb bank", "Maib bank", "Exim bank",
    "Energ bank", "FinCom bank", "Victoria bank",
    "ProCredit bank", "EuroCredit bank",
]


# ══════════════════════════════════════════════════════════════
#  Главное меню
# ══════════════════════════════════════════════════════════════

MAIN_MENU_TEXT = "👋 Добро пожаловать!\n\nВыбери нужный раздел 👇"

def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 Продать карту", callback_data="sell_card")],
        [InlineKeyboardButton("🆘 Помощь / Поддержка", url=SUPPORT_LINK)],
        [InlineKeyboardButton("⭐ Отзывы", url=REVIEWS_LINK)],
    ])

def back_to_menu_btn():
    return [InlineKeyboardButton("◀️ Назад в меню", callback_data="back_to_menu")]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.clear()
    await update.message.reply_text(MAIN_MENU_TEXT, reply_markup=main_menu_keyboard())


async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    await query.edit_message_text(MAIN_MENU_TEXT, reply_markup=main_menu_keyboard())
    return ConversationHandler.END


# ══════════════════════════════════════════════════════════════
#  Шаг 1 — Выбор страны
# ══════════════════════════════════════════════════════════════

async def sell_card_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🇲🇩 Молдавская", callback_data="country_moldova")],
        [InlineKeyboardButton("🏳 Приднестровская", callback_data="country_pmr")],
        back_to_menu_btn(),
    ])

    await query.edit_message_text(
        "💳 *Продажа карты*\n\n"
        "❓ *Вопрос №1:* Карта какого банка у вас?",
        parse_mode="Markdown",
        reply_markup=keyboard,
    )
    return CHOOSE_COUNTRY


# ══════════════════════════════════════════════════════════════
#  Шаг 2 — Выбор банка
# ══════════════════════════════════════════════════════════════

async def choose_country(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    country = query.data

    if country == "country_pmr":
        context.user_data["bank"] = "Агропромбанк (ПМР)"
        return await show_form_intro(query)

    # Молдавские банки
    buttons = [
        [InlineKeyboardButton(bank, callback_data=f"bank_{bank}")]
        for bank in MOLDOVAN_BANKS
    ]
    buttons.append(back_to_menu_btn())

    await query.edit_message_text(
        "🏦 *Выберите банк:*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(buttons),
    )
    return CHOOSE_BANK


async def choose_bank(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["bank"] = query.data.replace("bank_", "")
    return await show_form_intro(query)


async def show_form_intro(query) -> int:
    await query.edit_message_text(
        "✅ Отлично, теперь перейдём к заполнению анкеты!\n\n"
        "📄 *Шаг 1 из 6:* Пришли фото документов\n\n"
        "Нужны *две страницы:*\n"
        "• Страница с ФИО\n"
        "• Страница с пропиской\n\n"
        "_Отправь фото по очереди, затем нажми кнопку «Готово»_",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([back_to_menu_btn()]),
    )
    return PHOTO_DOCS


def photo_keyboard(count: int) -> InlineKeyboardMarkup:
    """Клавиатура после получения фото — кнопка Готово + Назад."""
    rows = []
    if count > 0:
        rows.append([InlineKeyboardButton(f"✅ Готово ({count} фото)", callback_data="photos_done")])
    rows.append(back_to_menu_btn())
    return InlineKeyboardMarkup(rows)


# ══════════════════════════════════════════════════════════════
#  Сбор анкеты
# ══════════════════════════════════════════════════════════════

async def receive_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Принимаем фото документов."""
    if "photos" not in context.user_data:
        context.user_data["photos"] = []

    if update.message.photo:
        context.user_data["photos"].append(update.message.photo[-1].file_id)
        count = len(context.user_data["photos"])
        await update.message.reply_text(
            f"📎 Фото {count} получено. Пришли ещё или нажми «Готово»",
            parse_mode="Markdown",
            reply_markup=photo_keyboard(count),
        )
    else:
        await update.message.reply_text(
            "⚠️ Пожалуйста, отправь фото документа.",
            reply_markup=photo_keyboard(len(context.user_data["photos"])),
        )
    return PHOTO_DOCS


async def photos_done(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Нажата кнопка Готово после загрузки фото."""
    query = update.callback_query
    await query.answer()

    if not context.user_data.get("photos"):
        await query.answer("⚠️ Сначала отправь хотя бы одно фото!", show_alert=True)
        return PHOTO_DOCS

    await query.edit_message_text(
        "💳 *Шаг 2 из 6:* Введите номер карты",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([back_to_menu_btn()]),
    )
    return CARD_NUMBER



async def receive_card_number(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["card_number"] = update.message.text
    await update.message.reply_text(
        "🔐 *Шаг 3 из 6:* Введите логин от личного кабинета",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([back_to_menu_btn()]),
    )
    return LOGIN


async def receive_login(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["login"] = update.message.text
    await update.message.reply_text(
        "🔑 *Шаг 4 из 6:* Введите пароль от личного кабинета",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([back_to_menu_btn()]),
    )
    return PASSWORD


async def receive_password(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["password"] = update.message.text
    await update.message.reply_text(
        "🗝 *Шаг 5 из 6:* Кодовое слово (если есть, иначе напиши *нет*)",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([back_to_menu_btn()]),
    )
    return CODE_WORD


async def receive_code_word(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["code_word"] = update.message.text
    await update.message.reply_text(
        "🔢 *Шаг 6 из 6:* Введите пинкод карты",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([back_to_menu_btn()]),
    )
    return PIN_CODE


async def receive_pin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["pin"] = update.message.text
    await finish_application(update, context)
    return ConversationHandler.END


# ══════════════════════════════════════════════════════════════
#  Завершение — отправка заявки
# ══════════════════════════════════════════════════════════════

async def finish_application(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    d    = context.user_data
    bot  = update.get_bot()

    # Текст заявки
    application_text = (
        f"📥 *Новая заявка на продажу карты!*\n"
        f"{'─' * 32}\n"
        f"👤 {user.full_name} (@{user.username or '—'})\n"
        f"🆔 ID: `{user.id}`\n\n"
        f"🏦 Банк: {d.get('bank', '—')}\n"
        f"💳 Номер карты: `{d.get('card_number', '—')}`\n"
        f"🔐 Логин: `{d.get('login', '—')}`\n"
        f"🔑 Пароль: `{d.get('password', '—')}`\n"
        f"🗝 Кодовое слово: `{d.get('code_word', '—')}`\n"
        f"🔢 Пинкод: `{d.get('pin', '—')}`"
    )

    try:
        # Сначала отправляем текст
        await bot.send_message(
            chat_id=ADMIN_ID,
            text=application_text,
            parse_mode="Markdown",
        )
        # Затем фото документов
        photos = d.get("photos", [])
        if photos:
            from telegram import InputMediaPhoto
            media = [InputMediaPhoto(media=p) for p in photos]
            await bot.send_media_group(chat_id=ADMIN_ID, media=media)
    except Exception as e:
        logging.error(f"Ошибка отправки заявки: {e}")

    # Ответ пользователю
    await update.message.reply_text(
        "✅ Ваша заявка отправлена!\n\n"
        "⏳ Ожидайте проверки. Мы свяжемся с вами в ближайшее время.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("◀️ В главное меню", callback_data="start_menu")]
        ]),
    )
    context.user_data.clear()


async def return_to_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    await query.edit_message_text(MAIN_MENU_TEXT, reply_markup=main_menu_keyboard())


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(MAIN_MENU_TEXT, reply_markup=main_menu_keyboard())
    return ConversationHandler.END


# ══════════════════════════════════════════════════════════════
#  Запуск
# ══════════════════════════════════════════════════════════════

def main() -> None:
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    sell_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(sell_card_start, pattern="^sell_card$")],
        states={
            CHOOSE_COUNTRY: [
                CallbackQueryHandler(choose_country, pattern="^country_"),
                CallbackQueryHandler(back_to_menu, pattern="^back_to_menu$"),
            ],
            CHOOSE_BANK: [
                CallbackQueryHandler(choose_bank, pattern="^bank_"),
                CallbackQueryHandler(back_to_menu, pattern="^back_to_menu$"),
            ],
            PHOTO_DOCS: [
                MessageHandler(filters.PHOTO, receive_photo),
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_photo),
                CallbackQueryHandler(photos_done, pattern="^photos_done$"),
                CallbackQueryHandler(back_to_menu, pattern="^back_to_menu$"),
            ],
            CARD_NUMBER: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_card_number),
                CallbackQueryHandler(back_to_menu, pattern="^back_to_menu$"),
            ],
            LOGIN: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_login),
                CallbackQueryHandler(back_to_menu, pattern="^back_to_menu$"),
            ],
            PASSWORD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_password),
                CallbackQueryHandler(back_to_menu, pattern="^back_to_menu$"),
            ],
            CODE_WORD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_code_word),
                CallbackQueryHandler(back_to_menu, pattern="^back_to_menu$"),
            ],
            PIN_CODE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_pin),
                CallbackQueryHandler(back_to_menu, pattern="^back_to_menu$"),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CommandHandler("start", start),
        ],
        per_message=False,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(sell_conv)
    app.add_handler(CallbackQueryHandler(back_to_menu, pattern="^back_to_menu$"))
    app.add_handler(CallbackQueryHandler(return_to_start, pattern="^start_menu$"))

    print("✅ Бот запущен. Нажмите Ctrl+C для остановки.")
    app.run_polling()


if __name__ == "__main__":
    main()
