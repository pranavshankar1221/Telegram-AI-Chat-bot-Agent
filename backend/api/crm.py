from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
from backend.database.crud import CRUD
from backend.agents.crm_agent import CRMAgent

router = APIRouter(prefix="/crm", tags=["CRM Operations"])
crm_agent = CRMAgent()

@router.get("/metrics")
def get_crm_metrics():
    companies = CRUD.list_companies()
    total_leads = len(companies)
    
    stage_counts = {
        "New": 0, "Contacted": 0, "Interested": 0,
        "Meeting Scheduled": 0, "Proposal Sent": 0, "Won": 0, "Lost": 0
    }
    
    avg_score = 0
    if total_leads > 0:
        total_score = 0
        for c in companies:
            st = c.get("current_stage", "New")
            if st in stage_counts:
                stage_counts[st] += 1
            total_score += c.get("lead_score", 50)
        avg_score = round(total_score / total_leads, 1)

    return {
        "total_leads": total_leads,
        "average_lead_score": avg_score,
        "stages": stage_counts,
        "won_count": stage_counts["Won"],
        "conversion_rate": round((stage_counts["Won"] / total_leads * 100), 1) if total_leads > 0 else 0.0
    }

@router.post("/companies/{company_id}/notes")
def update_company_notes(company_id: int, notes: str):
    company = CRUD.get_company(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    
    conn = CRUD.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE companies SET notes = ? WHERE id = ?", (notes, company_id))
    conn.commit()
    conn.close()
    return {"status": "success", "company_id": company_id, "notes": notes}
