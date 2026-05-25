from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler
from utils.database import db
from utils.keyboards import main_menu_keyboard, back_to_menu_keyboard
from utils.decorators import anti_spam, force_subscribe, log_action
from utils.logger import get_logger
import config

log = get_logger(__name__)

WELCOME_TEXT = """
🎓 <b>Welcome to {name}!</b>

━━━━━━━━━━━━━━━━━━━━━
📚 Your ultimate <b>Study Material Hub</b>!

✅ <b>What we offer:</b>
  📗 Class 11 & 📘 Class 12 Materials
  🎯 WBJEE & 🏫 CUET Prep Resources
  📝 Notes · 📄 PYQs · 📚 Books
  🎥 Lectures · ⭐ Important PDFs

✅ <b>Subjects Available:</b>
  ⚛️ Physics · 🧪 Chemistry
  📐 Mathematics · 🧬 Biology · 📖 English

✅ <b>Features:</b>
  🔍 Smart Search · ⚡ Fast Delivery
  📊 Usage Stats · 📱 Mobile Friendly
━━━━━━━━━━━━━━━━━━━━━

👇 <b>Choose a category to get started!</b>
"""

ABOUT_TEXT = """
ℹ️ <b>About {name}</b>

<b>Version:</b> {version}
<b>Total Users:</b> {total_users:,}
<b>Daily Active:</b> {daily_active:,}

🤖 Built with ❤️ using Python & python-telegram-bot

📢 <b>Official Channel:</b> {channel}

━━━━━━━━━━━━━━━━━━━━━
<i>Your go-to bot for study materials!</i>
"""


@anti_spam
@force_subscribe
@log_action("START")
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    is_new = await db.register_user(user.id, user.username or "", user.first_name or "User")

    greeting = "👋 Welcome back" if not is_new else "🎉 Welcome"
    text = WELCOME_TEXT.format(name=config.BOT_NAME)
    text = f"{greeting}, <b>{user.first_name}</b>!\n\n" + text

    if update.message:
        await update.message.reply_text(
            text,
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )
    else:
        await update.callback_query.edit_message_text(
            text,
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )


async def main_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = update.effective_user
    text = WELCOME_TEXT.format(name=config.BOT_NAME)
    text = f"👋 <b>{user.first_name}</b>!\n\n" + text
    await query.edit_message_text(text, reply_markup=main_menu_keyboard(), parse_mode="HTML")


async def about_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    stats = await db.get_stats()
    text = ABOUT_TEXT.format(
        name=config.BOT_NAME,
        version=config.BOT_VERSION,
        total_users=stats["total_users"],
        daily_active=stats["daily_active"],
        channel=config.FORCE_SUB_CHANNEL,
    )
    await query.edit_message_text(text, reply_markup=back_to_menu_keyboard(), parse_mode="HTML")


async def check_sub_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    try:
        member = await context.bot.get_chat_member(config.FORCE_SUB_CHANNEL_ID, user_id)
        if member.status in ("left", "kicked", "banned"):
            raise Exception("Not a member")
        await query.answer("✅ Verified! You're now a member.", show_alert=True)
        await start_command(update, context)
    except Exception:
        await query.answer("❌ You haven't joined yet. Please join first!", show_alert=True)


async def noop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()


async def cancel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("❌ Cancelled.")
    context.user_data.clear()
    await main_menu_callback(update, context)


def register_start_handlers(app):
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CallbackQueryHandler(main_menu_callback, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(about_callback, pattern="^about$"))
    app.add_handler(CallbackQueryHandler(check_sub_callback, pattern="^check_sub$"))
    app.add_handler(CallbackQueryHandler(noop_callback, pattern="^noop$"))
    app.add_handler(CallbackQueryHandler(cancel_callback, pattern="^cancel$"))
