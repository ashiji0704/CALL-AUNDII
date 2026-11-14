
import os
import asyncio
import threading

from pyrogram import filters
from pyrogram.handlers import MessageHandler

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


# Debug handler: Print every incoming private message
async def debug_message(client, message):
    print(
        f"INCOMING MESSAGE: {message.text or message.caption or 'Non-text message'}",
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

        print("DEBUG HANDLER REGISTERING...", flush=True)

        # Register debug handler
        bot.add_handler(
            MessageHandler(
                debug_message,
                filters.private
            ),
            group=99
        )

        print("DEBUG HANDLER REGISTERED!", flush=True)

        bot_info = await bot.get_me()

        print(
            f"BOT STARTED: @{bot_info.username}",
            flush=True
        )

        LOGGER.info(
            f"<--- @{bot_info.username} Started --->"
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

        LOGGER.info("Daily update schedulers started")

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

        LOGGER.info("<--- Bot Stopped --->")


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
