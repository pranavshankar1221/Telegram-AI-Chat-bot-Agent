import datetime
import sqlite3
import json
import os
from typing import List, Optional, Dict, Any

from backend.config.main import settings
from backend.database.models import Base

# Async / Sync SQLite Fallback helper
DB_PATH = getattr(settings, "SQLITE_DB_PATH", "./leadpilot.db")

def init_db():
    """Synchronously initialize SQLite database tables if not created."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Companies
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS companies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        domain TEXT,
        industry TEXT,
        website TEXT,
        phone TEXT,
        email TEXT,
        decision_maker TEXT,
        lead_score INTEGER DEFAULT 50,
        current_stage TEXT DEFAULT 'New',
        assigned_employee TEXT DEFAULT 'AI Agent',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Contacts
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        title TEXT,
        email TEXT,
        phone TEXT,
        is_primary BOOLEAN DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
    )
    """)
    
    # Conversations
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER NOT NULL,
        channel TEXT DEFAULT 'whatsapp',
        status TEXT DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
    )
    """)

    # Messages
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id INTEGER NOT NULL,
        sender TEXT NOT NULL,
        content TEXT NOT NULL,
        media_url TEXT,
        message_type TEXT DEFAULT 'text',
        is_read BOOLEAN DEFAULT 0,
        whatsapp_message_id TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
    )
    """)

    # Lead Status History
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS lead_status (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER NOT NULL,
        stage TEXT NOT NULL,
        reason TEXT,
        updated_by TEXT DEFAULT 'System',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
    )
    """)

    # Followups
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS followups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER NOT NULL,
        scheduled_at TIMESTAMP NOT NULL,
        status TEXT DEFAULT 'pending',
        message_draft TEXT,
        attempts INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
    )
    """)

    # Activities
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS activities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER NOT NULL,
        activity_type TEXT NOT NULL,
        description TEXT NOT NULL,
        actor TEXT DEFAULT 'AI Agent',
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()

# Auto init on module import
init_db()


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


class CRUD:
    @staticmethod
    def create_company(data: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        now = datetime.datetime.utcnow().isoformat()
        
        cursor.execute("""
            INSERT INTO companies (name, domain, industry, website, phone, email, decision_maker, lead_score, current_stage, assigned_employee, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("name"),
            data.get("domain", ""),
            data.get("industry", "General"),
            data.get("website", ""),
            data.get("phone", ""),
            data.get("email", ""),
            data.get("decision_maker", "Unknown"),
            data.get("lead_score", 50),
            data.get("current_stage", "New"),
            data.get("assigned_employee", "AI Agent"),
            data.get("notes", ""),
            now, now
        ))
        company_id = cursor.lastrowid
        
        # Log activity
        cursor.execute("""
            INSERT INTO activities (company_id, activity_type, description, actor, timestamp)
            VALUES (?, 'lead_discovered', ?, 'Discovery Agent', ?)
        """, (company_id, f"Company '{data.get('name')}' created in CRM with stage 'New'.", now))
        
        conn.commit()
        conn.close()
        return CRUD.get_company(company_id)

    @staticmethod
    def get_company(company_id: int) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM companies WHERE id = ?", (company_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_company_by_phone_or_name(phone: str, name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        if phone:
            cursor.execute("SELECT * FROM companies WHERE phone = ?", (phone,))
            row = cursor.fetchone()
            if row:
                conn.close()
                return dict(row)
        if name:
            cursor.execute("SELECT * FROM companies WHERE name LIKE ?", (f"%{name}%",))
            row = cursor.fetchone()
            if row:
                conn.close()
                return dict(row)
        conn.close()
        return None

    @staticmethod
    def list_companies(search: Optional[str] = None, stage: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        query = "SELECT * FROM companies WHERE 1=1"
        params = []
        
        if search:
            query += " AND (name LIKE ? OR industry LIKE ? OR email LIKE ? OR phone LIKE ?)"
            term = f"%{search}%"
            params.extend([term, term, term, term])
            
        if stage:
            query += " AND current_stage = ?"
            params.append(stage)
            
        query += " ORDER BY updated_at DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def update_company_stage(company_id: int, new_stage: str, actor: str = "AI Agent", reason: str = "") -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        now = datetime.datetime.utcnow().isoformat()
        
        cursor.execute("UPDATE companies SET current_stage = ?, updated_at = ? WHERE id = ?", (new_stage, now, company_id))
        
        cursor.execute("""
            INSERT INTO lead_status (company_id, stage, reason, updated_by, updated_at)
            VALUES (?, ?, ?, ?, ?)
        """, (company_id, new_stage, reason or f"Stage set to {new_stage}", actor, now))

        cursor.execute("""
            INSERT INTO activities (company_id, activity_type, description, actor, timestamp)
            VALUES (?, 'stage_changed', ?, ?, ?)
        """, (company_id, f"Lead stage updated to '{new_stage}'. Reason: {reason}", actor, now))
        
        conn.commit()
        conn.close()
        return CRUD.get_company(company_id)

    @staticmethod
    def get_or_create_conversation(company_id: int, channel: str = "whatsapp") -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM conversations WHERE company_id = ? AND channel = ?", (company_id, channel))
        row = cursor.fetchone()
        
        if row:
            conn.close()
            return dict(row)
            
        now = datetime.datetime.utcnow().isoformat()
        cursor.execute("INSERT INTO conversations (company_id, channel, status, created_at, updated_at) VALUES (?, ?, 'active', ?, ?)", (company_id, channel, now, now))
        conv_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return {"id": conv_id, "company_id": company_id, "channel": channel, "status": "active", "created_at": now, "updated_at": now}

    @staticmethod
    def add_message(conversation_id: int, sender: str, content: str, media_url: str = "", message_type: str = "text", whatsapp_message_id: str = "") -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        now = datetime.datetime.utcnow().isoformat()
        
        cursor.execute("""
            INSERT INTO messages (conversation_id, sender, content, media_url, message_type, whatsapp_message_id, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (conversation_id, sender, content, media_url, message_type, whatsapp_message_id, now))
        msg_id = cursor.lastrowid
        
        # Get company ID
        cursor.execute("SELECT company_id FROM conversations WHERE id = ?", (conversation_id,))
        conv = cursor.fetchone()
        if conv:
            company_id = conv["company_id"]
            act_type = "whatsapp_sent" if sender in ["assistant", "whatsapp_bot"] else "reply_received"
            cursor.execute("""
                INSERT INTO activities (company_id, activity_type, description, actor, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (company_id, act_type, f"[{sender.upper()}]: {content[:100]}", sender, now))

        conn.commit()
        conn.close()
        return {"id": msg_id, "conversation_id": conversation_id, "sender": sender, "content": content, "timestamp": now}

    @staticmethod
    def get_messages(conversation_id: int) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM messages WHERE conversation_id = ? ORDER BY timestamp ASC", (conversation_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_activities(company_id: int) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM activities WHERE company_id = ? ORDER BY timestamp DESC", (company_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def create_followup(company_id: int, scheduled_at: str, message_draft: str) -> Dict[str, Any]:
        conn = get_db_connection()
        cursor = conn.cursor()
        now = datetime.datetime.utcnow().isoformat()
        
        cursor.execute("""
            INSERT INTO followups (company_id, scheduled_at, status, message_draft, attempts, created_at)
            VALUES (?, ?, 'pending', ?, 0, ?)
        """, (company_id, scheduled_at, message_draft, now))
        fid = cursor.lastrowid

        cursor.execute("""
            INSERT INTO activities (company_id, activity_type, description, actor, timestamp)
            VALUES (?, 'followup_scheduled', ?, 'Follow-up Agent', ?)
        """, (company_id, f"Follow-up scheduled for {scheduled_at}. Draft: {message_draft[:80]}...", now))
        
        conn.commit()
        conn.close()
        return {"id": fid, "company_id": company_id, "scheduled_at": scheduled_at, "status": "pending", "message_draft": message_draft}

    @staticmethod
    def list_pending_followups() -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT f.*, c.name as company_name, c.phone as company_phone FROM followups f JOIN companies c ON f.company_id = c.id WHERE f.status = 'pending'")
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]
