import asyncio, re
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import RetryAfter, TelegramError
from telegram.ext import CommandHandler, CallbackQueryHandler
import db
from ui import sc, Progress

LINK = re.compile(r"t\.me/(c/)?(\w+)/(?:\d+/)?(\d+)")
MAX = 500
RUNNING: dict[int, bool] = {}
GUIDE = """channel to channel copy

1. add this bot as admin in the source channel
2. add it as admin in the target channel (with post permission)
3. send /setchat @channelname or /setchat -100xxxxxxxxxx
4. send /cbatch first_link last_link
5. use /stop to cancel

you must be an admin of the target. protected content cannot be copied."""
BUTTON = InlineKeyboardMarkup([[InlineKeyboardButton(sc("channel copy guide"), callback_data="guide")]])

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
        return await say(sc("a copy is already running. /stop to cancel"))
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

async def copy(bot, chat, uid, src, target, a, b):
    bar, done, skipped, total = Progress(bot, chat), 0, 0, b - a + 1
    try:
        await bar.start()
        for n, msg_id in enumerate(range(a, b + 1), 1):
            if not RUNNING[uid]:
                break
            for _ in range(3):
                try:
                    await bot.copy_message(target, src, msg_id)
                    done += 1
                    break
                except RetryAfter as e:
                    await asyncio.sleep(e.retry_after + 1)
                except TelegramError:
                    skipped += 1
                    break
            else:
                skipped += 1
            bar.stage(f"copying {n}/{total}", n * 100 // total)
            await asyncio.sleep(3)  # Telegram allows about 20 posts a minute
    finally:
        RUNNING.pop(uid, None)
        await bar.close()
        await bot.send_message(chat, sc(f"finished. copied: {done}, skipped: {skipped}"))

async def stop(update, context):
    if update.effective_user.id in RUNNING:
        RUNNING[update.effective_user.id] = False
    await update.message.reply_text(sc("stopping"))

def register(app, allowed):
    for name, fn in (("guide", guide), ("setchat", setchat), ("cbatch", cbatch), ("stop", stop)):
        app.add_handler(CommandHandler(name, fn, filters=allowed))
    app.add_handler(CallbackQueryHandler(guide, pattern="^guide$"))
