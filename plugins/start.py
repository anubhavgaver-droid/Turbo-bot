from contextlib import suppress
from telegram import BotCommand, BotCommandScopeChat, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CommandHandler
from config import ALLOWED_USERS
import access
from .forward import BUTTON as GUIDE
from ui import sc

START = [("start", "start the bot")]
ALL = START + [("help", "how to use"), ("batch", "collect up to 10 files"), ("done", "process batch"),
               ("cancel", "single mode"), ("lang", "set language: hi, en, auto"),
               ("keep", "keep or delete your audio"), ("stats", "files done"),
               ("ping", "check bot"), ("id", "your telegram id"), ("guide", "channel guide"),
               ("setchat", "set target channel"), ("cbatch", "channel audio to scripts"), ("stop", "stop channel job")]
OWNER = ALL + [("add", "allow a user or group"), ("remove", "remove access"), ("users", "allowed list")]
BUTTON = InlineKeyboardMarkup([[InlineKeyboardButton(sc("developer"), url="https://t.me/kcxry")]])

def menu(items):
    return [BotCommand(c, sc(d)) for c, d in items]

async def set_menus(bot):
    await bot.set_my_commands(menu(START if ALLOWED_USERS else ALL))
    for uid in ALLOWED_USERS:
        with suppress(Exception):  # fails until that user has started the bot
            await bot.set_my_commands(menu(OWNER), scope=BotCommandScopeChat(uid))

async def start(update, context):
    uid = update.effective_user.id
    full = access.has(uid, update.effective_chat.id)
    if full:
        with suppress(Exception):
            await context.bot.set_my_commands(menu(OWNER if uid in ALLOWED_USERS else ALL), scope=BotCommandScopeChat(update.effective_chat.id))
    body = ("send me audio or a voice note and get the script as a text file.\nsee /help"
            if full else "this bot is private. ask the developer for access.")
    await update.message.reply_text(
        sc(f"welcome!\n\n{body}\n\nyour id: {uid}\ncreated by @kcxry"), reply_markup=InlineKeyboardMarkup(BUTTON.inline_keyboard + (GUIDE.inline_keyboard if full else ())))

async def show_help(update, context):
    lines = "\n".join(f"/{c} - {d}" for c, d in ALL[1:])
    await update.message.reply_text(sc(f"max file size: 40 mb\n\n{lines}"))

async def ping(update, context):
    await update.message.reply_text(sc("bot is online"))

async def show_id(update, context):
    await update.message.reply_text(str(update.effective_user.id))

def register(app, allowed):
    app.add_handler(CommandHandler("start", start))
    for name, fn in (("help", show_help), ("ping", ping), ("id", show_id)):
        app.add_handler(CommandHandler(name, fn, filters=allowed))
