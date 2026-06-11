import logging
import httpx
import asyncio
from typing import Optional
from config.settings import settings

logger = logging.getLogger(__name__)

class TelegramAlertBot:
    def __init__(self):
        self.token = settings.TELEGRAM_BOT_TOKEN
        self.chat_id = settings.TELEGRAM_CHAT_ID
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        self.last_update_id = 0
        self.listener_task: Optional[asyncio.Task] = None
        self.kill_switch_callback = None
        self.status_callback = None

    def is_configured(self) -> bool:
        """Returns True if bot token and chat ID are configured."""
        return (
            self.token is not None 
            and self.token != "your_bot_token" 
            and self.chat_id is not None 
            and self.chat_id != "your_chat_id"
        )

    async def send_message(self, text: str) -> bool:
        """Sends a text message to the configured Telegram chat."""
        if not self.is_configured():
            logger.info(f"[Telegram Alert Mock] {text}")
            return True

        url = f"{self.base_url}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "HTML"
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, timeout=10.0)
                if response.status_code == 200:
                    return True
                logger.error(f"Telegram API returned error: {response.text}")
                return False
        except Exception as e:
            logger.error(f"Exception sending telegram message: {e}")
            return False

    def start_polling(self, kill_switch_cb, status_cb):
        """Starts a background task to poll for user command updates."""
        self.kill_switch_callback = kill_switch_cb
        self.status_callback = status_cb
        if self.is_configured():
            self.listener_task = asyncio.create_task(self._poll_updates_loop())
            logger.info("Telegram command listener polling started.")
        else:
            logger.warning("Telegram Bot credentials not configured. Listener polling disabled.")

    async def stop_polling(self):
        """Stops the telegram command listener task."""
        if self.listener_task:
            self.listener_task.cancel()
            try:
                await self.listener_task
            except asyncio.CancelledError:
                pass
            logger.info("Telegram command listener polling stopped.")

    async def _poll_updates_loop(self):
        """Polls Telegram updates API for incoming command messages."""
        while True:
            try:
                url = f"{self.base_url}/getUpdates"
                params = {"offset": self.last_update_id + 1, "timeout": 10}
                
                async with httpx.AsyncClient() as client:
                    response = await client.get(url, params=params, timeout=15.0)
                    if response.status_code == 200:
                        updates = response.json().get("result", [])
                        for update in updates:
                            self.last_update_id = update["update_id"]
                            message = update.get("message", {})
                            text = message.get("text", "").strip()
                            chat_id = str(message.get("chat", {}).get("id"))
                            
                            # Only respond to authorized chat
                            if chat_id != self.chat_id:
                                continue
                                
                            await self._handle_command(text)
            except Exception as e:
                logger.error(f"Error in Telegram polling loop: {e}")
            await asyncio.sleep(2.0)

    async def _handle_command(self, text: str):
        """Processes incoming bot slash commands."""
        command = text.split()[0].lower() if text else ""
        
        if command == "/kill":
            if self.kill_switch_callback:
                await self.kill_switch_callback(activate=True)
                await self.send_message("🚨 <b>EMERGENCY KILL SWITCH ACTIVATED!</b> All open positions squared off, pending orders cancelled, and trading halted.")
        elif command == "/resume":
            if self.kill_switch_callback:
                await self.kill_switch_callback(activate=False)
                await self.send_message("✅ <b>Trading Resumed.</b> System controls re-enabled.")
        elif command == "/status":
            if self.status_callback:
                status_text = await self.status_callback()
                await self.send_message(f"ℹ️ <b>System Status</b>:\n{status_text}")
            else:
                await self.send_message("ℹ️ Bot is active in PAPER mode.")
        elif command == "/pnl":
            if self.status_callback:
                # Can be customized to return specific P&L data
                status_text = await self.status_callback()
                await self.send_message(f"📊 <b>P&L Summary</b>:\n{status_text}")
        elif command == "/start":
            await self.send_message(
                "👋 <b>Welcome to AI Trading Bot</b>\n\n"
                "Available commands:\n"
                "- /status : Check system health and parameters\n"
                "- /pnl : Retrieve active session P&L\n"
                "- /kill : Trigger emergency square off and halt\n"
                "- /resume : Reset kill switch and resume operations"
            )
