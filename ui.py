import asyncio, re
from contextlib import suppress

CAPS = str.maketrans("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ")

def sc(text: str) -> str:
    """Small caps, leaving /commands and @usernames clickable."""
    return "".join(p if p.startswith(("/", "@", "http")) else p.lower().translate(CAPS)
                   for p in re.split(r"(https?://\S+|[/@]\w+)", text))

async def delete(bot, chat, *ids):
    for i in ids:
        if i:
            with suppress(Exception):
                await bot.delete_message(chat, i)

class Progress:
    def __init__(self, bot, chat):
        self.bot, self.chat, self.pct, self.label = bot, chat, 0, "starting"
        self.cap = 0

    async def start(self):
        self.msg = await self.bot.send_message(self.chat, self.text())
        self.task = asyncio.create_task(self.animate())

    def text(self):
        n = self.pct // 10
        return f"{sc(self.label)}\n{'▰' * n}{'▱' * (10 - n)} {self.pct}%"

    def stage(self, label, pct, cap=None):
        """cap: how far the bar may creep while this stage has no real progress."""
        self.label, self.pct, self.cap = label, max(pct, self.pct), cap or pct

    async def animate(self):
        last = ""
        while True:
            await asyncio.sleep(2)
            if self.pct < self.cap:  # estimate
                self.pct += max(1, (self.cap - self.pct) // 8)
            if self.text() != last:
                last = self.text()
                with suppress(Exception):
                    await self.msg.edit_text(last)

    async def close(self):
        self.task.cancel()
        await delete(self.bot, self.chat, self.msg.message_id)
