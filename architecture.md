# AuraMail AI — System Architecture (Master Project)

## 1. Executive Summary

AuraMail AI is a unified, production-grade, full-stack email management platform. It integrates a modern React-based frontend with a powerful Python backend that handles AI drafting (via Google Gemini) and Gmail API interactions. The platform provides a centralized workspace for triaging, reading, composing, and scheduling emails with built-in AI assistance for drafting and refinement.

---

## 2. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER BROWSER                               │
│  React (Vite) + Vanilla CSS (Pixel-perfect UI)                    │
│  • Sidebar Navigation                                             │
│  • Email List & Filtering                                         │
│  • AI Compose Panel                                               │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            │ REST API (JSON)
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FASTAPI BACKEND (Python)                       │
│  • Endpoint Routing (/api/emails, /api/draft, etc.)               │
│  • Request Validation & Error Handling                            │
└───────────┬──────────────┬──────────────┬──────────────┬────────┘
            │              │              │              │
            ▼              ▼              ▼              ▼
    ┌──────────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐
    │ Draft Machine│ │Gmail Eng.│ │Calendar │ │ Task Logger  │
    │ (Gemini AI)  │ │(Gmail API│ │ Engine  │ │  (JSON Audit)│
    └──────┬───────┘ │  v3)     │ │(Calendar│ └──────┬───────┘
           │         └────┬─────┘ │  v3)    │        │
           │              │       └───┬─────┘        │
           ▼              ▼           ▼              ▼
    ┌──────────────────────────────────────────────────────┐
    │              Google Cloud Services                   │
    │  • Gemini API (drafting, refining, tone change)      │
    │  • Gmail API (read threads, send replies)            │
    └──────────────────────────────────────────────────────┘
```

---

## 3. Technology Stack

### 3.1 Frontend
- **Framework**: React.js with Vite
- **Styling**: Vanilla CSS (Strict adherence to reference design, utilizing modern CSS variables and flexbox/grid)
- **State Management**: React Context or Zustand (for managing selected emails, drafts, and UI state)
- **HTTP Client**: Axios or Fetch API

### 3.2 Backend
- **Framework**: FastAPI (Python)
- **Server**: Uvicorn
- **AI Integration**: `google-generativeai` (Gemini API)
- **Email Integration**: `google-api-python-client` (Gmail API)

---

## 4. Component Specification

### 4.1 Frontend Components (`/frontend`)

- **`AppLayout`**: The main container utilizing CSS Grid to position the Sidebar, Header, Email List, and Compose Panel.
- **`Sidebar`**: Contains navigation (Inbox, Sent, Drafts) and Category filters (Urgent, High Priority). Controls the global filter state.
- **`EmailList`**: Fetches emails from the backend and renders `EmailCard` components.
- **`EmailCard`**: Displays sender, subject, snippet, timestamp, and AI status badges.
- **`ComposePanel`**: The core AI interaction hub. Contains the Gemini prompt input, refinement tools (Make shorter, Change tone), and scheduling functionality.

### 4.2 Backend Services (`/backend`)

- **`main.py`**: The FastAPI application exposing REST routes.
- **`gmail_engine.py`**: Handles Google OAuth and Gmail API calls (fetch threads, send email).
- **`draft_machine.py`**: Interacts with the Gemini API. Enhanced to support prompt-based drafting and targeted refinements.
- **`context_builder.py`**: Injects user persona (`tone_profile.json`) into the LLM prompts to ensure consistent voice.

---

## 5. API Design (REST)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/emails` | `GET` | Fetch list of recent email threads. |
| `/api/emails/{id}` | `GET` | Fetch full details for a specific thread. |
| `/api/emails/send` | `POST` | Send an email (requires thread_id, to, subject, body). |
| `/api/draft/generate` | `POST` | Generate an initial AI draft based on user prompt and thread context. |
| `/api/draft/refine` | `POST` | Refine an existing draft (actions: `shorter`, `professional`, `tone`). |

---

## 6. Security & Safety

- **Local Execution**: All OAuth tokens (`google_token.json`) and API keys (`.env`) are kept strictly local to the backend server.
- **Human-in-the-Loop**: The UI ensures no AI draft is sent without explicit user click/approval.
- **CORS**: FastAPI configured to only accept requests from the local Vite frontend development server during development.

---

## 7. Directory Structure

```text
master project/
├── architecture.md           # This file
├── frontend/                 # Vite + React Application
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   └── src/
│       ├── App.jsx           # Main layout
│       ├── index.css         # Global styles & variables
│       ├── components/       # UI components (Sidebar, ComposePanel, etc.)
│       └── services/         # API integration
└── backend/                  # FastAPI Application
    ├── main.py               # REST API endpoints
    ├── requirements.txt
    ├── .env                  # API keys and config
    ├── core/                 # Existing Python services
    │   ├── gmail_engine.py
    │   ├── draft_machine.py
    │   ├── context_builder.py
    │   └── calendar_engine.py
    └── data/                 # Local JSON storage
        ├── tone_profile.json
        └── past_replies.json
```
