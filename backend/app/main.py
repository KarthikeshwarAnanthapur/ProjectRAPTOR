import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import engine, Base
from .routers import incidents, evidence

# Create database tables (including new V2 tables)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="RAPTOR API V2",
    description="Emergency Intelligence & Decision-Support System — Version 2 with Claims, Timeline, Resources, and After-Action Review.",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount upload directory to serve files statically
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# Include routers
app.include_router(incidents.router)
app.include_router(evidence.router)

@app.on_event("startup")
def seed_resources_on_startup():
    """Seed simulated resource units into the database on startup."""
    from .database import SessionLocal
    from .services.resource_service import ResourceService
    db = SessionLocal()
    try:
        ResourceService().seed_resources(db)
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Resource seeding failed: {e}")
    finally:
        db.close()

@app.get("/")
def read_root():
    return {
        "status": "online",
        "system": "RAPTOR Emergency Intelligence — Version 2",
        "version": "2.0.0",
        "features": ["claims_verification", "incident_timeline", "resource_awareness", "deduplication", "what_changed", "after_action_review", "what_if_simulation"]
    }


@app.get("/api/resources")
def get_all_resources():
    """Get all simulated emergency resources."""
    from .database import SessionLocal
    from .services.resource_service import ResourceService
    db = SessionLocal()
    try:
        return ResourceService().get_all_resources(db)
    finally:
        db.close()
