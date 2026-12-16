from telegram.ext import CommandHandler
import db
from ui import sc

async def lang(update, context):
    code = context.args[0].lower() if context.args else ""
    if code != "auto" and not (len(code) == 2 and code.isalpha()):
        return await update.message.reply_text(sc("use: /lang hi, /lang en or /lang auto"))
    await db.update(update.effective_user.id, lang=None if code == "auto" else code)
    await update.message.reply_text(sc(f"language set: {code}"))

async def keep(update, context):
    uid = update.effective_user.id
    value = not (await db.get(uid)).get("keep", False)
    await db.update(uid, keep=value)
    await update.message.reply_text(sc("your audio will be kept" if value else "your audio will be auto deleted"))

async def stats(update, context):
    user = await db.get(update.effective_user.id)
    await update.message.reply_text(sc(f"total files: {user.get('total', 0)}"))

def register(app, allowed):
    for name, fn in (("lang", lang), ("keep", keep), ("stats", stats)):
        app.add_handler(CommandHandler(name, fn, filters=allowed))
