from fastapi import APIRouter
from backend.agents.followup_agent import FollowupAgent
from backend.database.crud import CRUD

router = APIRouter(prefix="/followups", tags=["Follow-up Management"])
followup_agent = FollowupAgent()

@router.get("/pending")
def list_pending_followups():
    return CRUD.list_pending_followups()

@router.post("/scan")
def scan_and_generate():
    return followup_agent.scan_and_schedule()

@router.post("/execute")
async def execute_followups():
    return await followup_agent.execute_due_followups()
