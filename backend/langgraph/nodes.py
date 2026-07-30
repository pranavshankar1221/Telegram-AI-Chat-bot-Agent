import asyncio
import logging
from typing import Dict, Any

from backend.langgraph.state import AgentState
from backend.agents.lead_discovery_agent import LeadDiscoveryAgent
from backend.agents.crm_agent import CRMAgent
from backend.agents.whatsapp_agent import WhatsAppConversationAgent
from backend.agents.followup_agent import FollowupAgent

logger = logging.getLogger("langgraph_nodes")

# Initialize Agent Instances
discovery_agent = LeadDiscoveryAgent()
crm_agent = CRMAgent()
whatsapp_agent = WhatsAppConversationAgent()
followup_agent = FollowupAgent()


def discovery_node(state: AgentState) -> AgentState:
    """Node 1: Autonomous Lead Discovery Agent"""
    query = state.get("query")
    if not query:
        return state

    logger.info(f"[LangGraph Node: Discovery] Executing search for '{query}'")
    res = discovery_agent.run(query=query, industry=state.get("industry"))
    
    companies = res.get("companies", [])
    activities = state.get("activities", [])
    activities.append(f"Discovered {len(companies)} targets via query '{query}'")
    
    return {
        **state,
        "discovered_companies": companies,
        "activities": activities,
        "status": "discovery_completed"
    }


def crm_storage_node(state: AgentState) -> AgentState:
    """Node 2: CRM Storage Agent"""
    companies = state.get("discovered_companies", [])
    if not companies and state.get("company_name") and state.get("phone"):
        # Ingest single lead if provided directly
        company = crm_agent.create_lead({
            "name": state["company_name"],
            "phone": state["phone"],
            "email": state.get("email", ""),
            "industry": state.get("industry", "General"),
            "current_stage": "New"
        })
        companies = [company]

    activities = state.get("activities", [])
    activities.append(f"Saved {len(companies)} companies into CRM database.")

    # Select primary target company for subsequent workflow steps
    primary = companies[0] if companies else None
    
    return {
        **state,
        "company_id": primary.get("id") if primary else state.get("company_id"),
        "company_name": primary.get("name") if primary else state.get("company_name"),
        "phone": primary.get("phone") if primary else state.get("phone"),
        "current_stage": primary.get("current_stage") if primary else state.get("current_stage", "New"),
        "activities": activities,
        "status": "crm_stored"
    }


async def whatsapp_conversation_node(state: AgentState) -> AgentState:
    """Node 3: WhatsApp Conversation Agent (Primary LLM)"""
    customer_msg = state.get("customer_message")
    phone = state.get("phone")
    company_name = state.get("company_name", "Lead Target")

    if not customer_msg or not phone:
        # Default introductory outreach if no message provided yet
        customer_msg = "Hello, tell me about your digital marketing services."

    res = await whatsapp_agent.process_incoming_message(
        sender_phone=phone,
        sender_name=company_name,
        message_text=customer_msg,
        whatsapp_message_id=state.get("whatsapp_message_id", "")
    )

    activities = state.get("activities", [])
    activities.append(f"WhatsApp LLM replied to {company_name}: '{res['reply'][:60]}...'")

    return {
        **state,
        "company_id": res["company_id"],
        "llm_reply": res["reply"],
        "current_stage": res["new_stage"],
        "recommended_services": res["recommended_services"],
        "activities": activities,
        "status": "whatsapp_replied"
    }


def lead_qualification_node(state: AgentState) -> AgentState:
    """Node 4: Lead Qualification Node"""
    stage = state.get("current_stage", "New")
    score = state.get("lead_score", 50)
    
    # Calculate updated score based on stage evolution
    stage_boost = {
        "New": 0,
        "Contacted": 10,
        "Interested": 25,
        "Meeting Scheduled": 35,
        "Proposal Sent": 40,
        "Won": 50,
        "Lost": -30
    }
    
    new_score = min(100, max(0, score + stage_boost.get(stage, 0)))
    activities = state.get("activities", [])
    activities.append(f"Qualified lead score updated to {new_score}/100 based on stage '{stage}'")

    return {
        **state,
        "lead_score": new_score,
        "activities": activities,
        "status": "qualified"
    }


def followup_scheduling_node(state: AgentState) -> AgentState:
    """Node 5: Follow-up Scheduling Node"""
    stage = state.get("current_stage")
    company_id = state.get("company_id")

    if company_id and stage in ["New", "Contacted", "Interested"]:
        res = followup_agent.scan_and_schedule()
        activities = state.get("activities", [])
        activities.append(f"Follow-up Agent created automated re-engagement draft for company {company_id}.")
        return {
            **state,
            "activities": activities,
            "status": "followup_scheduled"
        }

    return state
