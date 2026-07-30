import os
import json
import logging
from typing import Dict, Any, List, Optional
from backend.config.main import settings
from backend.database.crud import CRUD
from backend.services.telegram_service import TelegramService
from backend.services.search import LeadDiscoveryService

logger = logging.getLogger("telegram_agent")

try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

class TelegramAgent:
    def __init__(self, name: str = "LeadPilot AI Chatbot"):
        self.name = name
        self.api_key = os.getenv("GEMINI_API_KEY", getattr(settings, "GEMINI_API_KEY", ""))
        self.models_to_try = ["gemini-1.5-flash", "gemini-2.0-flash-lite", "gemini-2.0-flash"]
        
        if HAS_GENAI and self.api_key and self.api_key != "YOUR_GEMINI_API_KEY_HERE":
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini Client: {e}")
                self.client = None
        else:
            self.client = None

    async def process_telegram_message(
        self,
        chat_id: str | int,
        sender_name: str,
        message_text: str
    ) -> Dict[str, Any]:
        user_msg_lower = message_text.lower()
        phone_key = f"tg_{chat_id}"

        # 1. Lead Finding Intent Detection
        find_keywords = ["find", "search", "get client", "get lead", "discover", "look for client", "fetch lead", "need client"]
        is_find_request = any(k in user_msg_lower for k in find_keywords)

        if is_find_request:
            await TelegramService.send_message(
                chat_id=chat_id,
                text=f"Searching target clients for <b>'{message_text}'</b> via Gemini AI...",
                parse_mode="HTML"
            )

            discovered = LeadDiscoveryService.search_and_enrich_leads(query=message_text, limit=5)
            ingested = []
            for target in discovered:
                existing = CRUD.get_company_by_phone_or_name(phone=target.get("phone"), name=target.get("name"))
                if not existing:
                    new_company = CRUD.create_company(target)
                    ingested.append(new_company)
                else:
                    ingested.append(existing)

            report = (
                f"<b>TARGET CLIENT ACQUISITION REPORT</b>\n"
                f"<i>Query: \"{message_text}\"</i>\n"
                f"Discovered & Ingested <b>{len(ingested)}</b> Target Companies:\n"
                f"──────────────────────────────\n"
            )
            for idx, c in enumerate(ingested, 1):
                notes_clean = c.get('notes') or 'High potential for digital marketing scale-up'
                report += (
                    f"<b>{idx}. {c['name']}</b> (ID #{c['id']})\n"
                    f"• <b>Industry:</b> {c.get('industry', 'General')}\n"
                    f"• <b>Decision Maker:</b> {c.get('decision_maker', 'Unknown')}\n"
                    f"• <b>Email:</b> {c.get('email', 'N/A')}\n"
                    f"• <b>Phone:</b> <code>{c.get('phone', 'N/A')}</code>\n"
                    f"• <b>Lead Score:</b> <code>{c['lead_score']}/100</code> | <b>Stage:</b> <code>{c['current_stage']}</code>\n"
                    f"• <b>Service Potential:</b> <i>{notes_clean}</i>\n"
                    f"──────────────────────────────\n"
                )

            await TelegramService.send_message(chat_id=chat_id, text=report, parse_mode="HTML")
            return {"status": "success", "type": "lead_discovery", "count": len(ingested)}

        # 2. General AI Chatbot Response
        company = CRUD.get_company_by_phone_or_name(phone=phone_key, name=sender_name)
        if not company:
            company = CRUD.create_company({
                "name": sender_name if sender_name != "Unknown" else f"User ({chat_id})",
                "phone": phone_key,
                "current_stage": "Contacted",
                "notes": f"Telegram user {sender_name} ({chat_id})."
            })

        conv = CRUD.get_or_create_conversation(company_id=company["id"], channel="telegram")
        CRUD.add_message(conversation_id=conv["id"], sender="customer", content=message_text)

        # Generate Gemini General Chatbot Response
        llm_reply = await self._generate_general_llm_response(
            sender_name=sender_name,
            user_message=message_text
        )

        CRUD.add_message(conversation_id=conv["id"], sender="assistant", content=llm_reply)
        await TelegramService.send_message(chat_id=chat_id, text=llm_reply, parse_mode="HTML")

        return {"status": "success", "type": "general_chat", "reply": llm_reply}

    async def _generate_general_llm_response(self, sender_name: str, user_message: str) -> str:
        if self.client:
            system_instruction = (
                "You are LeadPilot AI, an elite digital marketing consultant and executive client acquisition strategist. "
                "Answer the user's prompt directly, accurately, and with crisp, professional structure. "
                "Use simple HTML tags like <b>, <i>, <code> where appropriate."
            )
            for model_id in self.models_to_try:
                try:
                    response = self.client.models.generate_content(
                        model=model_id,
                        contents=user_message,
                        config={"system_instruction": system_instruction}
                    )
                    if response.text:
                        return response.text.strip()
                except Exception as e:
                    logger.warning(f"Gemini model '{model_id}' failed: {e}")

        return (
            f"Hello <b>{sender_name}</b>! I am your <b>LeadPilot AI Client Acquisition Assistant</b>.\n\n"
            f"I help digital marketing companies discover high-value client leads worldwide, qualify prospects, and automate follow-ups.\n\n"
            f"<b>Try asking me:</b>\n"
            f"• <code>Find Shopify stores in London</code>\n"
            f"• <code>/leads</code> to view your CRM pipeline\n"
            f"• <code>/export</code> to download CRM data as CSV"
        )
