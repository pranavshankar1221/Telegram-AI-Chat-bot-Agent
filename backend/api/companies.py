import csv
import io
from fastapi import APIRouter, HTTPException, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from typing import List, Optional

from backend.database.crud import CRUD
from backend.database.schemas import CompanyResponse, CompanyCreate, CompanyUpdate

router = APIRouter(prefix="/companies", tags=["Companies"])

@router.get("", response_model=List[CompanyResponse])
def get_companies(
    search: Optional[str] = Query(None, description="Search by name, industry, email, phone"),
    stage: Optional[str] = Query(None, description="Filter by lead stage")
):
    return CRUD.list_companies(search=search, stage=stage)

@router.post("", response_model=CompanyResponse)
def create_company(payload: CompanyCreate):
    return CRUD.create_company(payload.model_dump())

@router.get("/{company_id}")
def get_company(company_id: int):
    company = CRUD.get_company(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    activities = CRUD.get_activities(company_id)
    conv = CRUD.get_or_create_conversation(company_id)
    messages = CRUD.get_messages(conv["id"])
    return {
        **company,
        "activities": activities,
        "conversation": conv,
        "messages": messages
    }

@router.patch("/{company_id}/stage")
def update_company_stage(company_id: int, stage: str, reason: str = ""):
    company = CRUD.get_company(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    return CRUD.update_company_stage(company_id=company_id, new_stage=stage, actor="Human User", reason=reason)

@router.get("/export/csv")
def export_companies_csv():
    companies = CRUD.list_companies()
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Headers
    writer.writerow(["ID", "Name", "Domain", "Industry", "Website", "Phone", "Email", "Decision Maker", "Lead Score", "Stage", "Assigned Employee", "Created At"])
    
    for c in companies:
        writer.writerow([
            c.get("id"), c.get("name"), c.get("domain"), c.get("industry"),
            c.get("website"), c.get("phone"), c.get("email"), c.get("decision_maker"),
            c.get("lead_score"), c.get("current_stage"), c.get("assigned_employee"), c.get("created_at")
        ])
        
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leadpilot_companies.csv"}
    )

@router.post("/import/csv")
async def import_companies_csv(file: UploadFile = File(...)):
    content = await file.read()
    decoded = content.decode("utf-8")
    reader = csv.DictReader(io.StringIO(decoded))
    imported_count = 0
    
    for row in reader:
        if row.get("Name"):
            CRUD.create_company({
                "name": row.get("Name"),
                "domain": row.get("Domain", ""),
                "industry": row.get("Industry", "General"),
                "website": row.get("Website", ""),
                "phone": row.get("Phone", ""),
                "email": row.get("Email", ""),
                "decision_maker": row.get("Decision Maker", ""),
                "lead_score": int(row.get("Lead Score", 50)) if row.get("Lead Score") else 50,
                "current_stage": row.get("Stage", "New")
            })
            imported_count += 1
            
    return {"status": "success", "imported_count": imported_count}
