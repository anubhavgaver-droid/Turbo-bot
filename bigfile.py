"""MTProto download (Bot API stops at 20 MB) + ffmpeg compression."""
import asyncio, os, subprocess, tempfile
import imageio_ffmpeg
from telethon import TelegramClient, types
from telethon.sessions import MemorySession
from config import API_ID, API_HASH, BOT_TOKEN

client = None

async def start(app):
    global client
    client = TelegramClient(MemorySession(), API_ID, API_HASH, receive_updates=False)
    await client.start(bot_token=BOT_TOKEN)

async def stop(app):
    if client:
        await client.disconnect()

async def channel_message(src, msg_id):
    """src: '@name' or -100... id. The bot must be admin of a private channel."""
    peer = src if isinstance(src, str) else types.InputPeerChannel(int(str(src)[4:]), 0)
    return await client.get_messages(peer, ids=msg_id)

async def fetch(msg_id: int, name: str, bar):
    """Download a private-chat file; compress only if Groq cannot take it (25 MB)."""
    msg = await client.get_messages(None, ids=msg_id)
    if not msg or not msg.file:
        raise RuntimeError("file not found, please send again.")
    return await load(msg, name, bar)

async def load(msg, name, bar):
    with tempfile.TemporaryDirectory() as tmp:
        def progress(got, total):
            bar.stage("downloading your file", 5 + got * 45 // total)

        src = await msg.download_media(file=os.path.join(tmp, "input"), progress_callback=progress)
        if os.path.getsize(src) <= 24 * 1024 * 1024:
            with open(src, "rb") as f:
                return f.read(), name
        bar.stage("compressing audio", 50, 60)
        out = os.path.join(tmp, "out.mp3")
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", src, "-vn",
               "-ac", "1", "-ar", "16000", "-b:a", "32k", "-compression_level", "9", out]
        done = await asyncio.to_thread(subprocess.run, cmd, capture_output=True)
        if done.returncode:
            raise RuntimeError("could not convert this audio.")
        if os.path.getsize(out) > 25 * 1024 * 1024:
            raise RuntimeError("audio is too long, send it in parts.")
        with open(out, "rb") as f:
            return f.read(), "audio.mp3"
