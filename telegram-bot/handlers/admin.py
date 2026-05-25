from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from utils.database import db
from utils.keyboards import (
    admin_panel_keyboard, upload_category_keyboard, upload_subject_keyboard,
    back_to_menu_keyboard, cancel_keyboard,
)
from utils.decorators import admin_only, log_action
from utils.backup import create_backup
from utils.logger import get_logger
import config
import os

log = get_logger(__name__)

STATE_UPLOAD_CAT = "upload_cat"
STATE_UPLOAD_SUBJ = "upload_subj"
STATE_UPLOAD_NAME = "upload_name"
STATE_UPLOAD_FILE = "upload_file"
STATE_REMOVE_ID = "remove_id"


@admin_only
@log_action("ADMIN_PANEL")
async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = await db.get_stats()
    text = (
        f"🛡️ <b>Admin Panel</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Total Users: <b>{stats['total_users']:,}</b>\n"
        f"📅 Active Today: <b>{stats['daily_active']:,}</b>\n"
        f"⬆️ Uploads: <b>{stats['total_uploads']:,}</b>\n"
        f"⬇️ Downloads: <b>{stats['total_downloads']:,}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👇 Select an action:"
    )
    if update.message:
        await update.message.reply_text(text, reply_markup=admin_panel_keyboard(), parse_mode="HTML")
    else:
        await update.callback_query.edit_message_text(text, reply_markup=admin_panel_keyboard(), parse_mode="HTML")


@admin_only
async def upload_start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    context.user_data["state"] = STATE_UPLOAD_CAT
    await query.edit_message_text(
        "📤 <b>Upload Material — Step 1/4</b>\n\n"
        "📂 Choose a <b>category</b>:",
        reply_markup=upload_category_keyboard(),
        parse_mode="HTML",
    )


@admin_only
async def upload_cat_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, category = query.data.split(":", 1)
    context.user_data["upload_cat"] = category
    context.user_data["state"] = STATE_UPLOAD_SUBJ
    cat_name = config.CATEGORIES.get(category, category)
    await query.edit_message_text(
        f"📤 <b>Upload Material — Step 2/4</b>\n\n"
        f"📂 Category: <b>{cat_name}</b>\n\n"
        f"📚 Choose a <b>subject</b>:",
        reply_markup=upload_subject_keyboard(category),
        parse_mode="HTML",
    )


@admin_only
async def upload_subj_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, category, subject = query.data.split(":", 2)
    context.user_data["upload_subj"] = subject
    context.user_data["state"] = STATE_UPLOAD_NAME
    cat_name = config.CATEGORIES.get(category, category)
    subj_name = config.SUBJECTS.get(subject, subject)
    await query.edit_message_text(
        f"📤 <b>Upload Material — Step 3/4</b>\n\n"
        f"📂 {cat_name} › {subj_name}\n\n"
        f"✏️ Send the <b>material name</b> (e.g. <i>Physics Notes Chapter 5</i>):",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML",
    )


@admin_only
async def handle_upload_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("state") != STATE_UPLOAD_NAME:
        return
    name = update.message.text.strip()
    if not name:
        await update.message.reply_text("⚠️ Name cannot be empty. Send a valid name.")
        return
    context.user_data["upload_name"] = name
    context.user_data["state"] = STATE_UPLOAD_FILE
    cat = config.CATEGORIES.get(context.user_data.get("upload_cat", ""), "")
    subj = config.SUBJECTS.get(context.user_data.get("upload_subj", ""), "")
    await update.message.reply_text(
        f"📤 <b>Upload Material — Step 4/4</b>\n\n"
        f"📂 {cat} › {subj}\n"
        f"📝 Name: <b>{name}</b>\n\n"
        f"📎 Now <b>send the file</b> (PDF, ZIP, Image, Video, Document):",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML",
    )


@admin_only
async def handle_upload_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("state") != STATE_UPLOAD_FILE:
        return

    msg = update.message
    file_id = None
    file_type = "document"

    if msg.document:
        file_id = msg.document.file_id
        mime = msg.document.mime_type or ""
        if "pdf" in mime:
            file_type = "pdf"
        elif "zip" in mime or "rar" in mime or "7z" in mime:
            file_type = "zip"
        else:
            file_type = "document"
    elif msg.photo:
        file_id = msg.photo[-1].file_id
        file_type = "photo"
    elif msg.video:
        file_id = msg.video.file_id
        file_type = "video"
    elif msg.audio:
        file_id = msg.audio.file_id
        file_type = "audio"

    if not file_id:
        await msg.reply_text("⚠️ Please send a valid file (document, PDF, image, video, or audio).")
        return

    progress_msg = await msg.reply_text("⏳ <b>Uploading...</b> Processing your file.", parse_mode="HTML")

    category = context.user_data.get("upload_cat", "")
    subject = context.user_data.get("upload_subj", "")
    name = context.user_data.get("upload_name", "Unknown")
    caption = msg.caption or ""

    mat_id = await db.add_material(
        category=category,
        subject=subject,
        name=name,
        file_id=file_id,
        file_type=file_type,
        caption=caption,
        uploader_id=update.effective_user.id,
    )

    context.user_data.clear()

    cat_name = config.CATEGORIES.get(category, category)
    subj_name = config.SUBJECTS.get(subject, subject)

    await progress_msg.edit_text(
        f"✅ <b>Upload Successful!</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🆔 ID: <code>{mat_id}</code>\n"
        f"📝 Name: <b>{name}</b>\n"
        f"📂 Category: {cat_name}\n"
        f"📚 Subject: {subj_name}\n"
        f"🗂️ Type: {file_type.upper()}\n"
        f"━━━━━━━━━━━━━━━━━━━━━",
        reply_markup=admin_panel_keyboard(),
        parse_mode="HTML",
    )
    log.info(f"Material '{name}' uploaded by admin {update.effective_user.id}, id={mat_id}")


@admin_only
async def remove_start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["state"] = STATE_REMOVE_ID
    all_files = await db.get_all_materials_flat()
    if not all_files:
        await query.edit_message_text(
            "📭 <b>No materials to remove.</b>",
            reply_markup=back_to_menu_keyboard(),
            parse_mode="HTML",
        )
        return
    lines = []
    for m in all_files[:20]:
        cat = config.CATEGORIES.get(m.get("category", ""), m.get("category", ""))
        subj = config.SUBJECTS.get(m.get("subject", ""), m.get("subject", ""))
        lines.append(f"• <code>{m['id']}</code> — {m.get('name', '?')} [{cat}/{subj}]")
    text = (
        "🗑️ <b>Remove Material</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "📋 <b>Recent files (copy ID to remove):</b>\n\n"
        + "\n".join(lines) +
        "\n\n━━━━━━━━━━━━━━━━━━━━━\n"
        "✏️ Reply with the <b>Material ID</b> to remove:"
    )
    await query.edit_message_text(text, reply_markup=cancel_keyboard(), parse_mode="HTML")


@admin_only
async def handle_remove_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("state") != STATE_REMOVE_ID:
        return
    mat_id = update.message.text.strip()
    context.user_data.clear()
    success = await db.remove_material(mat_id)
    if success:
        await update.message.reply_text(
            f"✅ <b>Removed successfully!</b>\n\n🆔 <code>{mat_id}</code> has been deleted.",
            reply_markup=admin_panel_keyboard(),
            parse_mode="HTML",
        )
        log.info(f"Material {mat_id} removed by admin {update.effective_user.id}")
    else:
        await update.message.reply_text(
            f"❌ <b>Material not found!</b>\n\nID <code>{mat_id}</code> does not exist.",
            reply_markup=admin_panel_keyboard(),
            parse_mode="HTML",
        )


@admin_only
async def backup_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("⏳ Creating backup...")
    await query.edit_message_text("⏳ <b>Creating backup...</b>", parse_mode="HTML")
    try:
        path = await create_backup()
        size_kb = os.path.getsize(path) / 1024
        await query.message.reply_document(
            document=open(path, "rb"),
            caption=(
                f"🗄️ <b>Manual Backup</b>\n\n"
                f"📦 Size: {size_kb:.1f} KB\n"
                f"✅ Backup created successfully!"
            ),
            parse_mode="HTML",
        )
        await query.edit_message_text(
            "✅ <b>Backup sent!</b>",
            reply_markup=admin_panel_keyboard(),
            parse_mode="HTML",
        )
    except Exception as e:
        log.error(f"Backup error: {e}")
        await query.edit_message_text(
            f"❌ <b>Backup failed!</b>\n\n{e}",
            reply_markup=admin_panel_keyboard(),
            parse_mode="HTML",
        )


@admin_only
async def list_files_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    all_files = await db.get_all_materials_flat()
    if not all_files:
        await query.edit_message_text(
            "📭 <b>No materials uploaded yet.</b>",
            reply_markup=admin_panel_keyboard(),
            parse_mode="HTML",
        )
        return
    lines = [f"📋 <b>All Materials ({len(all_files)} total)</b>\n━━━━━━━━━━━━━━━━━━━━━\n"]
    for m in all_files[:30]:
        icon = {"pdf": "📄", "zip": "🗜️", "photo": "🖼️", "video": "🎥"}.get(m.get("file_type", ""), "📎")
        cat = config.CATEGORIES.get(m.get("category", ""), m.get("category", ""))
        subj = config.SUBJECTS.get(m.get("subject", ""), m.get("subject", ""))
        lines.append(f"{icon} <b>{m.get('name', '?')}</b>\n   └ {cat} › {subj} | ⬇️ {m.get('downloads', 0)}")
    text = "\n".join(lines)
    if len(all_files) > 30:
        text += f"\n\n<i>...and {len(all_files) - 30} more</i>"
    await query.edit_message_text(text, reply_markup=admin_panel_keyboard(), parse_mode="HTML")


def register_admin_handlers(app):
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CallbackQueryHandler(upload_start_callback, pattern="^admin:upload$"))
    app.add_handler(CallbackQueryHandler(upload_cat_callback, pattern=r"^upcat:"))
    app.add_handler(CallbackQueryHandler(upload_subj_callback, pattern=r"^upsubj:"))
    app.add_handler(CallbackQueryHandler(remove_start_callback, pattern="^admin:remove$"))
    app.add_handler(CallbackQueryHandler(backup_callback, pattern="^admin:backup$"))
    app.add_handler(CallbackQueryHandler(list_files_callback, pattern="^admin:listfiles$"))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.User(config.ADMIN_IDS),
        _dispatch_admin_text,
    ))
    app.add_handler(MessageHandler(
        filters.Document.ALL | filters.PHOTO | filters.VIDEO | filters.AUDIO,
        handle_upload_file,
    ))


async def _dispatch_admin_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = context.user_data.get("state")
    if state == STATE_UPLOAD_NAME:
        await handle_upload_name(update, context)
    elif state == STATE_REMOVE_ID:
        await handle_remove_id(update, context)
