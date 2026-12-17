from access import allowed
from . import start, settings, batch, audio, admin, forward

def register_all(app):
    for plugin in (start, settings, batch, audio, admin, forward):
        plugin.register(app, allowed)
