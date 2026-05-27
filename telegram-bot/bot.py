#!/usr/bin/env python3
"""
Study Material Telegram Bot
python-telegram-bot v21+ | Production-ready
Compatible with: Replit, Render, Fly.io, Koyeb, Railway
"""

# ── Standard library ──────────────────────────────────────────────────────────
import asyncio
import os
import sys
import datetime

# ── Telegram ──────────────────────────────────────────────────────────────────
from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
)

# ── Project imports ───────────────────────────────────────────────────────────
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

log = get_logger(__name__)

# ── Bot command list shown in Telegram menu ────────────────────────────────────
BOT_COMMANDS = [
    BotCommand("start",     "🏠 Start the bot"),
    BotCommand("search",    "🔍 Search materials"),
    BotCommand("stats",     "📊 View statistics"),
    BotCommand("ai",        "🤖 Ask AI a study question"),
    BotCommand("admin",     "🛡️ Admin panel (admin only)"),
    BotCommand("broadcast", "📢 Broadcast message (admin only)"),
    BotCommand("help",      "ℹ️ Help & commands"),
]


# ── Lifecycle hooks ────────────────────────────────────────────────────────────

async def post_init(app: Application) -> None:
    """Runs once after the bot connects — init DB, set commands, notify admins."""
    await db.init()
    await app.bot.set_my_commands(BOT_COMMANDS)

    bot_info = await app.bot.get_me()
    log.info(f"Bot started: @{bot_info.username} (ID: {bot_info.id})")
    log.info(f"{BOT_NAME} v{BOT_VERSION} is running")

    started_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for admin_id in ADMIN_IDS:
        try:
            await app.bot.send_message(
                chat_id=admin_id,
                text=(
                    f"✅ <b>{BOT_NAME} is online!</b>\n\n"
                    f"🤖 Version: <b>{BOT_VERSION}</b>\n"
                    f"🕐 Started: <code>{started_at}</code>"
                ),
                parse_mode="HTML",
            )
        except Exception:
            pass  # Admin may have never started the bot


async def post_shutdown(app: Application) -> None:
    """Runs once before shutdown — close DB connections cleanly."""
    await db.close()
    log.info("Bot shut down cleanly.")


# ── Shared command handlers ────────────────────────────────────────────────────

async def help_command(update: Update, context) -> None:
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
    await update.message.reply_text(
        text, reply_markup=back_to_menu_keyboard(), parse_mode="HTML"
    )


async def global_text_handler(update: Update, context) -> None:
    """Routes plain text messages to search or admin flows based on state."""
    from handlers.admin import _dispatch_admin_text
    state = context.user_data.get("state", "")
    if "search" in state:
        await handle_search_input(update, context)
    elif update.effective_user and update.effective_user.id in ADMIN_IDS:
        await _dispatch_admin_text(update, context)


# ── Application builder ────────────────────────────────────────────────────────

def build_app() -> Application:
    """Build and configure the Telegram Application with all handlers."""

    app: Application = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .post_init(post_init)       # async init after connection
        .post_shutdown(post_shutdown)  # async cleanup on exit
        .build()
    )

    # Core handlers (registered first for priority)
    app.add_handler(CommandHandler("help", help_command))

    # Feature handler groups
    register_start_handlers(app)
    register_category_handlers(app)
    register_search_handlers(app)
    register_stats_handlers(app)
    register_admin_handlers(app)
    register_broadcast_handlers(app)
    register_ai_handlers(app)

    # Catch-all for plain text (search input / admin state machine)
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, global_text_handler)
    )

    # Scheduled backup job (requires job-queue extra installed)
    if app.job_queue:
        app.job_queue.run_repeating(
            scheduled_backup_job,
            interval=BACKUP_INTERVAL_HOURS * 3600,
            first=BACKUP_INTERVAL_HOURS * 3600,
            name="backup",
        )
        log.info(f"Backup job scheduled every {BACKUP_INTERVAL_HOURS}h")

    return app


# ── Entry point ────────────────────────────────────────────────────────────────

async def run_bot() -> None:
    """
    Async startup using the manual context-manager pattern.

    WHY this instead of app.run_polling():
      - Render, Fly.io, Koyeb, and Railway all run Python in a thread
        that has NO pre-existing event loop.
      - asyncio.run() (called below) creates a brand-new event loop,
        then executes this coroutine inside it — no RuntimeError.
      - The 'async with app' block calls initialize() and shutdown()
        automatically, so the post_init / post_shutdown hooks still fire.
      - asyncio.Event().wait() keeps the coroutine alive indefinitely
        until SIGTERM / Ctrl-C is received, at which point the 'async with'
        block exits and stop() + shutdown() are called cleanly.
    """
    # ── Guard: token must be set ───────────────────────────────────────────
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        log.error("BOT_TOKEN is not set! Add it to your .env file.")
        sys.exit(1)

    # ── Keep-alive server (non-blocking background thread) ─────────────────
    from keep_alive import keep_alive
    keep_alive()

    log.info(f"Starting {BOT_NAME} v{BOT_VERSION}...")

    app = build_app()

    # ── Manual async startup (v21+ compatible) ─────────────────────────────
    async with app:
        # initialize() triggers post_init → DB init, set commands, notify admins
        await app.initialize()
        await app.start()

        # Start receiving updates from Telegram
        await app.updater.start_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True,  # skip messages sent while offline
        )

        log.info("Bot is polling. Press Ctrl+C to stop.")

        # Block here forever (until SIGTERM / KeyboardInterrupt)
        await asyncio.Event().wait()

        # ── Clean shutdown ─────────────────────────────────────────────────
        await app.updater.stop()
        await app.stop()
        # post_shutdown (db.close) is called automatically by 'async with'


def main() -> None:
    """
    Synchronous entry point.
    asyncio.run() creates a fresh event loop — fixes:
      RuntimeError: There is no current event loop in thread 'MainThread'
      RuntimeWarning: coroutine was never awaited
    """
    try:
        asyncio.run(run_bot())
    except KeyboardInterrupt:
        log.info("Stopped by user (KeyboardInterrupt).")


if __name__ == "__main__":
    main()
