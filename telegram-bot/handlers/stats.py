from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler
from utils.database import db
from utils.keyboards import back_to_menu_keyboard
from utils.decorators import anti_spam, admin_only
from utils.logger import get_logger
from datetime import datetime

log = get_logger(__name__)


@anti_spam
async def stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    stats = await db.get_stats()
    text = _format_stats(stats, is_admin=False)
    await query.edit_message_text(text, reply_markup=back_to_menu_keyboard(), parse_mode="HTML")


@anti_spam
async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = await db.get_stats()
    text = _format_stats(stats, is_admin=False)
    await update.message.reply_text(text, reply_markup=back_to_menu_keyboard(), parse_mode="HTML")


@admin_only
async def admin_stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    stats = await db.get_stats()
    text = _format_stats(stats, is_admin=True)
    await query.edit_message_text(text, reply_markup=back_to_menu_keyboard(), parse_mode="HTML")


@admin_only
async def fullstats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = await db.get_stats()
    text = _format_stats(stats, is_admin=True)
    await update.message.reply_text(text, reply_markup=back_to_menu_keyboard(), parse_mode="HTML")


def _format_stats(stats: dict, is_admin: bool) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
    text = (
        f"📊 <b>Bot Statistics</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 <b>Total Users:</b> {stats['total_users']:,}\n"
        f"📅 <b>Active Today:</b> {stats['daily_active']:,}\n"
        f"⬇️ <b>Total Downloads:</b> {stats['total_downloads']:,}\n"
    )
    if is_admin:
        text += f"⬆️ <b>Total Uploads:</b> {stats['total_uploads']:,}\n"
    text += (
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🕐 <i>Updated: {now}</i>"
    )
    return text


def register_stats_handlers(app):
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("fullstats", fullstats_command))
    app.add_handler(CallbackQueryHandler(stats_callback, pattern="^stats$"))
    app.add_handler(CallbackQueryHandler(admin_stats_callback, pattern="^admin:stats$"))
