from telegram import Update
from telegram.ext import ContextTypes, CallbackQueryHandler
from utils.database import db
from utils.keyboards import subject_keyboard, files_keyboard, back_to_menu_keyboard
from utils.decorators import anti_spam, force_subscribe
from utils.logger import get_logger
import config

log = get_logger(__name__)


@anti_spam
@force_subscribe
async def category_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, category = query.data.split(":", 1)
    cat_name = config.CATEGORIES.get(category, category)
    text = (
        f"📂 <b>{cat_name}</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎯 Select a <b>subject</b> to browse materials:\n\n"
        f"⚛️ Physics  🧪 Chemistry  📐 Maths\n"
        f"🧬 Biology  📖 English\n"
        f"━━━━━━━━━━━━━━━━━━━━━"
    )
    await query.edit_message_text(text, reply_markup=subject_keyboard(category), parse_mode="HTML")


@anti_spam
@force_subscribe
async def subject_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, category, subject = query.data.split(":", 2)

    cat_name = config.CATEGORIES.get(category, category)
    subj_name = config.SUBJECTS.get(subject, subject)

    files, total = await db.get_materials(category, subject, page=0)

    if not files:
        text = (
            f"📂 <b>{cat_name}</b> › {subj_name}\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"📭 <b>No materials available yet!</b>\n\n"
            f"Check back later or use 🔍 Search to find something.\n"
            f"━━━━━━━━━━━━━━━━━━━━━"
        )
        await query.edit_message_text(
            text,
            reply_markup=back_to_menu_keyboard(),
            parse_mode="HTML",
        )
        return

    per_page = config.FILES_PER_PAGE
    total_pages = (total + per_page - 1) // per_page
    text = (
        f"📂 <b>{cat_name}</b> › {subj_name}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📑 <b>{total}</b> material(s) found\n"
        f"📄 Page <b>1</b> of <b>{total_pages}</b>\n\n"
        f"👇 Tap a file to download:\n"
        f"━━━━━━━━━━━━━━━━━━━━━"
    )
    await query.edit_message_text(
        text,
        reply_markup=files_keyboard(files, category, subject, 0, total),
        parse_mode="HTML",
    )


@anti_spam
async def page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    parts = query.data.split(":")
    _, category, subject, page_str = parts
    page = int(page_str)

    cat_name = config.CATEGORIES.get(category, category)
    subj_name = config.SUBJECTS.get(subject, subject)

    files, total = await db.get_materials(category, subject, page=page)
    per_page = config.FILES_PER_PAGE
    total_pages = (total + per_page - 1) // per_page

    text = (
        f"📂 <b>{cat_name}</b> › {subj_name}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📑 <b>{total}</b> material(s) found\n"
        f"📄 Page <b>{page + 1}</b> of <b>{total_pages}</b>\n\n"
        f"👇 Tap a file to download:\n"
        f"━━━━━━━━━━━━━━━━━━━━━"
    )
    await query.edit_message_text(
        text,
        reply_markup=files_keyboard(files, category, subject, page, total),
        parse_mode="HTML",
    )


@anti_spam
@force_subscribe
async def download_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("⏳ Sending file...")
    _, mat_id = query.data.split(":", 1)

    all_files = await db.get_all_materials_flat()
    material = next((m for m in all_files if m.get("id") == mat_id), None)

    if not material:
        await query.message.reply_text("❌ <b>File not found!</b>\n\nIt may have been removed.", parse_mode="HTML")
        return

    file_id = material["file_id"]
    file_type = material.get("file_type", "document")
    name = material.get("name", "Study Material")
    caption = material.get("caption") or (
        f"📁 <b>{name}</b>\n\n"
        f"📂 Category: {config.CATEGORIES.get(material.get('category', ''), material.get('category', ''))}\n"
        f"📚 Subject: {config.SUBJECTS.get(material.get('subject', ''), material.get('subject', ''))}\n\n"
        f"⬇️ <i>Delivered by {config.BOT_NAME}</i>"
    )

    try:
        send = {
            "pdf": query.message.reply_document,
            "zip": query.message.reply_document,
            "document": query.message.reply_document,
            "photo": query.message.reply_photo,
            "video": query.message.reply_video,
            "audio": query.message.reply_audio,
        }.get(file_type, query.message.reply_document)

        await send(file_id, caption=caption, parse_mode="HTML")
        await db.increment_downloads(mat_id)
        log.info(f"File delivered: {mat_id} to user {query.from_user.id}")
    except Exception as e:
        log.error(f"File delivery error for {mat_id}: {e}")
        await query.message.reply_text(
            "❌ <b>Delivery failed!</b>\n\nSorry, the file couldn't be sent. Please try again.",
            parse_mode="HTML",
        )


def register_category_handlers(app):
    app.add_handler(CallbackQueryHandler(category_callback, pattern=r"^cat:"))
    app.add_handler(CallbackQueryHandler(subject_callback, pattern=r"^subj:"))
    app.add_handler(CallbackQueryHandler(page_callback, pattern=r"^page:"))
    app.add_handler(CallbackQueryHandler(download_callback, pattern=r"^dl:"))
