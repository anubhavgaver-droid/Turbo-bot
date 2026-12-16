# Audio -> Script Telegram Bot

## Keys
1. BOT_TOKEN: https://t.me/BotFather  (/newbot)
2. GROQ_API_KEY (free): https://console.groq.com/keys
3. MONGO_URI (free M0): https://cloud.mongodb.com
   Database Access में user बनाएँ, Network Access में 0.0.0.0/0 जोड़ें,
   फिर Connect > Drivers से URI कॉपी करें।
4. API_ID और API_HASH: https://my.telegram.org > API development tools

## Render पर लाइव
1. इन फ़ाइलों को GitHub की private repo में डालें (render.yaml सबसे ऊपर रहे)।
2. https://dashboard.render.com > New > Blueprint > repo चुनें।
3. सारी values भरें > Deploy.
4. टेलीग्राम में /start भेजें।

## कंप्यूटर पर टेस्ट
.env.example को .env बनाकर भरें, फिर:
pip install -r requirements.txt && python bot.py
(Render पर चल रहे बोट वाले token से लोकल टेस्ट करने पर webhook हट जाएगा; बाद में Render पर redeploy करें।)
