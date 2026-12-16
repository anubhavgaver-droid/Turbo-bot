import hashlib, logging, os
from telegram.ext import Application
from config import BOT_TOKEN
from plugins import register_all
import bigfile

logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)  # keeps the token out of logs

def main():
    app = (Application.builder().token(BOT_TOKEN).concurrent_updates(8)
           .post_init(bigfile.start).post_shutdown(bigfile.stop).build())
    register_all(app)
    url = os.getenv("RENDER_EXTERNAL_URL")
    if url:  # Render: webhook wakes the sleeping free service
        secret = hashlib.sha256(BOT_TOKEN.encode()).hexdigest()
        app.run_webhook(listen="0.0.0.0", port=int(os.getenv("PORT", 10000)),
                        url_path="hook", webhook_url=f"{url}/hook", secret_token=secret)
    else:  # local testing
        app.run_polling()

if __name__ == "__main__":
    main()
