import logging
from fastapi import APIRouter, Request, Response, HTTPException, Query
from backend.config.main import settings
from backend.services.whatsapp_service import WhatsAppService
from backend.agents.whatsapp_agent import WhatsAppConversationAgent
from backend.database.schemas import WhatsAppSimulateRequest

logger = logging.getLogger("whatsapp_api")
router = APIRouter(prefix="/whatsapp", tags=["WhatsApp Cloud API"])
whatsapp_agent = WhatsAppConversationAgent()

@router.get("/webhook")
def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge")
):
    """Meta WhatsApp Webhook verification endpoint."""
    if hub_mode == "subscribe" and hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN:
        logger.info("WhatsApp Webhook verification successful!")
        return Response(content=hub_challenge, media_type="text/plain")
    logger.warning("WhatsApp Webhook verification failed. Invalid token.")
    raise HTTPException(status_code=403, detail="Verification failed")

@router.post("/webhook")
async def receive_webhook(request: Request):
    """Receives incoming message webhooks from Meta WhatsApp Cloud API."""
    payload = await request.json()
    parsed = WhatsAppService.parse_webhook_payload(payload)
    
    if not parsed:
        return {"status": "ignored", "reason": "No actionable message in payload"}

    result = await whatsapp_agent.process_incoming_message(
        sender_phone=parsed["sender_phone"],
        sender_name=parsed["sender_name"],
        message_text=parsed["text"],
        whatsapp_message_id=parsed["message_id"]
    )
    
    return {"status": "success", "result": result}

@router.post("/simulate")
async def simulate_incoming_whatsapp(payload: WhatsAppSimulateRequest):
    """Simulates an incoming WhatsApp message for testing from the control dashboard."""
    result = await whatsapp_agent.process_incoming_message(
        sender_phone=payload.phone,
        sender_name=payload.company_name or f"Lead ({payload.phone[-4:]})",
        message_text=payload.message
    )
    return {"status": "success", "simulated": True, "result": result}
