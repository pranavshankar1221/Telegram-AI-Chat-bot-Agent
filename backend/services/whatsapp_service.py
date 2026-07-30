import os
import json
import logging
import httpx
from typing import Dict, Any, Optional
from backend.config.main import settings

logger = logging.getLogger("whatsapp_service")

class WhatsAppService:
    @staticmethod
    async def send_message(to_phone: str, text: str) -> Dict[str, Any]:
        """
        Sends a WhatsApp message via Meta WhatsApp Cloud API.
        If credentials are missing or in test mode, logs the output and returns a mock success response.
        """
        clean_phone = to_phone.replace("+", "").replace(" ", "").replace("-", "")
        token = settings.WHATSAPP_TOKEN
        phone_number_id = settings.WHATSAPP_PHONE_NUMBER_ID
        
        if not token or not phone_number_id:
            logger.info(f"[SIMULATED WHATSAPP OUTGOING] To: {clean_phone} | Message: {text}")
            return {
                "messaging_product": "whatsapp",
                "contacts": [{"input": clean_phone, "wa_id": clean_phone}],
                "messages": [{"id": f"wamid.simulated.{os.urandom(4).hex()}"}],
                "simulated": True
            }

        url = f"https://graph.facebook.com/{settings.WHATSAPP_API_VERSION}/{phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": clean_phone,
            "type": "text",
            "text": {"preview_url": False, "body": text}
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                response_json = response.json()
                logger.info(f"WhatsApp API Response: {response_json}")
                return response_json
        except Exception as e:
            logger.error(f"WhatsApp Cloud API Error: {str(e)}")
            return {"error": str(e), "simulated": True}

    @staticmethod
    def parse_webhook_payload(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Extracts sender phone, message text, and WhatsApp message ID from Meta webhook payload.
        """
        try:
            entry = payload.get("entry", [])[0]
            changes = entry.get("changes", [])[0]
            value = changes.get("value", {})
            messages = value.get("messages", [])
            
            if not messages:
                return None
                
            msg = messages[0]
            contacts = value.get("contacts", [])
            sender_name = contacts[0].get("profile", {}).get("name", "Unknown Contact") if contacts else "Unknown Contact"
            
            return {
                "sender_phone": msg.get("from"),
                "sender_name": sender_name,
                "message_id": msg.get("id"),
                "text": msg.get("text", {}).get("body", ""),
                "type": msg.get("type", "text"),
                "timestamp": msg.get("timestamp")
            }
        except Exception as e:
            logger.error(f"Failed to parse WhatsApp webhook: {str(e)}")
            return None
