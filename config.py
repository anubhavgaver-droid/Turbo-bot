import os
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
MONGO_URI = os.environ["MONGO_URI"]
# comma separated Telegram user IDs; empty = everyone
ALLOWED_USERS = {int(x) for x in os.getenv("ALLOWED_USERS", "").split(",") if x.strip()}
MODEL = os.getenv("MODEL", "whisper-large-v3")
MAX_BATCH = 10
MAX_BYTES = 20 * 1024 * 1024  # Telegram bot download limit
