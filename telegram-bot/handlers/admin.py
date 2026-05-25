from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from utils.database import db
from utils.keyboards import (
    admin_panel_keyboard, upload_category_keyboard, upload_subject_keyboard,
    back_to_menu_keyboard, cancel_keyboard,
)
from utils.decorators import admin_only, log_action
from utils.admin_session import (
    is_session_valid, create_session, revoke_session,
    session_remaining_minutes, is_locked_out, record_failed_attempt, verify_password,
)
from utils.backup import create_backup
from utils.logger import get_logger
import config
import os

log = get_logger(__name__)

STATE_WAITING_PASSWORD = "waiting_password"
STATE_UPLOAD_CAT = "upload_cat"
STATE_UPLOAD_SUBJ = "upload_subj"
STATE_UPLOAD_NAME = "upload_name"
STATE_UPLOAD_FILE = "upload_file"
STATE_REMOVE_ID = "remove_id"


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id not in config.ADMIN_IDS:
        await update.message.reply_text(
            "⛔ <b>Access Denied.</b>\n\nThis command is for admins only.",
            parse_mode="HTML",
        )
        log.warning(f"Non-admin user {user_id} tried /admin")
        return

    if is_session_valid(user_id):
        remaining = session_remaining_minutes(user_id)
        await _show_admin_panel(update, context, remaining)
        return

    locked, seconds_left = is_locked_out(user_id)
    if locked:
        mins = seconds_left // 60
        secs = seconds_left % 60
        await update.message.reply_text(
            f"🔒 <b>Account Temporarily Locked!</b>\n\n"
            f"Too many failed password attempts.\n"
            f"⏳ Try again in <b>{mins}m {secs}s</b>.",
            parse_mode="HTML",
        )
        return

    context.user_data["state"] = STATE_WAITING_PASSWORD
    await update.message.reply_text(
        "🔐 <b>Admin Login</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "🔑 Enter your <b>admin password</b> to continue:\n\n"
        f"<i>⚠️ You have {config.ADMIN_MAX_ATTEMPTS} attempts before lockout.</i>\n"
        "━━━━━━━━━━━━━━━━━━━━━",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML",
    )
    log.info(f"Admin {user_id} prompted for password")


async def handle_password_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("state") != STATE_WAITING_PASSWORD:
        return

    user_id = update.effective_user.id
    entered = update.message.text.strip()

    try:
        await update.message.delete()
    except Exception:
        pass

    locked, seconds_left = is_locked_out(user_id)
    if locked:
        mins = seconds_left // 60
        secs = seconds_left % 60
        context.user_data.clear()
        await update.message.reply_text(
            f"🔒 <b>Locked Out!</b>\n\nTry again in <b>{mins}m {secs}s</b>.",
            parse_mode="HTML",
        )
        return

    if verify_password(user_id, entered):
        create_session(user_id)
        context.user_data.clear()
        log.info(f"Admin {user_id} logged in successfully")
        await update.message.reply_text(
            f"✅ <b>Login Successful!</b>\n\n"
            f"👋 Welcome, <b>{update.effective_user.first_name}</b>!\n"
            f"🕐 Session valid for <b>{config.ADMIN_SESSION_MINUTES} minutes</b>.",
            parse_mode="HTML",
        )
        await _show_admin_panel(update, context, config.ADMIN_SESSION_MINUTES)
    else:
        attempts, locked_now = record_failed_attempt(user_id)
        if locked_now:
            context.user_data.clear()
            await update.message.reply_text(
                f"🚫 <b>Too Many Failed Attempts!</b>\n\n"
                f"You've been locked out for <b>{config.ADMIN_LOCKOUT_MINUTES} minutes</b>.\n"
                f"Contact the bot owner if you forgot your password.",
                parse_mode="HTML",
            )
            log.warning(f"Admin {user_id} locked out after {config.ADMIN_MAX_ATTEMPTS} failed attempts")
        else:
            remaining_attempts = config.ADMIN_MAX_ATTEMPTS - attempts
            await update.message.reply_text(
                f"❌ <b>Wrong Password!</b>\n\n"
                f"⚠️ <b>{remaining_attempts}</b> attempt(s) remaining before lockout.\n\n"
                f"Try again:",
                reply_markup=cancel_keyboard(),
                parse_mode="HTML",
            )
            log.warning(f"Admin {user_id} wrong password attempt {attempts}/{config.ADMIN_MAX_ATTEMPTS}")


async def _show_admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE, remaining_minutes: int):
    stats = await db.get_stats()
    text = (
        f"🛡️ <b>Admin Panel</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Total Users: <b>{stats['total_users']:,}</b>\n"
        f"📅 Active Today: <b>{stats['daily_active']:,}</b>\n"
        f"⬆️ Uploads: <b>{stats['total_uploads']:,}</b>\n"
        f"⬇️ Downloads: <b>{stats['total_downloads']:,}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🔐 Session: <b>{remaining_minutes}m remaining</b>\n\n"
        f"👇 Select an action:"
    )
    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📤 Upload Material", callback_data="admin:upload"),
            InlineKeyboardButton("🗑️ Remove Material", callback_data="admin:remove"),
        ],
        [
            InlineKeyboardButton("📢 Broadcast", callback_data="admin:broadcast"),
            InlineKeyboardButton("📊 Full Stats", callback_data="admin:stats"),
        ],
        [
            InlineKeyboardButton("💾 Backup Now", callback_data="admin:backup"),
            InlineKeyboardButton("📋 All Files", callback_data="admin:listfiles"),
        ],
        [
            InlineKeyboardButton("🔓 Logout", callback_data="admin:logout"),
            InlineKeyboardButton("🔙 Main Menu", callback_data="main_menu"),
        ],
    ])
    if update.message:
        await update.message.reply_text(text, reply_markup=kb, parse_mode="HTML")
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=kb, parse_mode="HTML")


@admin_only
@log_action("ADMIN_PANEL")
async def admin_panel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    remaining = session_remaining_minutes(update.effective_user.id)
    await _show_admin_panel(update, context, remaining)


async def logout_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    await query.answer("✅ Logged out.")
    revoke_session(user_id)
    context.user_data.clear()
    await query.edit_message_text(
        "🔓 <b>Logged Out Successfully!</b>\n\n"
        "Your admin session has been ended.\n"
        "Send /admin to login again.",
        reply_markup=back_to_menu_keyboard(),
        parse_mode="HTML",
    )
    log.info(f"Admin {user_id} logged out")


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
        + "\n".join(lines)
        + "\n\n━━━━━━━━━━━━━━━━━━━━━\n"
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


async def _dispatch_admin_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = context.user_data.get("state")
    if state == STATE_WAITING_PASSWORD:
        await handle_password_input(update, context)
    elif state == STATE_UPLOAD_NAME:
        await handle_upload_name(update, context)
    elif state == STATE_REMOVE_ID:
        await handle_remove_id(update, context)


def register_admin_handlers(app):
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("logout", _logout_command))
    app.add_handler(CallbackQueryHandler(admin_panel_callback, pattern="^admin:panel$"))
    app.add_handler(CallbackQueryHandler(logout_callback, pattern="^admin:logout$"))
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
        (filters.Document.ALL | filters.PHOTO | filters.VIDEO | filters.AUDIO)
        & filters.User(config.ADMIN_IDS),
        handle_upload_file,
    ))


async def _logout_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in config.ADMIN_IDS:
        return
    revoke_session(user_id)
    context.user_data.clear()
    await update.message.reply_text(
        "🔓 <b>Logged Out!</b>\n\nSend /admin to login again.",
        reply_markup=back_to_menu_keyboard(),
        parse_mode="HTML",
    )
