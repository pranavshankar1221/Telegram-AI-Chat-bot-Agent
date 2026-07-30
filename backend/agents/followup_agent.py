import logging
from typing import Dict, Any, List
from backend.services.followup_service import FollowupService

logger = logging.getLogger("followup_agent")

class FollowupAgent:
    def __init__(self, name: str = "Follow-up Agent"):
        self.name = name

    def scan_and_schedule(self) -> Dict[str, Any]:
        """Scans inactive CRM leads and schedules personalized follow-ups."""
        logger.info(f"[{self.name}] Scanning for inactive leads...")
        followups = FollowupService.scan_and_generate_followups()
        return {
            "agent": self.name,
            "status": "success",
            "count": len(followups),
            "followups": followups,
            "summary": f"Identified {len(followups)} inactive leads and generated personalized WhatsApp follow-up drafts."
        }

    async def execute_due_followups(self) -> Dict[str, Any]:
        """Dispatches due WhatsApp follow-up messages."""
        executed_count = await FollowupService.execute_pending_followups()
        return {
            "agent": self.name,
            "status": "success",
            "executed_count": executed_count,
            "summary": f"Executed {executed_count} automated WhatsApp follow-ups."
        }
