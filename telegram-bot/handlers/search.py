from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ConversationHandler
from utils.database import db
from utils.keyboards import back_to_menu_keyboard
from utils.decorators import anti_spam, force_subscribe
from utils.cache import search_cache
from utils.logger import get_logger
import config

log = get_logger(__name__)

WAITING_SEARCH = "waiting_search"


@anti_spam
@force_subscribe
async def search_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["state"] = WAITING_SEARCH
    text = (
        "🔍 <b>Search Study Materials</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "✏️ Type the <b>name</b> of the material you're looking for:\n\n"
        "<i>Examples: Physics Notes, Organic Chemistry, WBJEE PYQ 2023...</i>\n"
        "━━━━━━━━━━━━━━━━━━━━━"
    )
    await query.edit_message_text(
        text,
        reply_markup=back_to_menu_keyboard(),
        parse_mode="HTML",
    )


@anti_spam
async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["state"] = WAITING_SEARCH
    args = context.args
    if args:
        fake_update = update
        context.user_data["search_query"] = " ".join(args)
        await _do_search(update, context, " ".join(args))
        return

    await update.message.reply_text(
        "🔍 <b>Search Study Materials</b>\n\n"
        "Send me the name of the material you're looking for:",
        parse_mode="HTML",
        reply_markup=back_to_menu_keyboard(),
    )


@anti_spam
@force_subscribe
async def handle_search_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("state") != WAITING_SEARCH:
        return
    context.user_data.pop("state", None)
    query_text = update.message.text.strip()
    await _do_search(update, context, query_text)


async def _do_search(update: Update, context: ContextTypes.DEFAULT_TYPE, query_text: str):
    if len(query_text) < 2:
        await update.message.reply_text(
            "⚠️ Search term too short. Please enter at least 2 characters.",
            parse_mode="HTML",
        )
        return

    cache_key = f"search_{query_text.lower()}"
    if cache_key in search_cache:
        results = search_cache[cache_key]
    else:
        results = await db.search_materials(query_text)
        search_cache[cache_key] = results

    if not results:
        await update.message.reply_text(
            f"🔍 <b>Search Results for:</b> <i>{query_text}</i>\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"😞 <b>No materials found!</b>\n\n"
            f"Try a different keyword or browse categories.",
            reply_markup=back_to_menu_keyboard(),
            parse_mode="HTML",
        )
        return

    icons = {"pdf": "📄", "zip": "🗜️", "photo": "🖼️", "video": "🎥", "document": "📎"}

    header = (
        f"🔍 <b>Search Results for:</b> <i>{query_text}</i>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"✅ Found <b>{len(results)}</b> material(s):\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
    )

    rows = []
    for r in results[:10]:
        icon = icons.get(r.get("file_type", "document"), "📎")
        cat = config.CATEGORIES.get(r.get("category", ""), r.get("category", ""))
        subj = config.SUBJECTS.get(r.get("subject", ""), r.get("subject", ""))
        name = r.get("name", "Unknown")
        label = f"{icon} {name[:30]}{'...' if len(name) > 30 else ''}"
        rows.append([InlineKeyboardButton(label, callback_data=f"dl:{r['id']}")])

    rows.append([InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")])
    kb = InlineKeyboardMarkup(rows)

    await update.message.reply_text(header, reply_markup=kb, parse_mode="HTML")
    log.info(f"Search '{query_text}' returned {len(results)} results for user {update.effective_user.id}")


def register_search_handlers(app):
    app.add_handler(CommandHandler("search", search_command))
    app.add_handler(CallbackQueryHandler(search_callback, pattern="^search$"))
