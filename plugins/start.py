from contextlib import suppress
from telegram import BotCommand, BotCommandScopeChat, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CommandHandler
from config import ALLOWED_USERS
from ui import sc

START = [("start", "start the bot")]
ALL = START + [("help", "how to use"), ("batch", "collect up to 10 files"), ("done", "process batch"),
               ("cancel", "single mode"), ("lang", "set language: hi, en, auto"),
               ("keep", "keep or delete your audio"), ("stats", "files done"),
               ("ping", "check bot"), ("id", "your telegram id")]
BUTTON = InlineKeyboardMarkup([[InlineKeyboardButton(sc("developer"), url="https://t.me/kcxry")]])

def menu(items):
    return [BotCommand(c, sc(d)) for c, d in items]

async def set_menus(bot):
    await bot.set_my_commands(menu(START if ALLOWED_USERS else ALL))
    for uid in ALLOWED_USERS:
        with suppress(Exception):  # fails until that user has started the bot
            await bot.set_my_commands(menu(ALL), scope=BotCommandScopeChat(uid))

async def start(update, context):
    uid = update.effective_user.id
    full = not ALLOWED_USERS or uid in ALLOWED_USERS
    if full:
        with suppress(Exception):
            await context.bot.set_my_commands(menu(ALL), scope=BotCommandScopeChat(update.effective_chat.id))
    body = ("send me audio or a voice note and get the script as a text file.\nsee /help"
            if full else "this bot is private. ask the developer for access.")
    await update.message.reply_text(
        sc(f"welcome!\n\n{body}\n\nyour id: {uid}\ncreated by @kcxry"), reply_markup=BUTTON)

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
