from typing import TypedDict, List, Dict, Any, Optional

class AgentState(TypedDict):
    """
    Unified state object passed between nodes in the LangGraph workflow.
    """
    query: Optional[str]
    company_id: Optional[int]
    company_name: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    industry: Optional[str]
    lead_score: Optional[int]
    current_stage: Optional[str]
    customer_message: Optional[str]
    whatsapp_message_id: Optional[str]
    llm_reply: Optional[str]
    recommended_services: List[str]
    discovered_companies: List[Dict[str, Any]]
    followup_draft: Optional[str]
    activities: List[str]
    status: str
    errors: List[str]
