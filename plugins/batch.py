from telegram.ext import CommandHandler
import db
from config import MAX_BATCH
from .audio import process

async def batch(update, context):
    await db.update(update.effective_user.id, batch=True, queue=[])
    await update.message.reply_text(f"बैच चालू। {MAX_BATCH} तक फ़ाइलें भेजें, फिर /done")

async def done(update, context):
    queue = await db.take_queue(update.effective_user.id)
    if not queue:
        return await update.message.reply_text("कोई फ़ाइल जमा नहीं है। पहले /batch")
    queue.sort(key=lambda x: x["msg_id"])
    for i, item in enumerate(queue, 1):
        await update.message.reply_text(f"प्रोसेस हो रही है {i}/{len(queue)}")
        await process(update, context, item)
    await update.message.reply_text("बैच पूरा हुआ।")

async def cancel(update, context):
    await db.update(update.effective_user.id, batch=False, queue=[])
    await update.message.reply_text("बैच बंद। अब सिंगल मोड।")

def register(app, allowed):
    app.add_handler(CommandHandler("batch", batch, filters=allowed))
    app.add_handler(CommandHandler("done", done, filters=allowed))
    app.add_handler(CommandHandler(["cancel", "single"], cancel, filters=allowed))
