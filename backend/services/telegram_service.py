import os
import json
import logging
import httpx
from typing import Dict, Any, Optional
from backend.config.main import settings

logger = logging.getLogger("telegram_service")

class TelegramService:
    @staticmethod
    def get_token() -> str:
        return os.getenv("TELEGRAM_BOT_TOKEN", getattr(settings, "TELEGRAM_BOT_TOKEN", ""))

    @staticmethod
    async def send_message(chat_id: str | int, text: str, parse_mode: str = "HTML") -> Dict[str, Any]:
        """
        Sends a beautifully formatted HTML message to a Telegram chat.
        """
        token = TelegramService.get_token()
        if not token:
            logger.info(f"[SIMULATED TELEGRAM OUTGOING] Chat ID: {chat_id} | Message: {text}")
            return {"ok": True, "simulated": True, "chat_id": chat_id, "text": text}

        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": text,
            "disable_web_page_preview": True
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(url, json=payload)
                data = res.json()
                if not data.get("ok"):
                    # Retry without parse_mode if HTML parsing fails due to unescaped tags
                    payload.pop("parse_mode", None)
                    res = await client.post(url, json=payload)
                    data = res.json()
                return data
        except Exception as e:
            logger.error(f"Telegram API Send Error: {e}")
            return {"ok": False, "error": str(e)}

    @staticmethod
    async def send_document(chat_id: str | int, filename: str, content_bytes: bytes, caption: str = "") -> Dict[str, Any]:
        """
        Sends a document (.csv file export) to a Telegram chat.
        """
        token = TelegramService.get_token()
        if not token:
            logger.info(f"[SIMULATED TELEGRAM FILE OUTGOING] Chat ID: {chat_id} | File: {filename}")
            return {"ok": True, "simulated": True}

        url = f"https://api.telegram.org/bot{token}/sendDocument"
        files = {"document": (filename, content_bytes, "text/csv")}
        data = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                res = await client.post(url, data=data, files=files)
                return res.json()
        except Exception as e:
            logger.error(f"Telegram API Send Document Error: {e}")
            return {"ok": False, "error": str(e)}
