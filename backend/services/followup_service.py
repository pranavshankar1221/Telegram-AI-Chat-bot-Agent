import datetime
from typing import List, Dict, Any
from backend.database.crud import CRUD
from backend.services.whatsapp_service import WhatsAppService

class FollowupService:
    @staticmethod
    def scan_and_generate_followups() -> List[Dict[str, Any]]:
        """
        Scans CRM for inactive leads (e.g. leads in stage 'New' or 'Contacted' with no recent activity)
        and auto-generates personalized WhatsApp follow-up drafts.
        """
        companies = CRUD.list_companies()
        generated_followups = []
        now = datetime.datetime.utcnow()

        for company in companies:
            stage = company.get("current_stage")
            company_id = company["id"]
            phone = company.get("phone", "")

            # Identify leads requiring follow-up
            if stage in ["New", "Contacted", "Interested"]:
                scheduled_time = (now + datetime.timedelta(days=1)).isoformat()
                
                # Draft personalized outreach message based on company context & services
                name = company.get("name", "there")
                decision_maker = company.get("decision_maker", "Team")
                
                draft = (
                    f"Hi {decision_maker}, following up from LeadPilot AI! "
                    f"We noticed great growth potential for {name} in your industry. "
                    f"Our digital marketing team specializes in SEO, Web Development, and Shopify scale-up solutions. "
                    f"Would you be open to a quick 10-minute strategy call this week?"
                )
                
                followup = CRUD.create_followup(company_id=company_id, scheduled_at=scheduled_time, message_draft=draft)
                generated_followups.append(followup)

        return generated_followups

    @staticmethod
    async def execute_pending_followups() -> int:
        """
        Executes all due pending follow-ups via WhatsApp Cloud API and updates CRM status.
        """
        pending = CRUD.list_pending_followups()
        executed_count = 0

        for f in pending:
            phone = f.get("company_phone")
            draft = f.get("message_draft")
            company_id = f.get("company_id")

            if phone and draft:
                # Send via WhatsApp Service
                res = await WhatsAppService.send_message(to_phone=phone, text=draft)
                
                # Record conversation & message in DB
                conv = CRUD.get_or_create_conversation(company_id=company_id, channel="whatsapp")
                CRUD.add_message(
                    conversation_id=conv["id"],
                    sender="assistant",
                    content=draft,
                    whatsapp_message_id=res.get("messages", [{}])[0].get("id", "")
                )
                
                # Update company stage to Contacted if it was New
                CRUD.update_company_stage(company_id=company_id, new_stage="Contacted", actor="Follow-up Agent", reason="Automated WhatsApp follow-up sent.")
                executed_count += 1

        return executed_count
