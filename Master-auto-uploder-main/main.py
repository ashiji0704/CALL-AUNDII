import os
import asyncio
import threading

from pyrogram import filters
from pyrogram.errors import FloodWait
from pyrogram.handlers import MessageHandler

# listener pyrogram.Client me listen() jodta hai (pyromod ki jagah)
from listener import Client

from config import Config
from logger import LOGGER
from modules.retasks import recover_incomplete_batches
from modules.scheduler import start_daily_schedulers

from flask import Flask


# Flask web server (Render health check / keep-alive ping ke liye)
app = Flask(__name__)


@app.route("/")
def home():
    return "Flask App Running!"


def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, use_reloader=False)


async def debug_message(client, message):
    print(
        f"INCOMING MESSAGE: {message.text or message.caption or 'Non-text message'}",
        flush=True
    )


bot = Client(
    "Bot",
    bot_token=Config.BOT_TOKEN,
    api_id=Config.API_ID,
    api_hash=Config.API_HASH,
    sleep_threshold=30,
    plugins=dict(root="plugins"),
    workers=100
)


async def main():
    tasks = []
    bot_started = False

    try:
        # Telegram login par FloodWait aaye to crash karne ke bajay wait karke retry
        while True:
            try:
                await bot.start()
                break
            except FloodWait as e:
                wait = int(e.value) + 5
                print(f"FLOOD_WAIT on login: sleeping {wait}s", flush=True)
                await asyncio.sleep(wait)
        bot_started = True

        bot.add_handler(MessageHandler(debug_message, filters.private), group=99)

        bot_info = await bot.get_me()
        print(f"BOT STARTED: @{bot_info.username}", flush=True)

        tasks.append(asyncio.create_task(recover_incomplete_batches(bot)))
        tasks.append(asyncio.create_task(start_daily_schedulers(bot)))
        print("DAILY SCHEDULERS STARTED", flush=True)

        await asyncio.Event().wait()

    except Exception:
        LOGGER.exception("Bot runtime error")
        raise

    finally:
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if bot_started:
            await bot.stop()
        print("BOT STOPPED", flush=True)


if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        LOGGER.info("Bot stopped manually")
    except Exception:
        LOGGER.exception("Bot startup failed")
