# RAPTOR — Tactical Emergency Intelligence & Decision-Support Platform

> **RocketRide Buildathon 5-Line Quickstart Summary:**
> 1. **What it does**: RAPTOR ingests multimodal emergency feeds (text, images, audio) into a load-bearing RocketRide `.pipe` triage pipeline with RAG decision support, confidence validators, and a human-in-the-loop sign-off gate.
> 2. **Setup Env**: Copy `.env.example` to `.env` (configured with standard `ROCKETRIDE_*` secrets).
> 3. **Run Backend**: `cd backend && ..\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000 --reload`
> 4. **Run Frontend**: `cd frontend && npm run dev` (Access dashboard at `http://localhost:5173`).
> 5. **Run Batch Pipeline**: Execute `python backend/app/test_batch_runner.py` or `POST /api/incidents/batch` to inspect record counts, wall-clock timing, and per-run cost telemetry.

---

## 1. RocketRide Buildathon Compliance & Architecture

RAPTOR is powered by a load-bearing **RocketRide AI Pipeline** defined in [`raptor_pipeline.pipe`](file:///e:/RAPTOR/ProjectRAPTOR/raptor_pipeline.pipe).

### RocketRide `.pipe` Canvas Specification
The pipeline connects multimodal perception agents, automated evidence verification, RAG knowledge retrieval, LLM triage synthesis, and a Human-in-the-Loop gate:
- `webhook` (`in`): Receives raw incident payload (text description, image/video URLs, audio clips).
- `vision_multimodal` (`vision_agent`): Object detection (people, fire, smoke, vehicles).
- `speech_transcription` (`speech_agent`): Field audio transcription.
- `evidence_validator` (`verification_agent`): Cross-references civilian claims against sensor findings.
- `sop_vector_search` (`rag_agent`): Retrieves relevant emergency operating procedures.
- `llm_openai` (`llm_triage`): Synthesizes tactical dispatch recommendations.
- `human_approval_gate` (`human_gate`): Enforces human sign-off when confidence score < 70% or conflicting evidence exists.
- `response` (`out`): Emits structured tactical dispatch payload.

### Python SDK Integration (`RocketRideClient`)
The backend service integrates `RocketRideClient` per section 6 of the RocketRide documentation, calling `connect`, `use()`, `send()`, and mandatory `terminate(token)` inside a `finally` block:
```python
from rocketride import RocketRideClient

async with RocketRideClient(uri=os.environ['ROCKETRIDE_URI'], auth=os.environ['ROCKETRIDE_APIKEY']) as client:
    result = await client.use(filepath='raptor_pipeline.pipe')
    token = result['token']
    try:
        out = await client.send(token, payload, mimetype='application/json')
    finally:
        await client.terminate(token)  # Mandatory lifecycle cleanup
```

### Batch Processing & Telemetry
- **Record Count & Wall-Clock Timing**: The batch engine processes thousands of incoming incident reports, outputting total records, wall-clock execution time (sec), average throughput, and total tokens.
- **Cost Estimate per Run**: Tracks cost metrics per execution (~$0.0002–$0.0003 per triage run on API / $0.00 on local Ollama).

---

## 2. Problem Statement
Emergency response systems suffer from fragmented communications:
- Inconsistent report data from civilian callers.
- Unverified reports resulting in locked assets (false alarms) or delayed dispatches (catastrophic safety escalations).
- Manual lookup of standard operating procedures (SOPs) during high-pressure crises.

---

## 3. RAPTOR Solution
RAPTOR automates:
1. **Multimodal Perception**: Parses incoming text description, images (using local HOG/YOLO object models), and transcribes audios.
2. **Dynamic Verification & Confidence Engines**: Cross-references textual descriptions against multimedia object counts to confirm scene status, flagging contradictions.
3. **Automated Risk Engine**: Classifies severity and dispatch priority codes (P1, P2, P3) based on life safety risks (trapped civilians, fire/smoke presence).
4. **Retrieval-Augmented Generation (RAG)**: Dynamically retrieves relevant emergency manuals and synthesizes clear, source-annotated Suggested Response considerations.
5. **Human Gate Oversight**: Automatically flags low-confidence (<70%) or conflicting claims for mandatory human operator sign-off before dispatch execution.

---

## 4. Controlled Demo Mode
To ensure RAPTOR runs reliably during evaluations, we created **Controlled Demo Mode**:
- When creating an incident, check the **Controlled Demo Mode** toggle.
- Scenario 1 — Building Fire: Multi-storey structural fire, 13 people, fire/smoke = True, trapped = True, confidence = 91%, priority = P1, verification = SUPPORTED.
- Scenario 2 — Road Accident: Highway collision, 2 vehicles, 3 people, fire/smoke = False, trapped = False, severity = HIGH, priority = P2, verification = SUPPORTED.
- Scenario 3 — Conflicting Report: Text claims 100 people trapped in fire, but image shows only 13 people and no flames. Verification = CONFLICTING, Confidence = 25% (penalized), priority = P1, Human Gate Triggered = TRUE.

---

## 5. Environment Variables (`ROCKETRIDE_*`)
Secrets and configuration variables are managed in `.env` (gitignored) and documented in `.env.example`:
```env
ROCKETRIDE_URI=ws://localhost:5565
ROCKETRIDE_APIKEY=rr_local_dev_key
ROCKETRIDE_MODE=local
ROCKETRIDE_PIPELINE_FILE=raptor_pipeline.pipe
ROCKETRIDE_GROQ_API_KEY=your_groq_key
```

---

## 6. Verification & Batch Test Command
Run the batch telemetry suite to verify pipeline runs, wall-clock timing, cost, and human gate escalations:
```powershell
.\.venv\Scripts\python.exe backend/app/test_batch_runner.py
```
