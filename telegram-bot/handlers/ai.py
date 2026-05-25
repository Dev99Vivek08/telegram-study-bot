from telegram import Update
from telegram.ext import ContextTypes, CommandHandler, MessageHandler, filters
from utils.decorators import anti_spam, force_subscribe
from utils.keyboards import back_to_menu_keyboard
from utils.logger import get_logger
import config

log = get_logger(__name__)


@anti_spam
@force_subscribe
async def ai_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not config.AI_ENABLED:
        await update.message.reply_text(
            "🤖 <b>AI Assistant</b>\n\n"
            "━━━━━━━━━━━━━━━━━━━━━\n"
            "⚠️ AI features are not enabled yet.\n\n"
            "Ask your admin to set <code>AI_ENABLED=true</code> and "
            "configure <code>OPENAI_API_KEY</code> in the environment.\n"
            "━━━━━━━━━━━━━━━━━━━━━",
            reply_markup=back_to_menu_keyboard(),
            parse_mode="HTML",
        )
        return

    args = context.args
    if not args:
        await update.message.reply_text(
            "🤖 <b>AI Study Assistant</b>\n\n"
            "Usage: <code>/ai [your question]</code>\n\n"
            "Example: <code>/ai Explain Newton's Second Law</code>",
            parse_mode="HTML",
        )
        return

    question = " ".join(args)
    thinking_msg = await update.message.reply_text("🤖 <b>Thinking...</b>", parse_mode="HTML")

    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=config.OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a helpful study assistant for Indian students. "
                        "Answer clearly and concisely. Use examples where helpful. "
                        "Focus on topics like Physics, Chemistry, Mathematics, Biology, and English "
                        "for Class 11, Class 12, WBJEE, and CUET exams."
                    ),
                },
                {"role": "user", "content": question},
            ],
            max_tokens=1000,
            temperature=0.7,
        )
        answer = response.choices[0].message.content
        await thinking_msg.edit_text(
            f"🤖 <b>AI Answer</b>\n\n"
            f"❓ <i>{question}</i>\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"{answer}\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"<i>Powered by GPT · {config.BOT_NAME}</i>",
            parse_mode="HTML",
            reply_markup=back_to_menu_keyboard(),
        )
    except Exception as e:
        log.error(f"AI error: {e}")
        await thinking_msg.edit_text(
            "❌ <b>AI request failed.</b>\n\nPlease try again later.",
            parse_mode="HTML",
        )


def register_ai_handlers(app):
    app.add_handler(CommandHandler("ai", ai_command))
    app.add_handler(CommandHandler("ask", ai_command))
