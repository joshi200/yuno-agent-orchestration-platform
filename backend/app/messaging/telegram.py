import asyncio
import httpx
from app.core.config import settings

class TelegramBridge:
    def __init__(self, run_callback):
        self.run_callback = run_callback
        self.offset = 0
        self.running = False

    async def send_message(self, chat_id: int, text: str):
        if not settings.telegram_bot_token:
            return
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
        async with httpx.AsyncClient(timeout=30) as client:
            await client.post(url, json={"chat_id": chat_id, "text": text[:3900]})

    async def poll(self):
        if not settings.telegram_bot_token or not settings.telegram_polling:
            return
        self.running = True
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/getUpdates"
        async with httpx.AsyncClient(timeout=60) as client:
            while self.running:
                try:
                    res = await client.get(url, params={"offset": self.offset + 1, "timeout": 20})
                    for upd in res.json().get("result", []):
                        self.offset = upd["update_id"]
                        msg = upd.get("message", {})
                        text = msg.get("text")
                        chat_id = msg.get("chat", {}).get("id")
                        if text and chat_id:
                            await self.send_message(chat_id, "Received. Running multi-agent workflow...")
                            result = await self.run_callback(text)
                            await self.send_message(chat_id, result)
                except Exception:
                    await asyncio.sleep(5)
