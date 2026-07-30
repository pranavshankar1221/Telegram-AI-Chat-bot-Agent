import logging
from typing import Dict, Any, Optional
from backend.database.crud import CRUD

logger = logging.getLogger("crm_agent")

class CRMAgent:
    def __init__(self, name: str = "CRM Agent"):
        self.name = name

    def create_lead(self, company_data: Dict[str, Any]) -> Dict[str, Any]:
        """Creates a new company & primary contact record in CRM."""
        company = CRUD.create_company(company_data)
        logger.info(f"[{self.name}] Created new company record ID: {company['id']}")
        return company

    def update_lead_stage(self, company_id: int, new_stage: str, reason: str = "") -> Dict[str, Any]:
        """Updates company lead stage across allowable stages."""
        valid_stages = ["New", "Contacted", "Interested", "Meeting Scheduled", "Proposal Sent", "Won", "Lost"]
        if new_stage not in valid_stages:
            raise ValueError(f"Invalid stage '{new_stage}'. Must be one of {valid_stages}")

        updated_company = CRUD.update_company_stage(
            company_id=company_id,
            new_stage=new_stage,
            actor=self.name,
            reason=reason
        )
        logger.info(f"[{self.name}] Updated company {company_id} stage to '{new_stage}'")
        return updated_company

    def get_company_details(self, company_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves full company profile, activities, and conversations."""
        company = CRUD.get_company(company_id)
        if not company:
            return None

        activities = CRUD.get_activities(company_id)
        conv = CRUD.get_or_create_conversation(company_id)
        messages = CRUD.get_messages(conv["id"])

        return {
            **company,
            "activities": activities,
            "messages": messages
        }
