from functools import wraps
from telegram import Update
from telegram.ext import ContextTypes
from utils.cache import track_spam, is_banned, get_ban_remaining
from utils.logger import get_logger
import config

log = get_logger(__name__)


def admin_only(func):
    """Blocks non-admin users. Admins must also have a valid password session."""
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        from utils.admin_session import is_session_valid
        user_id = update.effective_user.id

        if user_id not in config.ADMIN_IDS:
            if update.callback_query:
                await update.callback_query.answer("⛔ Admin only!", show_alert=True)
            else:
                await update.message.reply_text(
                    "⛔ <b>Access Denied.</b>\n\nThis command is for admins only.",
                    parse_mode="HTML",
                )
            log.warning(f"Unauthorized admin access by user {user_id}")
            return

        if not is_session_valid(user_id):
            if update.callback_query:
                await update.callback_query.answer(
                    "🔐 Session expired. Send /admin to login again.", show_alert=True
                )
            else:
                await update.message.reply_text(
                    "🔐 <b>Session Expired!</b>\n\n"
                    "Your admin session has expired.\n"
                    "Send /admin and enter your password to continue.",
                    parse_mode="HTML",
                )
            return

        return await func(update, context, *args, **kwargs)
    return wrapper


def anti_spam(func):
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user = update.effective_user
        if not user:
            return await func(update, context, *args, **kwargs)

        user_id = user.id
        if user_id in config.ADMIN_IDS:
            return await func(update, context, *args, **kwargs)

        if is_banned(user_id):
            remaining = get_ban_remaining(user_id)
            msg = f"⏳ <b>Slow down!</b>\n\nYou've been temporarily rate-limited.\nTry again in <b>{remaining}s</b>."
            if update.message:
                await update.message.reply_text(msg, parse_mode="HTML")
            elif update.callback_query:
                await update.callback_query.answer(f"Rate limited. Wait {remaining}s.", show_alert=True)
            return

        if track_spam(user_id, config.SPAM_WINDOW, config.SPAM_MAX_MESSAGES, config.SPAM_BAN_DURATION):
            msg = (
                f"🚫 <b>Anti-Spam Triggered!</b>\n\n"
                f"You're sending messages too fast.\n"
                f"Cooling down for <b>{config.SPAM_BAN_DURATION}s</b>."
            )
            if update.message:
                await update.message.reply_text(msg, parse_mode="HTML")
            log.warning(f"Spam detected from user {user_id} ({user.username})")
            return

        return await func(update, context, *args, **kwargs)
    return wrapper


def force_subscribe(func):
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id
        if user_id in config.ADMIN_IDS:
            return await func(update, context, *args, **kwargs)
        try:
            member = await context.bot.get_chat_member(config.FORCE_SUB_CHANNEL_ID, user_id)
            if member.status in ("left", "kicked", "banned"):
                raise Exception("Not a member")
        except Exception:
            from utils.keyboards import force_sub_keyboard
            msg = (
                "🔒 <b>Access Restricted!</b>\n\n"
                "You must join our channel to use this bot.\n\n"
                f"📢 Channel: {config.FORCE_SUB_CHANNEL}\n\n"
                "After joining, tap <b>I've Joined</b> ✅"
            )
            kb = force_sub_keyboard(config.FORCE_SUB_CHANNEL)
            if update.message:
                await update.message.reply_text(msg, reply_markup=kb, parse_mode="HTML")
            elif update.callback_query:
                await update.callback_query.message.reply_text(msg, reply_markup=kb, parse_mode="HTML")
            return
        return await func(update, context, *args, **kwargs)
    return wrapper


def log_action(action_name: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
            user = update.effective_user
            uid = user.id if user else "unknown"
            uname = f"@{user.username}" if user and user.username else str(uid)
            log.info(f"[{action_name}] user={uid} ({uname})")
            return await func(update, context, *args, **kwargs)
        return wrapper
    return decorator
