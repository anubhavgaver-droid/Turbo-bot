from telegram.ext import CommandHandler
import access
from ui import sc

async def change(update, context):
    cmd = update.message.text.split()[0][1:].split("@")[0]
    try:
        target = int(context.args[0])
    except (IndexError, ValueError):
        return await update.message.reply_text(sc(f"use: /{cmd} 123456789 (group ids start with -100)"))
    await (access.add if cmd == "add" else access.remove)(target)
    note = "added" if cmd == "add" else "removed"
    if target in access.OWNERS:
        note = "that id is an owner in ALLOWED_USERS"
    await update.message.reply_text(sc(f"{note}: {target}"))

async def users(update, context):
    rows = [f"{i} (owner)" for i in access.OWNERS] + [str(i) for i in access.ADDED - access.OWNERS]
    await update.message.reply_text(sc("allowed ids:\n" + "\n".join(rows)))

def register(app, allowed):
    app.add_handler(CommandHandler(["add", "remove"], change, filters=access.owner))
    app.add_handler(CommandHandler("users", users, filters=access.owner))
