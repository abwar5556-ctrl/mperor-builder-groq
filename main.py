
import os
import io
import re
import json
import zipfile
import logging
import httpx

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ==============================
# EMPEROR BUILDER 👑
# Powered by Groq AI
# ==============================

BOT_TOKEN = os.getenv("8777684535:AAHXJlvUplJjPrTdt9jc-8gmQWs9PFPlfMQ")
GROQ_API_KEY = os.getenv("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")

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("EMPEROR")


def main_keyboard():
    buttons = [
        [InlineKeyboardButton("🤖 إنشاء مشروع بالذكاء الاصطناعي", callback_data="ai")],
        [InlineKeyboardButton("⚙️ القوالب الجاهزة", callback_data="templates")],
        [InlineKeyboardButton("💻 لغات البرمجة", callback_data="languages")],
        [InlineKeyboardButton("👑 عن البوت", callback_data="about")],
    ]
    return InlineKeyboardMarkup(buttons)


def templates_keyboard():
    buttons = [
        [InlineKeyboardButton("🐍 Python", callback_data="python")],
        [InlineKeyboardButton("🌐 HTML / CSS / JS", callback_data="html")],
        [InlineKeyboardButton("☕ Java", callback_data="java")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="home")],
    ]
    return InlineKeyboardMarkup(buttons)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await update.message.reply_text(
        "👑 أهلاً بك في EMPEROR BUILDER\n\n"
        "🚀 مصنع المشاريع البرمجية الذكي\n"
        "اختر طريقة إنشاء مشروعك:",
        reply_markup=main_keyboard()
    )


async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data == "ai":
        context.user_data["mode"] = "ai"
        await query.edit_message_text(
            "🤖 وضع Groq AI\n\n"
            "اكتب وصف المشروع الذي تريد بناءه.\n\n"
            "مثال: أنشئ متجر ملابس باستخدام HTML."
        )

    elif data == "templates":
        await query.edit_message_text(
            "⚙️ اختر لغة المشروع:",
            reply_markup=templates_keyboard()
        )

    elif data in ("python", "html", "java"):
        context.user_data["mode"] = "template"
        context.user_data["language"] = data

        await query.edit_message_text(
            f"✅ اخترت {data.upper()}\n\n"
            "اكتب اسم ووصف المشروع."
        )

    elif data == "languages":
        await query.edit_message_text(
            "💻 اللغات المدعومة:\n\n"
            "🐍 Python\n"
            "🌐 HTML / CSS / JavaScript\n"
            "☕ Java",
            reply_markup=main_keyboard()
        )

    elif data == "about":
        await query.edit_message_text(
            "👑 EMPEROR BUILDER\n"
            "AI Project Generator\n\n"
            "Powered by Python + Groq AI",
            reply_markup=main_keyboard()
        )

    elif data == "home":
        context.user_data.clear()
        await query.edit_message_text(
            "👑 القائمة الرئيسية:",
            reply_markup=main_keyboard()
        )


async def ask_groq(description, language):
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY غير مضبوط.")

    prompt = f"""
You are EMPEROR BUILDER, a professional software engineer.

Create a complete project using {language}.

User request:
{description}

Return ONLY valid JSON in this exact format:
{{
  "files": [
    {{
      "name": "main.py",
      "content": "source code here"
    }}
  ]
}}

Rules:
- Generate complete project files.
- Use relative file paths only.
- Never use absolute paths.
- Do not include markdown code fences.
- Do not include API keys or secrets.
- Include a README when useful.
"""

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You generate safe and complete software projects."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"}
    }

    async with httpx.AsyncClient(timeout=180) as client:
        response = await client.post(
            GROQ_URL,
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        result = response.json()

    content = result["choices"][0]["message"]["content"]
    return json.loads(content)


def make_zip(project):
    files = project.get("files", [])

    if not isinstance(files, list) or not files or len(files) > 40:
        raise ValueError("قائمة الملفات غير صالحة.")

    memory = io.BytesIO()

    with zipfile.ZipFile(memory, "w", zipfile.ZIP_DEFLATED) as archive:
        for item in files:
            name = item.get("name", "")
            content = item.get("content", "")

            if not isinstance(name, str) or not isinstance(content, str):
                continue

            parts = name.split("/")

            if (
                not name
                or name.startswith("/")
                or "\\" in name
                or any(part in ("", ".", "..") for part in parts)
            ):
                continue

            archive.writestr(name, content)

    memory.seek(0)
    return memory


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mode = context.user_data.get("mode")

    if not mode:
        await update.message.reply_text(
            "اختار خدمة من القائمة أولاً.",
            reply_markup=main_keyboard()
        )
        return

    description = update.message.text.strip()

    if not description or len(description) > 2500:
        await update.message.reply_text("الوصف يجب أن يكون أقل من 2500 حرف.")
        return

    if mode == "ai":
        language = "Python, HTML, CSS and JavaScript"
    else:
        language = context.user_data.get("language", "python")

    status = await update.message.reply_text(
        "⏳ Groq AI بيجهز مشروعك...\n👑 انتظر قليلًا"
    )

    try:
        project = await ask_groq(description, language)
        zip_file = make_zip(project)

        await update.message.reply_document(
            document=zip_file,
            filename="EMPEROR_PROJECT.zip",
            caption="✅ تم تجهيز مشروعك!\n👑 EMPEROR BUILDER"
        )

        context.user_data.clear()

    except Exception:
        logger.exception("Project generation error")
        await update.message.reply_text(
            "❌ حصل خطأ أثناء الإنشاء.\n"
            "راجع إعدادات Groq API أو حاول مرة أخرى."
        )

    finally:
        try:
            await status.delete()
        except Exception:
            pass


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👑 EMPEROR BUILDER\n\n"
        "/start - القائمة الرئيسية\n"
        "/help - المساعدة"
    )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN غير موجود.")

    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY غير موجود.")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(menu_handler))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text)
    )

    logger.info("EMPEROR BUILDER is starting...")
    app.run_polling()


if __name__ == "__main__":
    main()
