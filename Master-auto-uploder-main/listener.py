"""
Pyromod ka chhota replacement: sirf `bot.listen(chat_id=..., timeout=...)`.
Import karne par pyrogram.Client me `listen` method judta hai.
"""
import asyncio

from pyrogram import Client

_waiters = {}  # chat_id -> [future, ...]


async def _listen(self, chat_id, timeout=None, **kwargs):
    """Us chat ka agla (non-command) message wait karo. Timeout par asyncio.TimeoutError."""
    chat_id = int(chat_id)
    fut = asyncio.get_running_loop().create_future()
    _waiters.setdefault(chat_id, []).append(fut)
    try:
        return await asyncio.wait_for(fut, timeout)
    finally:
        lst = _waiters.get(chat_id, [])
        if fut in lst:
            lst.remove(fut)
        if not lst:
            _waiters.pop(chat_id, None)


def deliver(message):
    """True agar message kisi listener ko de diya gaya."""
    for fut in _waiters.get(message.chat.id, []):
        if not fut.done():
            fut.set_result(message)
            return True
    return False


Client.listen = _listen

__all__ = ["Client", "deliver"]
