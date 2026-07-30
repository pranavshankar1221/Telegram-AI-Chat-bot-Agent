import os
import json
import logging
from typing import Dict, Any, List, Optional
from backend.config.main import settings
from backend.database.crud import CRUD
from backend.services.whatsapp_service import WhatsAppService

logger = logging.getLogger("whatsapp_agent")

# Try importing Gemini API SDK if installed, or fallback to smart LLM prompt engine
try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

class WhatsAppConversationAgent:
    def __init__(self, name: str = "WhatsApp Conversation Agent"):
        self.name = name
        self.api_key = settings.GEMINI_API_KEY
        self.services_catalog = settings.SERVICES_OFFERED
        if HAS_GENAI and self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None

    async def process_incoming_message(
        self, 
        sender_phone: str, 
        sender_name: str, 
        message_text: str,
        whatsapp_message_id: str = ""
    ) -> Dict[str, Any]:
        """
        Primary LLM workflow for WhatsApp:
        1. Identifies or creates company record in CRM by phone
        2. Retrieves conversation history
        3. Generates conversational LLM response recommending services & qualifying lead
        4. Detects intent and auto-updates CRM lead stage
        5. Sends response back to customer via WhatsApp API
        """
        # Step 1: Find or create company
        company = CRUD.get_company_by_phone_or_name(phone=sender_phone, name=sender_name)
        if not company:
            company = CRUD.create_company({
                "name": sender_name if sender_name != "Unknown Contact" else f"Lead ({sender_phone[-4:]})",
                "phone": sender_phone,
                "current_stage": "Contacted",
                "notes": "Initiated via incoming WhatsApp message."
            })
            
        company_id = company["id"]
        company_name = company["name"]
        current_stage = company["current_stage"]

        # Step 2: Get or create conversation record
        conversation = CRUD.get_or_create_conversation(company_id=company_id, channel="whatsapp")
        conv_id = conversation["id"]

        # Save incoming customer message
        CRUD.add_message(
            conversation_id=conv_id,
            sender="customer",
            content=message_text,
            whatsapp_message_id=whatsapp_message_id
        )

        # Retrieve recent message history
        history_messages = CRUD.get_messages(conv_id)
        formatted_history = "\n".join([f"{m['sender'].upper()}: {m['content']}" for m in history_messages[-6:]])

        # Step 3: LLM Response Generation & Qualification
        llm_reply, detected_stage, recommended_services = await self._generate_llm_response(
            company_name=company_name,
            current_stage=current_stage,
            history=formatted_history,
            user_message=message_text
        )

        # Step 4: Auto-update CRM stage if intent evolved
        if detected_stage and detected_stage != current_stage:
            CRUD.update_company_stage(
                company_id=company_id,
                new_stage=detected_stage,
                actor=self.name,
                reason=f"AI detected lead qualification intent: '{detected_stage}'. Recommending: {', '.join(recommended_services)}"
            )

        # Save outgoing assistant message
        CRUD.add_message(
            conversation_id=conv_id,
            sender="assistant",
            content=llm_reply
        )

        # Step 5: Send via WhatsApp Cloud API
        send_result = await WhatsAppService.send_message(to_phone=sender_phone, text=llm_reply)

        return {
            "agent": self.name,
            "company_id": company_id,
            "company_name": company_name,
            "reply": llm_reply,
            "new_stage": detected_stage or current_stage,
            "recommended_services": recommended_services,
            "whatsapp_status": send_result
        }

    async def _generate_llm_response(
        self, 
        company_name: str, 
        current_stage: str, 
        history: str, 
        user_message: str
    ) -> tuple[str, Optional[str], List[str]]:
        """
        Uses Gemini LLM or internal smart agent logic to formulate response,
        recommend relevant services, and classify lead qualification stage.
        """
        user_msg_lower = user_message.lower()
        services_to_recommend = []

        # Natural service matching
        if any(k in user_msg_lower for k in ["seo", "rank", "google search"]):
            services_to_recommend.append("SEO")
        if any(k in user_msg_lower for k in ["ads", "sem", "ppc", "google ads"]):
            services_to_recommend.append("SEM")
        if any(k in user_msg_lower for k in ["social", "instagram", "facebook", "smm"]):
            services_to_recommend.append("SMM")
        if any(k in user_msg_lower for k in ["shopify", "store", "e-commerce"]):
            services_to_recommend.append("Shopify")
            services_to_recommend.append("E-commerce")
        if any(k in user_msg_lower for k in ["amazon", "seller"]):
            services_to_recommend.append("Amazon Advertising")
        if any(k in user_msg_lower for k in ["website", "web dev", "redesign"]):
            services_to_recommend.append("Web Development")
        if any(k in user_msg_lower for k in ["portal", "dashboard", "custom app"]):
            services_to_recommend.append("Custom Portal Development")
        if any(k in user_msg_lower for k in ["course", "lms", "elearning"]):
            services_to_recommend.append("E-learning")
        if any(k in user_msg_lower for k in ["zoho", "crm", "erp"]):
            services_to_recommend.append("Zoho Partner")

        # Intent & Stage Detection
        new_stage = None
        if any(k in user_msg_lower for k in ["meeting", "call", "schedule", "talk", "demo"]):
            new_stage = "Meeting Scheduled"
        elif any(k in user_msg_lower for k in ["quote", "price", "proposal", "cost"]):
            new_stage = "Proposal Sent"
        elif any(k in user_msg_lower for k in ["yes", "interested", "need", "looking for", "help"]):
            new_stage = "Interested"
        elif any(k in user_msg_lower for k in ["deal", "sign up", "start", "hire"]):
            new_stage = "Won"
        elif any(k in user_msg_lower for k in ["not interested", "stop", "no thanks"]):
            new_stage = "Lost"

        # Attempt Gemini 2.5 Flash execution if client is active
        if self.client:
            try:
                system_instruction = (
                    f"You are LeadPilot AI, an elite digital marketing consultant. "
                    f"You represent a top marketing firm offering: {', '.join(self.services_catalog)}. "
                    f"Client: {company_name}. Current CRM Stage: {current_stage}. "
                    f"Be professional, clear, concise, direct, helpful, and natural. "
                    f"No emojis, no colorful fluff, no cartoon language. Speak like a senior digital strategist."
                )
                prompt = f"Recent History:\n{history}\n\nUser Message: {user_message}\n\nProvide a strategic, helpful response."
                
                response = self.client.models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents=prompt,
                    config={"system_instruction": system_instruction}
                )
                if response.text:
                    return response.text.strip(), new_stage, services_to_recommend
            except Exception as e:
                logger.warning(f"Gemini LLM call failed, switching to backup reasoning: {e}")

        # Intelligent Rule-Based LLM Strategy Engine fallback
        if not services_to_recommend:
            services_to_recommend = ["SEO", "Web Development", "Shopify"]

        services_str = ", ".join(services_to_recommend)

        if new_stage == "Meeting Scheduled":
            reply = (
                f"Thank you for contacting us, {company_name}. "
                f"We would be glad to schedule a strategy session focusing on {services_str}. "
                f"What time tomorrow works best for your team?"
            )
        elif new_stage == "Proposal Sent":
            reply = (
                f"Understood. Based on your project scope, we are preparing a tailored proposal "
                f"covering {services_str} for {company_name}. "
                f"Our team will deliver the complete roadmap to your email shortly."
            )
        elif new_stage == "Interested":
            reply = (
                f"Hello {company_name}, thank you for reaching out. "
                f"We specialize in scalable growth solutions including {services_str}. "
                f"Could you share a bit more about your current goals and budget timeline?"
            )
        else:
            reply = (
                f"Hello {company_name}, thank you for your message. "
                f"LeadPilot AI helps growing companies scale through {services_str}. "
                f"How can we assist your business growth today?"
            )

        return reply, new_stage, services_to_recommend
