
from pyrogram import filters
from pyromod import Client


@Client.on_message(filters.command("ping"))
async def ping_test(client, message):
    print("PING MESSAGE RECEIVED")
    await message.reply_text("Pong! Bot is working ✅")


@Client.on_message(filters.command("start"))
async def start_test(client, message):
    print("START MESSAGE RECEIVED")
    await message.reply_text("Bot is receiving messages successfully! ✅")
