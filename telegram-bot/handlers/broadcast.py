import asyncio
from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from utils.database import db
from utils.keyboards import admin_panel_keyboard, cancel_keyboard, confirm_keyboard
from utils.decorators import admin_only, log_action
from utils.logger import get_logger

log = get_logger(__name__)

STATE_BROADCAST_MSG = "broadcast_msg"
STATE_BROADCAST_CONFIRM = "broadcast_confirm"


@admin_only
@log_action("BROADCAST_START")
async def broadcast_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["state"] = STATE_BROADCAST_MSG
    await query.edit_message_text(
        "📢 <b>Broadcast Message</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "✏️ Send the message you want to broadcast to <b>all users</b>.\n\n"
        "Supports: Text, Photos, Videos, Documents\n"
        "You can use HTML formatting.\n"
        "━━━━━━━━━━━━━━━━━━━━━",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML",
    )


@admin_only
async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["state"] = STATE_BROADCAST_MSG
    await update.message.reply_text(
        "📢 <b>Broadcast Message</b>\n\n"
        "Send the message you want to broadcast to all users:",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML",
    )


@admin_only
async def handle_broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("state") != STATE_BROADCAST_MSG:
        return

    msg = update.message
    context.user_data["broadcast_message"] = {
        "text": msg.text or msg.caption or "",
        "photo": msg.photo[-1].file_id if msg.photo else None,
        "video": msg.video.file_id if msg.video else None,
        "document": msg.document.file_id if msg.document else None,
    }
    context.user_data["state"] = STATE_BROADCAST_CONFIRM

    total = await db.get_total_users()
    preview = msg.text or msg.caption or "[Media file]"

    await msg.reply_text(
        f"📢 <b>Broadcast Preview</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Recipients: <b>{total:,} users</b>\n\n"
        f"📝 Message preview:\n<blockquote>{preview[:200]}</blockquote>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"⚠️ Are you sure you want to send this to ALL users?",
        reply_markup=confirm_keyboard("broadcast"),
        parse_mode="HTML",
    )


@admin_only
async def confirm_broadcast_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("📤 Starting broadcast...")
    context.user_data.pop("state", None)

    bdata = context.user_data.pop("broadcast_message", {})
    if not bdata:
        await query.edit_message_text("❌ No message to broadcast.", reply_markup=admin_panel_keyboard(), parse_mode="HTML")
        return

    users = await db.get_all_users()
    total = len(users)

    progress_msg = await query.edit_message_text(
        f"📤 <b>Broadcasting...</b>\n\n⏳ Sending to {total:,} users...",
        parse_mode="HTML",
    )

    success = 0
    failed = 0
    blocked = 0

    for i, user in enumerate(users):
        uid = int(user.get("_id") or user.get("id", 0))
        try:
            if bdata.get("photo"):
                await context.bot.send_photo(
                    chat_id=uid,
                    photo=bdata["photo"],
                    caption=bdata.get("text", ""),
                    parse_mode="HTML",
                )
            elif bdata.get("video"):
                await context.bot.send_video(
                    chat_id=uid,
                    video=bdata["video"],
                    caption=bdata.get("text", ""),
                    parse_mode="HTML",
                )
            elif bdata.get("document"):
                await context.bot.send_document(
                    chat_id=uid,
                    document=bdata["document"],
                    caption=bdata.get("text", ""),
                    parse_mode="HTML",
                )
            else:
                await context.bot.send_message(
                    chat_id=uid,
                    text=bdata["text"],
                    parse_mode="HTML",
                )
            success += 1
        except Exception as e:
            err_str = str(e).lower()
            if "blocked" in err_str or "deactivated" in err_str:
                blocked += 1
            else:
                failed += 1

        if (i + 1) % 50 == 0:
            try:
                await progress_msg.edit_text(
                    f"📤 <b>Broadcasting...</b>\n\n"
                    f"✅ Sent: {success}\n❌ Failed: {failed}\n🚫 Blocked: {blocked}\n"
                    f"📊 Progress: {i + 1}/{total}",
                    parse_mode="HTML",
                )
            except Exception:
                pass
        await asyncio.sleep(0.05)

    await progress_msg.edit_text(
        f"✅ <b>Broadcast Complete!</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Total Recipients: <b>{total:,}</b>\n"
        f"✅ Delivered: <b>{success:,}</b>\n"
        f"🚫 Blocked/Left: <b>{blocked:,}</b>\n"
        f"❌ Failed: <b>{failed:,}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━",
        reply_markup=admin_panel_keyboard(),
        parse_mode="HTML",
    )
    log.info(f"Broadcast complete: {success} sent, {failed} failed, {blocked} blocked")


def register_broadcast_handlers(app):
    app.add_handler(CommandHandler("broadcast", broadcast_command))
    app.add_handler(CallbackQueryHandler(broadcast_callback, pattern="^admin:broadcast$"))
    app.add_handler(CallbackQueryHandler(confirm_broadcast_callback, pattern="^confirm:broadcast$"))
    app.add_handler(MessageHandler(
        (filters.TEXT | filters.PHOTO | filters.VIDEO | filters.Document.ALL)
        & ~filters.COMMAND
        & filters.User(
            __import__("config").ADMIN_IDS
        ),
        handle_broadcast_message,
    ))
