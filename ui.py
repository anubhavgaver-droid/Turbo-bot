import asyncio, re
from contextlib import suppress

CAPS = str.maketrans("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ")

def sc(text: str) -> str:
    """Small caps, leaving /commands and @usernames clickable."""
    return "".join(p if p.startswith(("/", "@")) else p.lower().translate(CAPS)
                   for p in re.split(r"([/@]\w+)", text))

async def delete(bot, chat, *ids):
    for i in ids:
        if i:
            with suppress(Exception):
                await bot.delete_message(chat, i)

class Progress:
    def __init__(self, bot, chat):
        self.bot, self.chat, self.pct, self.label = bot, chat, 0, "starting"

    async def start(self):
        self.msg = await self.bot.send_message(self.chat, self.text())
        self.task = asyncio.create_task(self.animate())

    def text(self):
        n = self.pct // 10
        return f"{sc(self.label)}\n{'▰' * n}{'▱' * (10 - n)} {self.pct}%"

    def stage(self, label, pct):
        self.label, self.pct = label, max(pct, self.pct)

    async def animate(self):
        last = ""
        while True:
            await asyncio.sleep(2)
            if 30 <= self.pct < 90:  # Groq reports no progress, so this is an estimate
                self.pct += 5
            if self.text() != last:
                last = self.text()
                with suppress(Exception):
                    await self.msg.edit_text(last)

    async def close(self):
        self.task.cancel()
        await delete(self.bot, self.chat, self.msg.message_id)
