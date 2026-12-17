import io, logging
from pathlib import Path
from telegram.ext import MessageHandler, filters
import bigfile, db
from config import MAX_BATCH, MAX_BYTES, BOT_API_BYTES
from ui import sc, delete, Progress
from transcriber import transcribe

OK = {".flac", ".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".ogg", ".wav", ".webm"}

async def process(update, context, item):
    uid, chat, msg_id = update.effective_user.id, update.effective_chat.id, item["msg_id"]
    bar = Progress(context.bot, chat)
    await bar.start()
    try:
        bar.stage("downloading your file", 5, 20)
        name = item["name"]
        if item.get("big"):
            data, name = await bigfile.fetch(msg_id, item["name"], bar)
        else:
            tg_file = await context.bot.get_file(item["file_id"])
            data = bytes(await tg_file.download_as_bytearray())
        user = await db.get(uid)
        bar.stage("listening to your story", 60, 90)
        text = await transcribe(data, name, user.get("lang"))
        if not text.strip():
            raise RuntimeError("no speech found in this audio.")
        bar.stage("sending your file", 95)
        out = io.BytesIO(text.encode("utf-8-sig"))
        await context.bot.send_document(
            chat, out, filename=f"{Path(item['name']).stem}_{msg_id}.txt",
            caption=sc("your script is ready | by @kcxry"))
        await db.count_done(uid)
        if not user.get("keep"):
            await delete(context.bot, chat, msg_id)
    except Exception as e:
        logging.exception("transcription failed")
        reason = str(e) if isinstance(e, RuntimeError) else "something went wrong, please send again."
        await context.bot.send_message(chat, sc(reason), reply_to_message_id=msg_id)
    finally:
        await bar.close()

async def on_audio(update, context):
    msg = update.message
    media = msg.voice or msg.audio or msg.video or msg.video_note or msg.document
    if (media.file_size or 0) > MAX_BYTES:
        return await msg.reply_text(sc("file is over 40 mb. please compress it."))
    big = (media.file_size or 0) > BOT_API_BYTES
    if big and msg.chat.type != "private":
        return await msg.reply_text(sc("send files over 20 mb in private chat."))
    name = getattr(media, "file_name", None) or ("video.mp4" if msg.video or msg.video_note else "voice.ogg")
    path = Path(name)
    if path.suffix.lower() in (".oga", ".opus"):
        name = path.stem + ".ogg"
    elif path.suffix.lower() not in OK:
        return await msg.reply_text(sc("unsupported format. send mp3, m4a, ogg or wav."))
    item = {"file_id": media.file_id, "name": name, "msg_id": msg.message_id, "big": big}
    uid = update.effective_user.id
    if (await db.get(uid)).get("batch"):
        n = await db.add_to_queue(uid, item)
        note = await msg.reply_text(sc(f"added {n}/{MAX_BATCH}" if n else "batch is full. send /done"))
        if n:  # remember the notice so /done can delete it
            await db.users.update_one({"_id": uid, "queue.msg_id": msg.message_id},
                                      {"$set": {"queue.$.note": note.message_id}})
        return
    await process(update, context, item)

def register(app, allowed):
    kinds = (filters.VOICE | filters.AUDIO | filters.VIDEO | filters.VIDEO_NOTE
             | filters.Document.AUDIO | filters.Document.VIDEO)
    app.add_handler(MessageHandler(kinds & allowed & filters.UpdateType.MESSAGE, on_audio))
