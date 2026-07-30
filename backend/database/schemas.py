from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# --- Company Schemas ---
class CompanyBase(BaseModel):
    name: str
    domain: Optional[str] = None
    industry: Optional[str] = None
    website: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    decision_maker: Optional[str] = None
    lead_score: Optional[int] = 50
    current_stage: Optional[str] = "New"
    assigned_employee: Optional[str] = "AI Agent"
    notes: Optional[str] = None

class CompanyCreate(CompanyBase):
    pass

class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    domain: Optional[str] = None
    industry: Optional[str] = None
    website: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    decision_maker: Optional[str] = None
    lead_score: Optional[int] = None
    current_stage: Optional[str] = None
    assigned_employee: Optional[str] = None
    notes: Optional[str] = None

class CompanyResponse(CompanyBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Contact Schemas ---
class ContactBase(BaseModel):
    name: str
    title: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    is_primary: Optional[bool] = False

class ContactCreate(ContactBase):
    company_id: int

class ContactResponse(ContactBase):
    id: int
    company_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Message & Conversation Schemas ---
class MessageCreate(BaseModel):
    conversation_id: int
    sender: str
    content: str
    media_url: Optional[str] = None
    message_type: Optional[str] = "text"
    whatsapp_message_id: Optional[str] = None

class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender: str
    content: str
    media_url: Optional[str] = None
    message_type: str
    is_read: bool
    timestamp: datetime

    class Config:
        from_attributes = True

class ConversationResponse(BaseModel):
    id: int
    company_id: int
    channel: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- Followup & Activity Schemas ---
class FollowupCreate(BaseModel):
    company_id: int
    scheduled_at: datetime
    message_draft: Optional[str] = None

class FollowupResponse(BaseModel):
    id: int
    company_id: int
    scheduled_at: datetime
    status: str
    message_draft: Optional[str]
    attempts: int
    created_at: datetime

    class Config:
        from_attributes = True

class ActivityResponse(BaseModel):
    id: int
    company_id: int
    activity_type: str
    description: str
    actor: str
    timestamp: datetime

    class Config:
        from_attributes = True


# --- WhatsApp Webhook Schemas ---
class WhatsAppSimulateRequest(BaseModel):
    phone: str
    company_name: Optional[str] = None
    message: str

class DiscoveryRequest(BaseModel):
    query: str
    industry: Optional[str] = None
    location: Optional[str] = None
    limit: Optional[int] = 5
