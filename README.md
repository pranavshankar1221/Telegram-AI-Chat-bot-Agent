# LeadPilot AI

> **AI-Powered Client Acquisition CRM & WhatsApp Lead Generation System for Digital Marketing Companies**

LeadPilot AI is an enterprise-grade, autonomous client acquisition platform. It replaces manual lead searching, spreadsheet tracking, and manual follow-ups with a 4-agent LangGraph workflow integrated directly with Meta WhatsApp Cloud API and Google Gemini 2.5 Flash LLM.

---

## Key Features

- **ChatGPT-Style 3-Pane Interface**: Dark neutral theme designed after Linear, Cursor, and OpenAI.
- **4 Autonomous AI Agents**:
  1. **Lead Discovery Agent**: Searches target companies, parses contact info, calculates lead scores (0–100), and auto-ingests records.
  2. **CRM Agent**: Manages lead stage transitions (`New`, `Contacted`, `Interested`, `Meeting Scheduled`, `Proposal Sent`, `Won`, `Lost`), stores notes, logs activity feeds.
  3. **WhatsApp Conversation Agent (Primary LLM)**: Handles incoming WhatsApp chats, recommends digital marketing services, qualifies leads, updates CRM stages automatically.
  4. **Follow-up Agent**: Identifies cold/inactive leads, drafts personalized WhatsApp outreach copy, schedules follow-ups.
- **LangGraph Workflow**: Sequential node architecture (`Discovery` → `CRM Storage` → `WhatsApp Conversation` → `Qualification` → `Follow-up Scheduling`).
- **Meta WhatsApp Cloud API Integration**: Direct `/webhook` challenge verification, live message listener, and interactive Webhook Simulator.

---

## Supported Digital Marketing Services
- **SEO** (Search Engine Optimization)
- **SEM** (Search Engine Marketing / Google Ads)
- **SMM** (Social Media Marketing)
- **Shopify** (Store Setup & Optimization)
- **Amazon Advertising**
- **E-commerce Solutions**
- **Web Development**
- **Custom Portal Development**
- **E-learning Platforms**
- **Zoho Partner Services**

---

## Quick Start

### 1. Local Development
```bash
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Start FastAPI application
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
Open **`http://localhost:8000`** in your browser to access the LeadPilot AI Control Dashboard & WhatsApp Simulator.

### 2. Docker Deployment
```bash
docker-compose up --build -d
```

---

## Environment Variables (.env)
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
WHATSAPP_TOKEN=your_meta_whatsapp_token
WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id
WHATSAPP_VERIFY_TOKEN=leadpilot_verify_token_2026
DATABASE_URL=sqlite+aiosqlite:///./leadpilot.db
```

---

## API Endpoints Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves Dark Theme Dashboard & WhatsApp Chat |
| `GET` | `/api/companies` | List & filter CRM leads |
| `POST` | `/api/companies` | Create new company record |
| `PATCH` | `/api/companies/{id}/stage` | Update company lead stage |
| `GET` | `/api/companies/export/csv` | Export CRM dataset to CSV |
| `GET` | `/api/whatsapp/webhook` | Meta WhatsApp webhook verification |
| `POST` | `/api/whatsapp/webhook` | Receive WhatsApp customer messages |
| `POST` | `/api/whatsapp/simulate` | Interactive WhatsApp message test |
| `POST` | `/api/discovery/pipeline` | Execute full LangGraph agent workflow |
| `POST` | `/api/followups/scan` | Trigger inactive lead follow-up scanner |
