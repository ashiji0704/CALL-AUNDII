import os
import threading

from flask import Flask
from pyrogram import Client, filters

# --- keep-alive web server (Render ke liye) ---
web = Flask(__name__)


@web.route("/")
def home():
    return "minimal test bot running"


threading.Thread(
    target=lambda: web.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8080)),
        use_reloader=False,
    ),
    daemon=True,
).start()

# --- plain pyrofork client: no pyromod, no plugins ---
bot = Client(
    "minimal",
    api_id=int(os.environ["API_ID"]),
    api_hash=os.environ["API_HASH"],
    bot_token=os.environ["BOT_TOKEN"],
    in_memory=True,
)


@bot.on_raw_update(group=-1)
async def raw(client, update, users, chats):
    print(f"MIN RAW UPDATE: {type(update).__name__}", flush=True)


@bot.on_message()
async def any_message(client, message):
    print(f"MIN MESSAGE: {message.text}", flush=True)
    await message.reply_text("Minimal bot alive ✅ (pyromod ke bina)")


print("MINIMAL BOT STARTING", flush=True)
bot.run()
