import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Float, JSON
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, index=True)
    domain = Column(String(255), nullable=True, index=True)
    industry = Column(String(100), nullable=True)
    website = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True, index=True)
    email = Column(String(255), nullable=True)
    decision_maker = Column(String(255), nullable=True)
    lead_score = Column(Integer, default=50)  # 0 to 100
    current_stage = Column(String(50), default="New", index=True)  # New, Contacted, Interested, Meeting Scheduled, Proposal Sent, Won, Lost
    assigned_employee = Column(String(100), default="AI Agent")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    contacts = relationship("Contact", back_populates="company", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="company", cascade="all, delete-orphan")
    statuses = relationship("LeadStatus", back_populates="company", cascade="all, delete-orphan")
    followups = relationship("Followup", back_populates="company", cascade="all, delete-orphan")
    activities = relationship("Activity", back_populates="company", cascade="all, delete-orphan")


class Contact(Base):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    title = Column(String(100), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    is_primary = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    company = relationship("Company", back_populates="contacts")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    channel = Column(String(50), default="whatsapp")  # whatsapp, crm_chat
    status = Column(String(50), default="active")  # active, paused, closed, escalated
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    company = relationship("Company", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    sender = Column(String(50), nullable=False)  # customer, user, assistant, whatsapp_bot
    content = Column(Text, nullable=False)
    media_url = Column(String(500), nullable=True)
    message_type = Column(String(50), default="text")  # text, image, document, audio
    is_read = Column(Boolean, default=False)
    whatsapp_message_id = Column(String(255), nullable=True, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class LeadStatus(Base):
    __tablename__ = "lead_status"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    stage = Column(String(50), nullable=False)
    reason = Column(String(255), nullable=True)
    updated_by = Column(String(100), default="System")
    updated_at = Column(DateTime, default=datetime.datetime.utcnow)

    company = relationship("Company", back_populates="statuses")


class Followup(Base):
    __tablename__ = "followups"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    scheduled_at = Column(DateTime, nullable=False)
    status = Column(String(50), default="pending")  # pending, executed, cancelled
    message_draft = Column(Text, nullable=True)
    attempts = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    company = relationship("Company", back_populates="followups")


class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    activity_type = Column(String(100), nullable=False)  # lead_discovered, whatsapp_sent, reply_received, stage_changed, followup_scheduled
    description = Column(Text, nullable=False)
    actor = Column(String(100), default="AI Agent")
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

    company = relationship("Company", back_populates="activities")
