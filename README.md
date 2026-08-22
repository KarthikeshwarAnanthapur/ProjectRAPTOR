# RAPTOR — Tactical Emergency Intelligence & Decision-Support Platform

RAPTOR is an AI-powered emergency management and decision-support prototype. It transforms fragmented civilian hazard reports and multimedia feeds into a verified, structured, and explainable emergency dashboard to assist human dispatch operators.

---

## 1. Problem Statement
Emergency response systems suffer from fragmented communications:
- Inconsistent report data from civilian callers.
- Unverified reports resulting in locked assets (false alarms) or delayed dispatches (catastrophic safety escalations).
- Manual lookup of standard operating procedures (SOPs) during high-pressure crises.

## 2. RAPTOR Solution
RAPTOR automates:
1. **Multimodal Perception**: Parses incoming text description, images (using local HOG/YOLO object models), and transcribes audios.
2. **Dynamic Verification & Confidence Engines**: Cross-references textual descriptions against multimedia object counts to confirm scene status, flagging contradictions.
3. **Automated Risk Engine**: Classifies severity and dispatch priority codes (P1, P2, P3) based on life safety risks (trapped civilians, fire/smoke presence).
4. **Retrieval-Augmented Generation (RAG)**: Dynamically retrieves relevant emergency manuals and synthesizes clear, source-annotated Suggested Response considerations.

---

## 3. Architecture & Intelligence Pipeline

```
       [ civilian report / drone feeds / multimedia ]
                            ↓
                    [ Perception Engine ]
              ( HOG/OpenCV + Audio Transcription )
                            ↓
                  [ Structured Evidence ]
             ( counts of people / fire / smoke )
                            ↓
                  [ Verification Engine ]
            ( supported vs conflicting checks )
                            ↓
                   [ Risk Assessment ]
         ( severity level + priority P1/P2/P3 )
                            ↓
                   [ RAG Vector Search ]
              ( TF-IDF fallback / similarity )
                            ↓
                 [ LLM Grounded Synthesis ]
          ( prompt synthesis + source tracing )
                            ↓
              [ Human Operator Dashboard UI ]
```

---

## 4. Technology Stack
- **Frontend**: React (TypeScript), Vite, Tailwind CSS, Lucide Icons, Leaflet Maps.
- **Backend**: FastAPI (Python), SQLite (SQLAlchemy ORM), Uvicorn.
- **Computer Vision**: OpenCV (HOG descriptor & Haar Cascade classifiers).
- **RAG & NLP Vector Retrieval**: Term-Frequency Inverse-Document-Frequency (TF-IDF) & Cosine Similarity vector search.
- **LLM Synthesis**: LLaMA 3 (via Groq Cloud API) with a zero-dependency Mock provider fallback.

---

## 5. Controlled Demo Mode
To ensure RAPTOR runs reliably during evaluations (even in offline environments or Groq API rate-limiting), we created **Controlled Demo Mode**:
- When creating an incident, check the **Controlled Demo Mode** toggle.
- The pipeline intercepts the request and injects high-fidelity pre-formulated tactical datasets for testing:
  - **Scenario 1 — Building Fire**: Multi-storey structural fire, 13 people, fire/smoke = True, trapped = True, confidence = 91%, priority = P1, verification = SUPPORTED.
  - **Scenario 2 — Road Accident**: Highway collision, 2 vehicles, 3 people, fire/smoke = False, trapped = False, severity = HIGH, priority = P2, verification = SUPPORTED.
  - **Scenario 3 — Conflicting Report**: Text claims 100 people trapped in fire, but image shows only 13 people and no flames. Verification = CONFLICTING, Confidence = 25% (penalized), priority = P1.

---

## 6. Installation & Quickstart

### Prerequisites
- Python 3.10+
- Node.js 18+

### Setup Env
1. Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_key_here
```

### Running the Backend
1. Initialize virtual environment and install dependencies:
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
```
2. Start Uvicorn:
```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000 --reload
```

### Seeding Test Scenarios
In a separate terminal, seed the database with the hackathon demo scenarios:
```powershell
cd backend/app
..\..\.venv\Scripts\python.exe seed_scenarios.py
```

### Running the Frontend
1. Install dependencies:
```bash
cd frontend
npm install
```
2. Start dev server:
```bash
npm run dev
```
3. Open browser to `http://localhost:5173`.

---

## 7. Docker Compose Quickstart (Container Deployment)
To launch the entire RAPTOR platform (Frontend, Backend, Database) in Docker with a single command:
1. Ensure Docker is running.
2. Build and start containers:
```bash
docker compose up --build
```
3. Access the React dashboard at `http://localhost:5173` and the backend Swagger docs at `http://localhost:8000/docs`.
4. (Optional) Run the database seeding scenario script inside the running backend container:
```bash
docker compose exec backend python app/seed_scenarios.py
```

---

## 7. Recommended Hackathon Presentation Flow (3-5 Mins)
1. **Explain Concept**: Open dashboard and present the active map and priority queue.
2. **Submit Incident**: Click `Create Incident`, enable **Controlled Demo Mode**, select `Fire / Explosion`, set coordinates to London, and describe: *"Urgent! 100 people trapped in major chemical explosion and fire at Block B."*
3. **Submit**: Click `Submit Dispatch Call`.
4. **Demonstrate Conflict**: Click the newly registered report. Show the evaluator how RAPTOR automatically reduces confidence to `25%` and flags a `CONFLICTING` warning alert because civilian claims (100 people, fire) conflict with drone sensor feeds (13 people, no flames).
5. **Demonstrate RAG**: Show the RAG Decision Support card, detailing the retrieved building fire/evacuation protocols, relevance percentages, and source-annotated Suggested Response recommendations.
