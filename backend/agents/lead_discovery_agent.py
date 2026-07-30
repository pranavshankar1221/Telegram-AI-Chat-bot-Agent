import logging
from typing import Dict, Any, List
from backend.services.search import LeadDiscoveryService
from backend.database.crud import CRUD

logger = logging.getLogger("lead_discovery_agent")

class LeadDiscoveryAgent:
    def __init__(self, name: str = "Lead Discovery Agent"):
        self.name = name

    def run(self, query: str, industry: str = None, location: str = None, limit: int = 5) -> Dict[str, Any]:
        """
        Executes autonomous lead discovery:
        1. Searches target companies based on criteria
        2. Extracts domain, email, phone, decision maker
        3. Classifies industry & computes lead score
        4. Ingests discovered companies into CRM database
        """
        logger.info(f"[{self.name}] Running lead search for query: '{query}'")
        
        discovered_targets = LeadDiscoveryService.search_and_enrich_leads(
            query=query,
            industry=industry,
            location=location,
            limit=limit
        )

        ingested_companies = []
        for target in discovered_targets:
            # Check if company already exists in CRM
            existing = CRUD.get_company_by_phone_or_name(phone=target.get("phone"), name=target.get("name"))
            if not existing:
                new_company = CRUD.create_company(target)
                ingested_companies.append(new_company)
            else:
                ingested_companies.append(existing)

        summary_msg = f"Discovered {len(discovered_targets)} company targets. Successfully ingested {len(ingested_companies)} companies into CRM."
        
        return {
            "agent": self.name,
            "status": "success",
            "query": query,
            "count": len(ingested_companies),
            "companies": ingested_companies,
            "summary": summary_msg
        }
