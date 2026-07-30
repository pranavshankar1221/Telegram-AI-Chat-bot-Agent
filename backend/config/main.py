import os
from typing import Optional

try:
    from pydantic_settings import BaseSettings
    class Settings(BaseSettings):
        PROJECT_NAME: str = "LeadPilot AI"
        PROJECT_VERSION: str = "1.0.0"
        API_PREFIX: str = "/api"
        
        # Database
        DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./leadpilot.db")
        SQLITE_DB_PATH: str = os.getenv("SQLITE_DB_PATH", "./leadpilot.db")
        
        # AI / LLM
        GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
        GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        
        # WhatsApp Cloud API
        WHATSAPP_TOKEN: str = os.getenv("WHATSAPP_TOKEN", "")
        WHATSAPP_PHONE_NUMBER_ID: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
        WHATSAPP_VERIFY_TOKEN: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "leadpilot_verify_token_2026")
        WHATSAPP_API_VERSION: str = os.getenv("WHATSAPP_API_VERSION", "v18.0")
        
        # Application Settings
        SERVICES_OFFERED: list[str] = [
            "SEO",
            "SEM",
            "SMM",
            "Shopify",
            "Amazon Advertising",
            "E-commerce",
            "Web Development",
            "Custom Portal Development",
            "E-learning",
            "Zoho Partner"
        ]
        
        LEAD_STAGES: list[str] = [
            "New",
            "Contacted",
            "Interested",
            "Meeting Scheduled",
            "Proposal Sent",
            "Won",
            "Lost"
        ]
        
        class Config:
            env_file = ".env"
            extra = "ignore"

    settings = Settings()

except Exception:
    # Standalone Fallback Class if pydantic_settings is not installed yet
    class FallbackSettings:
        PROJECT_NAME: str = "LeadPilot AI"
        PROJECT_VERSION: str = "1.0.0"
        API_PREFIX: str = "/api"
        DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./leadpilot.db")
        SQLITE_DB_PATH: str = os.getenv("SQLITE_DB_PATH", "./leadpilot.db")
        GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
        GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        WHATSAPP_TOKEN: str = os.getenv("WHATSAPP_TOKEN", "")
        WHATSAPP_PHONE_NUMBER_ID: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
        WHATSAPP_VERIFY_TOKEN: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "leadpilot_verify_token_2026")
        WHATSAPP_API_VERSION: str = os.getenv("WHATSAPP_API_VERSION", "v18.0")
        SERVICES_OFFERED: list[str] = [
            "SEO", "SEM", "SMM", "Shopify", "Amazon Advertising", 
            "E-commerce", "Web Development", "Custom Portal Development", 
            "E-learning", "Zoho Partner"
        ]
        LEAD_STAGES: list[str] = [
            "New", "Contacted", "Interested", "Meeting Scheduled", 
            "Proposal Sent", "Won", "Lost"
        ]

    settings = FallbackSettings()
