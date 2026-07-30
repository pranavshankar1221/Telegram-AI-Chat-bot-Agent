import logging
from typing import Dict, Any

from langgraph.graph import StateGraph, END
from backend.langgraph.state import AgentState
from backend.langgraph.nodes import (
    discovery_node,
    crm_storage_node,
    whatsapp_conversation_node,
    lead_qualification_node,
    followup_scheduling_node
)

logger = logging.getLogger("langgraph_graph")

def create_leadpilot_graph():
    """
    Builds the complete LeadPilot AI LangGraph workflow:
    Lead Discovery -> CRM Storage -> WhatsApp Conversation -> Lead Qualification -> Follow-up Scheduling
    """
    builder = StateGraph(AgentState)

    # 1. Add Nodes
    builder.add_node("discovery", discovery_node)
    builder.add_node("crm_storage", crm_storage_node)
    builder.add_node("whatsapp_conversation", whatsapp_conversation_node)
    builder.add_node("lead_qualification", lead_qualification_node)
    builder.add_node("followup_scheduling", followup_scheduling_node)

    # 2. Add Edges (Linear sequential pipeline with independent nodes)
    builder.set_entry_point("discovery")
    builder.add_edge("discovery", "crm_storage")
    builder.add_edge("crm_storage", "whatsapp_conversation")
    builder.add_edge("whatsapp_conversation", "lead_qualification")
    builder.add_edge("lead_qualification", "followup_scheduling")
    builder.add_edge("followup_scheduling", END)

    # 3. Compile Graph
    graph = builder.compile()
    return graph

# Compiled graph instance
leadpilot_workflow = create_leadpilot_graph()


async def run_leadpilot_workflow(initial_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Executes the compiled LangGraph workflow with an initial input state dictionary.
    """
    state_input: AgentState = {
        "query": initial_state.get("query"),
        "company_id": initial_state.get("company_id"),
        "company_name": initial_state.get("company_name"),
        "phone": initial_state.get("phone"),
        "email": initial_state.get("email"),
        "industry": initial_state.get("industry"),
        "lead_score": initial_state.get("lead_score", 50),
        "current_stage": initial_state.get("current_stage", "New"),
        "customer_message": initial_state.get("customer_message"),
        "whatsapp_message_id": initial_state.get("whatsapp_message_id"),
        "llm_reply": None,
        "recommended_services": [],
        "discovered_companies": [],
        "followup_draft": None,
        "activities": [],
        "status": "started",
        "errors": []
    }

    logger.info("Executing LeadPilot AI LangGraph Workflow...")
    final_state = await leadpilot_workflow.ainvoke(state_input)
    return final_state
