import os
try:
    from dotenv import load_dotenv
    load_dotenv()
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
except ImportError:
    pass

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import engine, Base
from .routers import incidents, evidence

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="RAPTOR API",
    description="Emergency Intelligence & Decision-Support System backend core.",
    version="1.0.0"
)

# CORS configuration
origins = [
    "http://localhost:5173",  # default Vite dev port
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
]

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

@app.get("/")
def read_root():
    return {
        "status": "online",
        "system": "RAPTOR Emergency Decision-Support Engine Core",
        "phase": 1
    }
