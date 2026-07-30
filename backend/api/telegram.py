import logging
import io
import csv
from fastapi import APIRouter, Request, HTTPException
from backend.services.telegram_service import TelegramService
from backend.agents.lead_discovery_agent import LeadDiscoveryAgent
from backend.agents.crm_agent import CRMAgent
from backend.agents.telegram_agent import TelegramAgent
from backend.agents.followup_agent import FollowupAgent
from backend.database.crud import CRUD

logger = logging.getLogger("telegram_api")
router = APIRouter(prefix="/telegram", tags=["Telegram Bot API"])

discovery_agent = LeadDiscoveryAgent()
crm_agent = CRMAgent()
telegram_agent = TelegramAgent()
followup_agent = FollowupAgent()

@router.post("/webhook")
async def telegram_webhook_listener(request: Request):
    """
    Receives real-time update payloads from Telegram Bot API.
    Parses commands (/find, /leads, /lead, /stage, /followup, /export)
    and passes natural text to the LangGraph AI Conversational Agent.
    """
    try:
        update = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    message = update.get("message") or update.get("edited_message")
    if not message:
        return {"status": "ignored", "reason": "No message in update"}

    chat = message.get("chat", {})
    chat_id = chat.get("id")
    sender_name = chat.get("first_name") or chat.get("username") or "Telegram User"
    text = (message.get("text") or "").strip()

    if not chat_id or not text:
        return {"status": "ignored"}

    logger.info(f"Telegram Webhook incoming from Chat ID {chat_id}: '{text}'")

    # Command Router
    if text.startswith("/start") or text.startswith("/help"):
        help_msg = (
            "LeadPilot AI - Client Acquisition CRM Bot\n\n"
            "Commands:\n"
            "• `/find <query>` - Run Lead Discovery Agent (e.g. `/find web dev companies in Chennai`)\n"
            "• `/leads` - List all CRM leads & stage counts\n"
            "• `/lead <id>` - View deep company profile & activity feed\n"
            "• `/stage <id> <stage_name>` - Update lead stage (e.g. `/stage 1 Interested`)\n"
            "• `/followup` - Scan cold leads & generate follow-up drafts\n"
            "• `/export` - Download CRM records as a CSV file\n\n"
            "Or simply send any client query to chat with the AI Sales Agent!"
        )
        await TelegramService.send_message(chat_id=chat_id, text=help_msg)
        return {"status": "success", "command": "start"}

    elif text.startswith("/find") or text.startswith("/search"):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await TelegramService.send_message(chat_id=chat_id, text="Please provide a search term. Example:\n`/find Shopify businesses in Mumbai`")
            return {"status": "success"}

        query = parts[1]
        await TelegramService.send_message(chat_id=chat_id, text=f"Searching companies for '{query}' and ingesting into CRM...")
        
        res = discovery_agent.run(query=query)
        companies = res.get("companies", [])
        
        card = f"Discovered & Ingested {len(companies)} Lead Targets:\n\n"
        for c in companies:
            card += (
                f"• *{c['name']}* (ID: {c['id']})\n"
                f"  Industry: {c.get('industry', 'General')}\n"
                f"  Score: {c['lead_score']}/100 | Stage: `{c['current_stage']}`\n"
                f"  Decision Maker: {c.get('decision_maker', 'Unknown')}\n"
                f"  Phone: {c.get('phone', 'N/A')} | Email: {c.get('email', 'N/A')}\n\n"
            )
        await TelegramService.send_message(chat_id=chat_id, text=card)
        return {"status": "success", "command": "find"}

    elif text.startswith("/leads"):
        companies = CRUD.list_companies()
        if not companies:
            await TelegramService.send_message(chat_id=chat_id, text="No leads found in CRM database. Use `/find` to discover clients!")
            return {"status": "success"}

        msg = f"*LeadPilot AI CRM Records* (Total: {len(companies)})\n\n"
        for c in companies[:10]:
            msg += f"ID #{c['id']} | *{c['name']}*\nStage: `{c['current_stage']}` | Score: `{c['lead_score']}/100`\nPhone: {c['phone'] or 'N/A'}\n\n"
        
        await TelegramService.send_message(chat_id=chat_id, text=msg)
        return {"status": "success", "command": "leads"}

    elif text.startswith("/lead "):
        try:
            company_id = int(text.split()[1])
            comp = crm_agent.get_company_details(company_id)
            if not comp:
                await TelegramService.send_message(chat_id=chat_id, text=f"Company ID #{company_id} not found.")
                return {"status": "success"}

            msg = (
                f"*Company Profile: {comp['name']}* (ID #{comp['id']})\n"
                f"Industry: {comp.get('industry', 'N/A')}\n"
                f"Website: {comp.get('website', 'N/A')}\n"
                f"Phone: {comp.get('phone', 'N/A')} | Email: {comp.get('email', 'N/A')}\n"
                f"Decision Maker: {comp.get('decision_maker', 'N/A')}\n"
                f"Lead Score: `{comp['lead_score']}/100`\n"
                f"Current Stage: `{comp['current_stage']}`\n\n"
                f"*Recent Activity Feed*:\n"
            )
            for act in (comp.get("activities") or [])[:3]:
                msg += f"• {act['activity_type']}: {act['description'][:80]}\n"

            await TelegramService.send_message(chat_id=chat_id, text=msg)
        except Exception:
            await TelegramService.send_message(chat_id=chat_id, text="Invalid syntax. Use `/lead <id>` (e.g. `/lead 1`).")
        return {"status": "success", "command": "lead"}

    elif text.startswith("/stage"):
        try:
            parts = text.split()
            company_id = int(parts[1])
            new_stage = " ".join(parts[2:])
            updated = crm_agent.update_lead_stage(company_id=company_id, new_stage=new_stage, reason="Manual Telegram Command")
            await TelegramService.send_message(chat_id=chat_id, text=f"Updated company *{updated['name']}* stage to `{updated['current_stage']}`.")
        except Exception as e:
            await TelegramService.send_message(chat_id=chat_id, text=f"Error updating stage. Syntax: `/stage <id> <stage_name>` (e.g. `/stage 1 Interested`).\nValid stages: New, Contacted, Interested, Meeting Scheduled, Proposal Sent, Won, Lost.")
        return {"status": "success", "command": "stage"}

    elif text.startswith("/followup"):
        await TelegramService.send_message(chat_id=chat_id, text="Scanning cold/inactive leads for follow-up outreach...")
        res = followup_agent.scan_and_schedule()
        await TelegramService.send_message(chat_id=chat_id, text=f"Follow-up Agent Result:\n{res['summary']}")
        return {"status": "success", "command": "followup"}

    elif text.startswith("/export"):
        companies = CRUD.list_companies()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["ID", "Name", "Industry", "Phone", "Email", "Decision Maker", "Lead Score", "Stage", "Created At"])
        for c in companies:
            writer.writerow([c.get("id"), c.get("name"), c.get("industry"), c.get("phone"), c.get("email"), c.get("decision_maker"), c.get("lead_score"), c.get("current_stage"), c.get("created_at")])
        
        csv_bytes = output.getvalue().encode("utf-8")
        await TelegramService.send_document(chat_id=chat_id, filename="leadpilot_crm_export.csv", content_bytes=csv_bytes, caption="LeadPilot AI CRM Lead Records Export")
        return {"status": "success", "command": "export"}

    else:
        # Pass to Telegram Conversational LLM Agent
        res = await telegram_agent.process_telegram_message(
            chat_id=chat_id,
            sender_name=sender_name,
            message_text=text
        )
        return {"status": "success", "result": res}
