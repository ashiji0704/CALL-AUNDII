
import os
import asyncio
import threading

from pyrogram import filters
from pyrogram.handlers import MessageHandler, RawUpdateHandler

# IMPORTANT: Import Pyromod Client before other Pyrogram-related modules
from pyromod import Client

from config import Config
from logger import LOGGER
from modules.retasks import recover_incomplete_batches
from modules.scheduler import start_daily_schedulers

from flask import Flask


# Flask web server
app = Flask(__name__)


@app.route("/")
def home():
    return "Flask App Running!"


def run_flask():
    port = int(os.environ.get("PORT", 8080))

    app.run(
        host="0.0.0.0",
        port=port,
        use_reloader=False
    )


# Debug normal incoming messages
async def debug_message(client, message):
    print(
        f"INCOMING MESSAGE: {message.text or message.caption or 'Non-text message'}",
        flush=True
    )


# Debug raw Telegram updates
async def debug_raw_update(client, update, users, chats):
    print(
        f"RAW UPDATE RECEIVED: {type(update).__name__}",
        flush=True
    )


# Telegram Bot Client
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
        # Start Telegram bot
        await bot.start()
        bot_started = True

        print("BOT CONNECTION STARTED", flush=True)

        # Register raw update handler
        bot.add_handler(
            RawUpdateHandler(debug_raw_update),
            group=-1
        )

        print("RAW UPDATE HANDLER REGISTERED", flush=True)

        # Register normal private message handler
        bot.add_handler(
            MessageHandler(
                debug_message,
                filters.private
            ),
            group=99
        )

        print("MESSAGE DEBUG HANDLER REGISTERED", flush=True)

        bot_info = await bot.get_me()

        print(
            f"BOT STARTED: @{bot_info.username}",
            flush=True
        )

        # Recover incomplete batches
        recovery_task = asyncio.create_task(
            recover_incomplete_batches(bot)
        )
        tasks.append(recovery_task)

        # Start daily schedulers
        scheduler_task = asyncio.create_task(
            start_daily_schedulers(bot)
        )
        tasks.append(scheduler_task)

        print("DAILY SCHEDULERS STARTED", flush=True)

        # Keep bot running
        await asyncio.Event().wait()

    except Exception:
        LOGGER.exception("Bot runtime error")
        raise

    finally:
        # Cancel background tasks
        for task in tasks:
            task.cancel()

        if tasks:
            await asyncio.gather(
                *tasks,
                return_exceptions=True
            )

        # Stop bot safely
        if bot_started:
            await bot.stop()

        print("BOT STOPPED", flush=True)


if __name__ == "__main__":

    # Start Flask in background
    threading.Thread(
        target=run_flask,
        daemon=True
    ).start()

    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        LOGGER.info("Bot stopped manually")

    except Exception:
        LOGGER.exception("Bot startup failed")
