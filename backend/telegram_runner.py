import os
import asyncio
import logging
import httpx
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

from backend.database.crud import init_db, CRUD
from backend.services.telegram_service import TelegramService
from backend.agents.lead_discovery_agent import LeadDiscoveryAgent
from backend.agents.crm_agent import CRMAgent
from backend.agents.telegram_agent import TelegramAgent
from backend.agents.followup_agent import FollowupAgent

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("telegram_runner")

# Initialize database
init_db()

discovery_agent = LeadDiscoveryAgent()
crm_agent = CRMAgent()
telegram_agent = TelegramAgent()
followup_agent = FollowupAgent()

def format_clean_company_card(idx: int, c: dict) -> str:
    """Formats a clean, executive client lead card for digital marketing company purpose."""
    notes_clean = c.get('notes') or 'High potential for digital marketing scale-up'
    return (
        f"<b>{idx}. {c['name']}</b> (ID #{c['id']})\n"
        f"• <b>Industry:</b> {c.get('industry', 'General')}\n"
        f"• <b>Decision Maker:</b> {c.get('decision_maker', 'Unknown')}\n"
        f"• <b>Email:</b> {c.get('email', 'N/A')}\n"
        f"• <b>Phone:</b> <code>{c.get('phone', 'N/A')}</code>\n"
        f"• <b>Lead Score:</b> <code>{c['lead_score']}/100</code> | <b>Stage:</b> <code>{c['current_stage']}</code>\n"
        f"• <b>Service Potential:</b> <i>{notes_clean}</i>\n"
        f"──────────────────────────────\n"
    )

async def process_update(update: dict):
    message = update.get("message") or update.get("edited_message")
    if not message:
        return

    chat = message.get("chat", {})
    chat_id = chat.get("id")
    sender_name = chat.get("first_name") or chat.get("username") or "Telegram User"
    text = (message.get("text") or "").strip()

    if not chat_id or not text:
        return

    logger.info(f"Received message from {sender_name} ({chat_id}): '{text}'")

    # Command Handling
    if text.startswith("/start") or text.startswith("/help"):
        help_msg = (
            "<b>LEADPILOT AI | CLIENT ACQUISITION SYSTEM</b>\n"
            "<i>AI Lead Discovery & CRM for Digital Marketing Agencies</i>\n"
            "──────────────────────────────\n"
            "<b>COMMAND MENU</b>\n\n"
            "• <b>/find</b> <code>&lt;query&gt;</code>\n"
            "  <i>Search & ingest target clients worldwide</i>\n"
            "  <code>Example: /find Shopify stores in London</code>\n\n"
            "• <b>/leads</b>\n"
            "  <i>View all CRM leads & stage metrics</i>\n\n"
            "• <b>/lead</b> <code>&lt;id&gt;</code>\n"
            "  <i>View complete company profile</i>\n\n"
            "• <b>/stage</b> <code>&lt;id&gt; &lt;stage_name&gt;</code>\n"
            "  <i>Update lead stage (New, Interested, Won, etc.)</i>\n\n"
            "• <b>/followup</b>\n"
            "  <i>Scan cold leads & auto-generate follow-ups</i>\n\n"
            "• <b>/export</b>\n"
            "  <i>Download full CRM database as CSV file</i>\n"
            "──────────────────────────────\n"
            "<i>Or simply send any client query to chat with the AI Sales Agent!</i>"
        )
        await TelegramService.send_message(chat_id=chat_id, text=help_msg, parse_mode="HTML")

    elif text.startswith("/find") or text.startswith("/search"):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await TelegramService.send_message(
                chat_id=chat_id,
                text="<b>Search Syntax:</b> <code>/find &lt;query&gt;</code>\n<i>Example: /find Shopify businesses in London</i>",
                parse_mode="HTML"
            )
            return

        query = parts[1]
        await TelegramService.send_message(
            chat_id=chat_id,
            text=f"Searching target clients for <b>'{query}'</b> via Gemini AI...",
            parse_mode="HTML"
        )
        
        res = discovery_agent.run(query=query)
        companies = res.get("companies", [])
        
        report = (
            f"<b>TARGET CLIENT ACQUISITION REPORT</b>\n"
            f"<i>Query: \"{query}\"</i>\n"
            f"Discovered & Ingested <b>{len(companies)}</b> Target Companies:\n"
            f"──────────────────────────────\n"
        )
        for idx, c in enumerate(companies, 1):
            report += format_clean_company_card(idx, c)
            
        await TelegramService.send_message(chat_id=chat_id, text=report, parse_mode="HTML")

    elif text.startswith("/leads"):
        companies = CRUD.list_companies()
        if not companies:
            await TelegramService.send_message(
                chat_id=chat_id,
                text="<b>No leads found in CRM.</b> Use <code>/find &lt;query&gt;</code> to discover targets!",
                parse_mode="HTML"
            )
            return

        msg = (
            f"<b>LEADPILOT CRM SUMMARY</b> (Total: {len(companies)} Leads)\n"
            f"──────────────────────────────\n"
        )
        for c in companies[:10]:
            msg += (
                f"<b>#{c['id']} | {c['name']}</b>\n"
                f"• <b>Stage:</b> <code>{c['current_stage']}</code> | <b>Score:</b> <code>{c['lead_score']}/100</code>\n"
                f"• <b>Decision Maker:</b> {c.get('decision_maker', 'N/A')}\n"
                f"• <b>Phone:</b> <code>{c['phone'] or 'N/A'}</code>\n"
                f"• <b>Email:</b> {c['email'] or 'N/A'}\n\n"
            )
        msg += "<i>Use <code>/lead &lt;id&gt;</code> to view single profile.</i>"
        await TelegramService.send_message(chat_id=chat_id, text=msg, parse_mode="HTML")

    elif text.startswith("/lead "):
        try:
            company_id = int(text.split()[1])
            comp = crm_agent.get_company_details(company_id)
            if not comp:
                await TelegramService.send_message(
                    chat_id=chat_id,
                    text=f"<b>Company ID #{company_id} not found.</b>",
                    parse_mode="HTML"
                )
                return

            msg = (
                f"<b>CLIENT COMPANY PROFILE</b>\n"
                f"<b>{comp['name']}</b> (ID #{comp['id']})\n"
                f"──────────────────────────────\n"
                f"• <b>Industry:</b> {comp.get('industry', 'N/A')}\n"
                f"• <b>Website:</b> {comp.get('website', 'N/A')}\n"
                f"• <b>Decision Maker:</b> {comp.get('decision_maker', 'N/A')}\n"
                f"• <b>Email:</b> {comp.get('email', 'N/A')}\n"
                f"• <b>Phone:</b> <code>{comp.get('phone', 'N/A')}</code>\n"
                f"• <b>Lead Score:</b> <code>{comp['lead_score']}/100</code>\n"
                f"• <b>Current Stage:</b> <code>{comp['current_stage']}</code>\n"
                f"• <b>Service Focus:</b> <i>{comp.get('notes') or 'SEO, Web Development, Ads'}</i>\n"
            )

            await TelegramService.send_message(chat_id=chat_id, text=msg, parse_mode="HTML")
        except Exception:
            await TelegramService.send_message(
                chat_id=chat_id,
                text="<b>Invalid syntax.</b> Use <code>/lead &lt;id&gt;</code> (e.g. <code>/lead 1</code>).",
                parse_mode="HTML"
            )

    elif text.startswith("/stage"):
        try:
            parts = text.split()
            company_id = int(parts[1])
            new_stage = " ".join(parts[2:])
            updated = crm_agent.update_lead_stage(company_id=company_id, new_stage=new_stage, reason="Manual Telegram Command")
            await TelegramService.send_message(
                chat_id=chat_id,
                text=f"<b>Stage Updated:</b> Company <b>{updated['name']}</b> set to <code>{updated['current_stage']}</code>.",
                parse_mode="HTML"
            )
        except Exception:
            await TelegramService.send_message(
                chat_id=chat_id,
                text="<b>Error updating stage.</b>\nSyntax: <code>/stage &lt;id&gt; &lt;stage_name&gt;</code>\nValid stages: <code>New</code>, <code>Contacted</code>, <code>Interested</code>, <code>Meeting Scheduled</code>, <code>Proposal Sent</code>, <code>Won</code>, <code>Lost</code>",
                parse_mode="HTML"
            )

    elif text.startswith("/followup"):
        await TelegramService.send_message(
            chat_id=chat_id,
            text="Scanning cold/inactive leads for automated follow-ups...",
            parse_mode="HTML"
        )
        res = followup_agent.scan_and_schedule()
        await TelegramService.send_message(
            chat_id=chat_id,
            text=f"<b>FOLLOW-UP AGENT REPORT</b>\n──────────────────────────────\n{res['summary']}",
            parse_mode="HTML"
        )

    elif text.startswith("/export"):
        companies = CRUD.list_companies()
        import io, csv
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["ID", "Name", "Industry", "Phone", "Email", "Decision Maker", "Lead Score", "Stage", "Created At"])
        for c in companies:
            writer.writerow([c.get("id"), c.get("name"), c.get("industry"), c.get("phone"), c.get("email"), c.get("decision_maker"), c.get("lead_score"), c.get("current_stage"), c.get("created_at")])
        
        csv_bytes = output.getvalue().encode("utf-8")
        await TelegramService.send_document(
            chat_id=chat_id,
            filename="leadpilot_crm_export.csv",
            content_bytes=csv_bytes,
            caption="<b>LeadPilot AI CRM Database Export</b>"
        )

    else:
        # Pass to Telegram Conversational LLM Agent
        await telegram_agent.process_telegram_message(
            chat_id=chat_id,
            sender_name=sender_name,
            message_text=text
        )

async def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token or token == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        logger.error("TELEGRAM_BOT_TOKEN is missing or not set in .env")
        return

    logger.info("Starting LeadPilot AI Executive Client Acquisition Telegram Listener...")

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            await client.post(f"https://api.telegram.org/bot{token}/deleteWebhook")
    except Exception as e:
        logger.warning(f"deleteWebhook timeout/warning: {e}")

    offset = 0
    url = f"https://api.telegram.org/bot{token}/getUpdates"

    while True:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params={"offset": offset, "timeout": 20})
                if response.status_code == 200:
                    data = response.json()
                    if data.get("ok"):
                        for update in data.get("result", []):
                            offset = update["update_id"] + 1
                            asyncio.create_task(process_update(update))
        except Exception as e:
            logger.error(f"Polling warning/error: {e}")
            await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(main())
