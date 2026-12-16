import io, logging
from pathlib import Path
from telegram.ext import MessageHandler, filters
import bigfile, db
from config import MAX_BATCH, MAX_BYTES, BOT_API_BYTES
from transcriber import transcribe

OK = {".flac", ".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".ogg", ".wav", ".webm"}

async def process(update, context, item):
    uid, chat, msg_id = update.effective_user.id, update.effective_chat.id, item["msg_id"]
    try:
        name = item["name"]
        if item.get("big"):
            data, name = await bigfile.fetch(msg_id), "audio.mp3"
        else:
            tg_file = await context.bot.get_file(item["file_id"])
            data = bytes(await tg_file.download_as_bytearray())
        user = await db.get(uid)
        text = await transcribe(data, name, user.get("lang"))
        if not text.strip():
            raise RuntimeError("ऑडियो में कोई आवाज़ नहीं मिली।")
        out = io.BytesIO(text.encode("utf-8-sig"))
        await context.bot.send_document(
            chat, out, filename=f"{Path(item['name']).stem}_{msg_id}.txt",
            reply_to_message_id=msg_id)
        await db.count_done(uid)
    except Exception as e:
        logging.exception("transcription failed")
        reason = str(e) if isinstance(e, RuntimeError) else "कुछ गड़बड़ हुई, दोबारा भेजें।"
        await context.bot.send_message(chat, reason, reply_to_message_id=msg_id)

async def on_audio(update, context):
    msg = update.message
    media = msg.voice or msg.audio or msg.video or msg.video_note or msg.document
    if (media.file_size or 0) > MAX_BYTES:
        return await msg.reply_text("फ़ाइल 40 MB से बड़ी है। कंप्रेस करके भेजें।")
    big = (media.file_size or 0) > BOT_API_BYTES
    if big and msg.chat.type != "private":
        return await msg.reply_text("20 MB से बड़ी फ़ाइल बोट को प्राइवेट चैट में भेजें।")
    name = getattr(media, "file_name", None) or ("video.mp4" if msg.video or msg.video_note else "voice.ogg")
    path = Path(name)
    if path.suffix.lower() in (".oga", ".opus"):
        name = path.stem + ".ogg"
    elif path.suffix.lower() not in OK:
        return await msg.reply_text("ये फ़ॉर्मैट नहीं चलता। mp3, m4a, ogg या wav भेजें।")
    item = {"file_id": media.file_id, "name": name, "msg_id": msg.message_id, "big": big}
    uid = update.effective_user.id
    if (await db.get(uid)).get("batch"):
        n = await db.add_to_queue(uid, item)
        return await msg.reply_text(f"जमा हुई {n}/{MAX_BATCH}" if n else "बैच भर गया है। /done भेजें")
    await msg.reply_text("सुन रहा हूँ, थोड़ा रुकिए...")
    await process(update, context, item)

def register(app, allowed):
    kinds = (filters.VOICE | filters.AUDIO | filters.VIDEO | filters.VIDEO_NOTE
             | filters.Document.AUDIO | filters.Document.VIDEO)
    app.add_handler(MessageHandler(kinds & allowed, on_audio))
