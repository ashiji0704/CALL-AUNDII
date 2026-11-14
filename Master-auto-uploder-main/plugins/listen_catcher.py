from pyrogram import filters, StopPropagation

from listener import Client, deliver


# Sabse pehle chalta hai (group -100). Agar koi listen() wait kar raha hai
# to normal (non-command) message usi ko jata hai aur baaki handlers nahi chalte.
@Client.on_message(filters.incoming, group=-100)
async def catch_for_listener(client, message):
    text = message.text or message.caption or ""
    if text.startswith("/"):
        return  # commands hamesha handlers tak jayein
    if deliver(message):
        raise StopPropagation
