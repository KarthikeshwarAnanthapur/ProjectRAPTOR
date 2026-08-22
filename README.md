# RAPTOR - Tactical Emergency Intelligence Platform

RAPTOR (Tactical Emergency Intelligence and Decision-Support Platform) transforms fragmented, civilian-submitted emergency reports (containing descriptions, coordinates, and attachments) into a structured, verified, and prioritized incident picture to assist human dispatch operators.

---

## Architecture Overview

RAPTOR is designed as a **Modular Monolith** prioritizing execution speed, maintainability, and clean separations of concern:

- **Frontend**: React, Vite, TypeScript, and Tailwind CSS. Map visualization is powered by Leaflet & OpenStreetMap.
- **Backend**: Python 3.12, FastAPI, SQLite database, and SQLAlchemy ORM.
- **AI Services (Stubs/Interfaces)**: Clean service interfaces with modular boundaries are defined under `backend/app/services/` for Vision, Video, Speech, LLM, Verification, RAG, and Recommendation.

---

## Directory Structure

```text
ProjectRAPTOR/
├── backend/
│   ├── app/
│   │   ├── database.py       # SQLite connection & session
│   │   ├── main.py           # FastAPI initialization & routing
│   │   ├── models.py         # SQLAlchemy schemas (Incident, Evidence)
│   │   ├── schemas.py        # Pydantic validation schemas
│   │   ├── routers/          # API Route definitions (incidents, evidence)
│   │   └── services/         # Modular AI service stubs
│   └── uploads/              # Local storage for evidence uploads
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable components (Header, Map, List, Form)
│   │   ├── App.tsx           # Layout, state management & UI routers
│   │   ├── index.css         # Styling directives
│   │   └── main.tsx          # React application root
│   └── package.json          # Node dependencies
├── .env.example              # Template configuration
└── README.md                 # System overview and setup instructions
```

---

## Setup & Startup Instructions

### 1. Prerequisites
- Python 3.12+ installed
- Node.js (v18+) and npm installed

### 2. Backend Startup
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```
3. Install required packages:
   ```bash
   pip install fastapi uvicorn sqlalchemy pydantic python-multipart pydantic-settings python-dotenv aiofiles
   ```
4. Start the FastAPI development server:
   ```bash
   python -m uvicorn app.main:app --reload --port 8000
   ```
   *The backend will run on `http://127.0.0.1:8000`. The SQLite database `raptor.db` is automatically created on start.*

### 3. Frontend Startup
1. Open a new terminal window and navigate to the frontend folder:
   ```bash
   cd frontend
   ```
2. Install npm dependencies:
   ```bash
   npm install
   ```
3. Launch the Vite development server:
   ```bash
   npm run dev
   ```
   *The React dashboard will run on `http://localhost:5173`.*

---

## API Documentation

- **`POST /api/incidents`**: Register a new emergency incident report.
- **`GET /api/incidents`**: Retrieve list of all incidents in reverse chronological order.
- **`GET /api/incidents/{id}`**: Retrieve detailed report of a single incident.
- **`POST /api/incidents/{id}/evidence`**: Upload and associate files (images, videos, audio, text) to an incident.
- **`GET /api/incidents/{id}/evidence`**: Retrieve all evidence files associated with an incident.

---

## Phase 1 Limitations & Future Scope

### Current Limitations
- **AI Mock/Stubs**: AI services for speech transcription, object detection, and LLM reasoning are mocked as stubs.
- **Single-User/Local**: Standard SQLite and local filesystem storage. No authentication layers.

### Next AI Agent Hand-Off Tasks
1. **AI Integration**: Replace stubs under `backend/app/services/` with real SDK calls:
   - Integrate Groq API (e.g. LLaMA 3 via Groq) for text reasoning and classification.
   - Integrate speech-to-text (e.g. Whisper) to transcribe emergency calls.
2. **Vector DB (RAG)**: Connect `rag_service.py` to a vector DB (e.g. Chroma/Qdrant) to index emergency response manuals.
3. **Database Migrations**: Add Alembic migration support as models evolve.
