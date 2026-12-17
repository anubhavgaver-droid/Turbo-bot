import asyncio, io, logging, re
from pathlib import Path
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import RetryAfter, TelegramError
from telegram.ext import CommandHandler, CallbackQueryHandler
import bigfile, db
from config import MAX_BYTES, BOT_API_BYTES
from transcriber import transcribe
from ui import sc, delete, Progress

LINK = re.compile(r"t\.me/(c/)?(\w+)/(?:\d+/)?(\d+)")
MAX = 500
RUNNING: dict[int, bool] = {}
GUIDE = """channel audio to script

1. add this bot as admin in the source channel
2. add it as admin in the target channel (with post permission)
3. send /setchat @channelname or /setchat -100xxxxxxxxxx
4. send /cbatch first_link last_link
5. use /stop to cancel

you must be an admin of the target. only scripts are posted, not audio. protected content is skipped."""
BUTTON = InlineKeyboardMarkup([[InlineKeyboardButton(sc("channel guide"), callback_data="guide")]])

def parse(link):
    m = LINK.search(link)
    if not m:
        raise ValueError
    private, chat, msg = m.groups()
    return (int(f"-100{chat}") if private else f"@{chat}"), int(msg)

async def is_member(bot, chat, uid, admin=False):
    status = (await bot.get_chat_member(chat, uid)).status
    return status in ("creator", "administrator") or (not admin and status == "member")

async def guide(update, context):
    if update.callback_query:
        await update.callback_query.answer()
    await update.effective_message.reply_text(sc(GUIDE))

async def setchat(update, context):
    try:
        raw = context.args[0]
        chat = await context.bot.get_chat(int(raw) if raw.lstrip("-").isdigit() else raw)
        ok = (await is_member(context.bot, chat.id, update.effective_user.id, True)
              and await is_member(context.bot, chat.id, context.bot.id, True))
    except (IndexError, TelegramError):
        ok = False
    if not ok:
        return await update.message.reply_text(sc("failed. you and the bot must both be admins there."), reply_markup=BUTTON)
    await db.update(update.effective_user.id, target=chat.id)
    await update.message.reply_text(sc("target saved: ") + chat.title)

async def cbatch(update, context):
    uid, say = update.effective_user.id, update.message.reply_text
    target = (await db.get(uid)).get("target")
    try:
        (src, a), (src2, b) = map(parse, context.args)
        assert src == src2 and 0 <= b - a < MAX
    except (ValueError, AssertionError):
        return await say(sc(f"use: /cbatch first_link last_link (same channel, max {MAX})"), reply_markup=BUTTON)
    if not target:
        return await say(sc("first set target with /setchat"), reply_markup=BUTTON)
    if uid in RUNNING:
        return await say(sc("a job is already running. /stop to cancel"))
    try:
        allowed = await is_member(context.bot, target, uid, True)
        if isinstance(src, int):
            allowed = allowed and await is_member(context.bot, src, uid)
    except TelegramError:
        allowed = False
    if not allowed:
        return await say(sc("cannot verify access. add the bot as admin in both channels."), reply_markup=BUTTON)
    RUNNING[uid] = True
    context.application.create_task(copy(context.bot, update.effective_chat.id, uid, src, target, a, b))

class Quiet:
    def stage(self, *args):
        pass

async def flood(call):
    """Run a Telegram call, waiting out rate limits."""
    for _ in range(5):
        try:
            return await call()
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
    return await call()

async def script(bot, uid, target, src, msg_id):
    """Forward to the requester's chat to read the file, then remove that copy."""
    msg = await flood(lambda: bot.forward_message(uid, src, msg_id, disable_notification=True))
    try:
        media = msg.voice or msg.audio or msg.video
        if not media or (media.file_size or 0) > MAX_BYTES:
            return False
        name = getattr(media, "file_name", None) or ("video.mp4" if msg.video else "voice.ogg")
        name = name.replace(".oga", ".ogg").replace(".opus", ".ogg")
        if (media.file_size or 0) > BOT_API_BYTES:
            data, send_name = await bigfile.fetch(msg.message_id, name, Quiet())
        else:
            file = await bot.get_file(media.file_id)
            data, send_name = bytes(await file.download_as_bytearray()), name
    finally:
        await delete(bot, uid, msg.message_id)
    for attempt in range(7):
        try:
            text = await transcribe(data, send_name, None)
            break
        except RuntimeError as e:  # free hourly limit: wait and retry
            if "limit" not in str(e) or attempt == 6:
                raise
            await asyncio.sleep(600)
    if not text.strip():
        return False
    await flood(lambda: bot.send_document(target, text.encode("utf-8-sig"),
                                          filename=f"{Path(name).stem}_{msg_id}.txt"))
    return True

async def copy(bot, chat, uid, src, target, a, b):
    bar, done, skipped, total = Progress(bot, chat), 0, 0, b - a + 1
    errors, reason = 0, ""
    try:
        await bar.start()
        for n, msg_id in enumerate(range(a, b + 1), 1):
            if not RUNNING[uid]:
                break
            bar.stage(f"listening {n}/{total}", (n - 1) * 100 // total)
            try:
                if await script(bot, uid, target, src, msg_id):
                    done += 1
                else:
                    skipped += 1
                errors = 0
            except Exception as e:
                logging.exception("channel item %s failed", msg_id)
                skipped += 1
                if "not found" not in str(e).lower():  # deleted posts are normal
                    errors, reason = errors + 1, str(e)[:200]
                if errors == 5:  # same trouble repeatedly: stop and say why
                    break
            await asyncio.sleep(3)
    finally:
        RUNNING.pop(uid, None)
        await bar.close()
        note = sc(f"finished. scripts: {done}, skipped: {skipped}")
        if errors == 5:
            note += sc("\nstopped after 5 errors in a row: ") + reason
        await bot.send_message(chat, note)

async def stop(update, context):
    if update.effective_user.id in RUNNING:
        RUNNING[update.effective_user.id] = False
    await update.message.reply_text(sc("stopping"))

def register(app, allowed):
    for name, fn in (("guide", guide), ("setchat", setchat), ("cbatch", cbatch), ("stop", stop)):
        app.add_handler(CommandHandler(name, fn, filters=allowed))
    app.add_handler(CallbackQueryHandler(guide, pattern="^guide$"))
