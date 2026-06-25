# AI Customer Support Refund Agent

A full-stack web application where customers chat or speak with an AI Refund Agent. The agent analyzes CRM data, refund policies (via RAG), and uploaded evidence before approving or denying refund requests. Administrators monitor real-time reasoning logs over WebSocket.

## Features

- **Customer Portal** – Text chat, voice chat, evidence upload, refund history
- **Conversational Agent** – Step-by-step validation (one check per message), not a single batch decision
- **Voice AI** – Groq Whisper STT → Agent → ElevenLabs TTS (with evidence upload on voice page)
- **Admin Dashboard** – Stats, live logs, search/filter refunds
- **RAG Pipeline** – ChromaDB + `sentence-transformers/all-MiniLM-L6-v2`
- **25 Policy Documents** – Comprehensive rules for every refund scenario
- **WebSocket Logs** – Real-time agent reasoning broadcast to admin UI

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Frontend | React, Vite, Tailwind CSS v4 (`@tailwindcss/vite`), Axios, React Router, React Query, Lucide |
| Backend | FastAPI, LangChain, LangGraph nodes, Groq LLM, Pydantic, WebSockets |
| Databases | MongoDB, ChromaDB (local `./chroma_db`) |
| Voice | Groq Whisper STT, ElevenLabs TTS |

## Quick Start

### Prerequisites

- Python 3.11+, Node.js 20+
- **MongoDB running** on `localhost:27017` (required for login, CRM, sessions)

### 1. Configure environment

```bash
cp .env.example .env
```

Edit **`.env`** at the project root (not `.env.example`) with your real keys:

- `GROQ_API_KEY` – LLM + speech-to-text
- `ELEVENLABS_API_KEY` – text-to-speech for voice replies
- `ELEVENLABS_VOICE_ID` – optional voice ID

> **Important:** The app reads `.env` only. Never put real API keys in `.env.example`.

### 2. Start backend (required before frontend login)

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Wait until you see `Application started` in the terminal.

ChromaDB persists to `backend/chroma_db/`. Policy files in `backend/data/policies/` are indexed on startup.

### 3. Start frontend

In a **second terminal**:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 · API docs: http://localhost:8000/docs

The Vite dev server proxies `/api` and `/ws` to `http://localhost:8000`. If the backend is not running, login will fail with **Invalid email or password** and the terminal will show `ECONNREFUSED` — start the backend first.

### Optional: Docker

```bash
docker compose up --build
```

## Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@refundagent.com | admin123 |
| Customer | customer@example.com | customer123 |

## Demo Order IDs

Use `ORD1001` through `ORD1015`:

| Order | Scenario | Expected |
|-------|----------|----------|
| ORD1001 | Damaged Product + Evidence | Approved |
| ORD1002 | Wrong Product | Approved |
| ORD1006 | Changed Mind | Denied |
| ORD1007 | Expired Window | Denied |
| ORD1008 | Digital Product | Denied |
| ORD1010 | Damaged, No Evidence | Denied |

## How the Agent Works

### Conversation flow (customer starts first)

1. Enter order ID → static welcome message (no agent API call yet)
2. **Customer** sends first message or speaks into the mic
3. Agent runs **one validation step per turn**:
   - Order lookup → Policy retrieval → Eligibility → Evidence → Decision
4. Agent replies conversationally between each step

### Voice pipeline

```
Microphone → Groq Whisper (STT) → Conversational Agent → ElevenLabs (TTS) → Speaker
```

Voice page includes **Upload Evidence** for photos/video. After upload, the agent verifies and replies by voice.

### Text chat

Optional **Voice On/Off** toggle plays agent replies via TTS in the chat UI.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | Authenticate |
| POST | `/api/chat` | Text chat (`with_tts` optional) |
| POST | `/api/voice-chat` | Voice: STT → agent → TTS (multipart audio) |
| POST | `/api/voice-speak` | Agent → TTS only (greeting follow-up, post-upload) |
| POST | `/api/refund-request` | Submit refund request |
| POST | `/api/upload-evidence` | Upload proof (`session_id` optional) |
| GET | `/api/customer/{order_id}` | Customer CRM lookup |
| GET | `/api/refunds` | List refunds (filter/search) |
| GET | `/api/dashboard/stats` | Admin statistics |
| GET | `/api/logs` | Agent reasoning logs |
| WS | `/ws/logs` | Real-time log stream |

## Refund Rules

1. Refund allowed within 15 days (20 for Premium)
2. Damaged, wrong, defective, missing item, late delivery – eligible
3. Digital products – not refundable
4. Changed mind – denied
5. Damage claims require evidence

Configurable via `REFUND_WINDOW_DAYS` and `PREMIUM_EXTRA_DAYS` in `.env`.

## Project Structure

```
CustomerSupportAI/
├── .env                    # Your secrets (gitignored)
├── .env.example            # Template only — placeholders
├── backend/
│   ├── app/
│   │   ├── agents/         # Conversational agent + session store
│   │   ├── nodes/          # Validation node implementations
│   │   ├── tools/          # CRM, RAG, TTS, decisions
│   │   ├── rag/            # ChromaDB vector store
│   │   ├── database/       # MongoDB + 15 seed customers
│   │   ├── routes/         # API endpoints
│   │   └── websocket/      # Live log broadcast
│   ├── data/policies/      # 25 RAG policy markdown files
│   └── chroma_db/          # ChromaDB persist dir (auto-created)
├── frontend/
│   └── src/
│       ├── pages/          # Login, Chat, Voice, Admin, Refunds
│       ├── components/     # Chat bubbles, voice recorder, logs
│       └── services/       # API client
└── docker-compose.yml
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `GROQ_API_KEY` | LLM + Whisper STT |
| `ELEVENLABS_API_KEY` | TTS for voice replies |
| `ELEVENLABS_VOICE_ID` | ElevenLabs voice ID |
| `MONGODB_URI` | Default `mongodb://localhost:27017` |
| `JWT_SECRET` | Auth token signing |
| `CHROMA_PERSIST_DIR` | Default `./chroma_db` |
| `REFUND_WINDOW_DAYS` | Default `15` |
| `PREMIUM_EXTRA_DAYS` | Default `5` |

## Troubleshooting

### Login shows "Invalid email or password"

1. **Backend not running** – Start uvicorn on port 8000 first
2. **MongoDB not running** – Start MongoDB service; backend needs it for startup
3. **Wrong credentials** – Use demo accounts above
4. **Vite proxy error `ECONNREFUSED`** – Backend is down; frontend cannot reach `/api/auth/login`

### Voice not speaking

- Set `ELEVENLABS_API_KEY` in `.env` (project root), restart backend
- Check backend logs for `ElevenLabs API key not configured`

### ChromaDB / policies

```bash
pip install chromadb
```

Delete `backend/chroma_db/` to force re-index after adding policy files.

### bcrypt warning on startup

Harmless passlib/bcrypt version warning on Windows; login still works.

## Work Flow

Customer
   ↓
React Frontend
   ↓
FastAPI
   ↓
LangGraph Agent
 ├─ CRM Tool
 ├─ RAG Tool
 ├─ Evidence Tool
 ├─ Fraud Tool
 └─ Decision Tool
   ↓
MongoDB
ChromaDB
WebSocket Logs


## One Thing I want to add

"processes or denies e-commerce refunds using tools and policy validation"

Add a visible tool-calling workflow.

Example:

Agent
 ├── CRM Tool
 ├── Policy Retrieval Tool
 ├── Evidence Tool
 └── Decision Tool

And show it in admin logs:

[10:01:12]
CRM Tool Called

[10:01:13]
Customer Found

[10:01:15]
Policy Retrieved

[10:01:16]
Refund Eligible

[10:01:18]
Decision: Approved

This demonstrates true agent behavior rather than a simple chatbot.

## License

MIT
