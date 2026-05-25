#!/usr/bin/env python3
"""
Study Material Telegram Bot — Main Entry Point
"""
import asyncio
import os
import sys

from telegram import Update, BotCommand
from telegram.ext import Application, ApplicationBuilder

from config import BOT_TOKEN, ADMIN_IDS, BACKUP_INTERVAL_HOURS, BOT_NAME, BOT_VERSION
from utils.database import db
from utils.logger import get_logger
from utils.backup import scheduled_backup_job
from handlers.start import register_start_handlers
from handlers.categories import register_category_handlers
from handlers.search import register_search_handlers, handle_search_input
from handlers.stats import register_stats_handlers
from handlers.admin import register_admin_handlers
from handlers.broadcast import register_broadcast_handlers
from handlers.ai import register_ai_handlers
from telegram.ext import MessageHandler, filters

log = get_logger(__name__)

BOT_COMMANDS = [
    BotCommand("start", "🏠 Start the bot"),
    BotCommand("search", "🔍 Search materials"),
    BotCommand("stats", "📊 View statistics"),
    BotCommand("ai", "🤖 Ask AI a study question"),
    BotCommand("admin", "🛡️ Admin panel (admin only)"),
    BotCommand("broadcast", "📢 Broadcast message (admin only)"),
    BotCommand("help", "ℹ️ Help & commands"),
]


async def post_init(app: Application):
    await db.init()
    await app.bot.set_my_commands(BOT_COMMANDS)
    bot_info = await app.bot.get_me()
    log.info(f"Bot started: @{bot_info.username} (ID: {bot_info.id})")
    log.info(f"{BOT_NAME} v{BOT_VERSION} is running")
    for admin_id in ADMIN_IDS:
        try:
            await app.bot.send_message(
                chat_id=admin_id,
                text=(
                    f"✅ <b>{BOT_NAME} is online!</b>\n\n"
                    f"🤖 Version: <b>{BOT_VERSION}</b>\n"
                    f"🕐 Started at: <code>{__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</code>"
                ),
                parse_mode="HTML",
            )
        except Exception:
            pass


async def post_shutdown(app: Application):
    await db.close()
    log.info("Bot shut down cleanly.")


async def help_command(update, context):
    from utils.keyboards import back_to_menu_keyboard
    text = (
        f"ℹ️ <b>{BOT_NAME} — Help</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📚 <b>User Commands:</b>\n"
        f"/start — Start the bot & show menu\n"
        f"/search — Search for study materials\n"
        f"/stats — View bot statistics\n"
        f"/ai [question] — Ask AI a study question\n"
        f"/help — Show this help message\n\n"
        f"🛡️ <b>Admin Commands:</b>\n"
        f"/admin — Open admin panel\n"
        f"/broadcast — Broadcast to all users\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"<i>Tap any button in the menu to browse materials!</i>"
    )
    await update.message.reply_text(text, reply_markup=back_to_menu_keyboard(), parse_mode="HTML")


async def unknown_command(update: Update, context):
    from utils.keyboards import back_to_menu_keyboard
    await update.message.reply_text(
        "❓ Unknown command. Use /help to see all commands.",
        reply_markup=back_to_menu_keyboard(),
        parse_mode="HTML",
    )


async def global_text_handler(update: Update, context):
    from handlers.search import handle_search_input
    from handlers.admin import _dispatch_admin_text
    state = context.user_data.get("state", "")
    if "search" in state:
        await handle_search_input(update, context)
    elif update.effective_user.id in ADMIN_IDS:
        await _dispatch_admin_text(update, context)


def build_app() -> Application:
    app = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    from telegram.ext import CommandHandler
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("start", __import__("handlers.start", fromlist=["start_command"]).start_command))

    register_start_handlers(app)
    register_category_handlers(app)
    register_search_handlers(app)
    register_stats_handlers(app)
    register_admin_handlers(app)
    register_broadcast_handlers(app)
    register_ai_handlers(app)

    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, global_text_handler)
    )
    app.add_handler(CommandHandler("help", help_command))

    if app.job_queue:
        app.job_queue.run_repeating(
            scheduled_backup_job,
            interval=BACKUP_INTERVAL_HOURS * 3600,
            first=BACKUP_INTERVAL_HOURS * 3600,
            name="backup",
        )
        log.info(f"Backup job scheduled every {BACKUP_INTERVAL_HOURS}h")

    return app


def main():
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        log.error("BOT_TOKEN is not set! Create a .env file with BOT_TOKEN=your_token")
        sys.exit(1)

    # Start the Flask keep-alive server BEFORE the bot starts polling.
    # This opens port 8080 so UptimeRobot can ping your Replit URL
    # every 5 minutes and prevent it from sleeping.
    from keep_alive import keep_alive
    keep_alive()

    log.info(f"Starting {BOT_NAME} v{BOT_VERSION}...")
    app = build_app()
    app.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
        close_loop=False,
    )


if __name__ == "__main__":
    main()
