from telegram.ext import CommandHandler

HELP = """ऑडियो या वॉइस नोट भेजें, स्क्रिप्ट .txt में मिलेगी।

/single - एक-एक फ़ाइल (डिफ़ॉल्ट)
/batch - 10 तक फ़ाइलें जमा करें
/done - जमा फ़ाइलें प्रोसेस करें
/cancel - बैच रद्द करें
/lang hi | en | auto - भाषा चुनें
/stats - कितनी फ़ाइलें हुईं
/id - आपकी Telegram ID

सीमा: 40 MB प्रति फ़ाइल"""

async def show_help(update, context):
    await update.message.reply_text(HELP)

async def show_id(update, context):
    await update.message.reply_text(str(update.effective_user.id))

def register(app, allowed):
    app.add_handler(CommandHandler(["start", "help"], show_help, filters=allowed))
    app.add_handler(CommandHandler("id", show_id))
