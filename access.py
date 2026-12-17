from telegram.ext import filters
from config import ALLOWED_USERS as OWNERS
import db

ADDED: set[int] = set()
col = db.users.database["access"]

async def load():
    async for d in col.find():
        ADDED.add(d["_id"])

async def add(i):
    await col.update_one({"_id": i}, {"$setOnInsert": {"ok": True}}, upsert=True)
    ADDED.add(i)

async def remove(i):
    await col.delete_one({"_id": i})
    ADDED.discard(i)

def has(*ids):
    return not OWNERS or any(i in OWNERS or i in ADDED for i in ids)

class _Allowed(filters.MessageFilter):
    def filter(self, m):
        return bool(m.from_user) and has(m.from_user.id, m.chat.id)

allowed = _Allowed()
owner = filters.User(user_id=OWNERS)  # empty = nobody
