from telegram.ext import filters
from config import ALLOWED_USERS
from . import start, settings, batch, audio

allowed = filters.User(user_id=ALLOWED_USERS) if ALLOWED_USERS else filters.ALL

def register_all(app):
    for plugin in (start, settings, batch, audio):
        plugin.register(app, allowed)
