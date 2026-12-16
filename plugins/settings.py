from telegram.ext import CommandHandler
import db

async def lang(update, context):
    code = context.args[0].lower() if context.args else ""
    if code != "auto" and not (len(code) == 2 and code.isalpha()):
        return await update.message.reply_text("ऐसे लिखें: /lang hi  या  /lang en  या  /lang auto")
    await db.update(update.effective_user.id, lang=None if code == "auto" else code)
    await update.message.reply_text(f"भाषा सेट: {code}")

async def stats(update, context):
    user = await db.get(update.effective_user.id)
    await update.message.reply_text(f"कुल फ़ाइलें: {user.get('total', 0)}")

def register(app, allowed):
    app.add_handler(CommandHandler("lang", lang, filters=allowed))
    app.add_handler(CommandHandler("stats", stats, filters=allowed))
