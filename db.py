from pymongo import AsyncMongoClient, ReturnDocument
from config import MONGO_URI, MAX_BATCH

users = AsyncMongoClient(MONGO_URI)["transcribe_bot"]["users"]

async def get(uid):
    return await users.find_one({"_id": uid}) or {}

async def update(uid, **data):
    await users.update_one({"_id": uid}, {"$set": data}, upsert=True)

async def add_to_queue(uid, item):
    """Atomic add. Returns new count, or None if batch is off or full."""
    doc = await users.find_one_and_update(
        {"_id": uid, "batch": True, f"queue.{MAX_BATCH - 1}": {"$exists": False}},
        {"$push": {"queue": item}}, return_document=ReturnDocument.AFTER)
    return len(doc["queue"]) if doc else None

async def take_queue(uid):
    doc = await users.find_one_and_update({"_id": uid}, {"$set": {"batch": False, "queue": []}})
    return (doc or {}).get("queue", [])

async def count_done(uid):
    await users.update_one({"_id": uid}, {"$inc": {"total": 1}}, upsert=True)
