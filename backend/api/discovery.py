from fastapi import APIRouter, HTTPException
from backend.database.schemas import DiscoveryRequest
from backend.agents.lead_discovery_agent import LeadDiscoveryAgent
from backend.langgraph.graph import run_leadpilot_workflow

router = APIRouter(prefix="/discovery", tags=["Lead Discovery"])
discovery_agent = LeadDiscoveryAgent()

@router.post("/search")
def run_lead_discovery(payload: DiscoveryRequest):
    res = discovery_agent.run(
        query=payload.query,
        industry=payload.industry,
        location=payload.location,
        limit=payload.limit or 5
    )
    return res

@router.post("/pipeline")
async def run_full_langgraph_pipeline(payload: DiscoveryRequest):
    initial_state = {
        "query": payload.query,
        "industry": payload.industry,
        "customer_message": "Hello, tell me about your digital marketing packages and services."
    }
    final_state = await run_leadpilot_workflow(initial_state)
    return {
        "status": "success",
        "final_state": final_state
    }
