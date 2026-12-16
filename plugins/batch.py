from telegram.ext import CommandHandler
import db
from config import MAX_BATCH
from ui import sc, delete
from .audio import process

async def say(update, context, text):
    m = await context.bot.send_message(update.effective_chat.id, sc(text))
    return m.message_id

async def batch(update, context):
    note = await say(update, context, f"batch on. send up to {MAX_BATCH} files, then /done")
    await db.update(update.effective_user.id, batch=True, queue=[],
                    notes=[note, update.message.message_id])

async def done(update, context):
    uid, chat = update.effective_user.id, update.effective_chat.id
    notes = (await db.get(uid)).get("notes", [])
    queue = await db.take_queue(uid)
    await delete(context.bot, chat, update.message.message_id, *notes,
                 *[x.get("note") for x in queue])
    if not queue:
        return await say(update, context, "no files in batch. use /batch first")
    for item in sorted(queue, key=lambda x: x["msg_id"]):
        await process(update, context, item)

async def cancel(update, context):
    await db.update(update.effective_user.id, batch=False, queue=[])
    await say(update, context, "single mode on")

def register(app, allowed):
    app.add_handler(CommandHandler("batch", batch, filters=allowed))
    app.add_handler(CommandHandler("done", done, filters=allowed))
    app.add_handler(CommandHandler(["cancel", "single"], cancel, filters=allowed))
