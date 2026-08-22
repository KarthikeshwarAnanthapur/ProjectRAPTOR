from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# --- Evidence Schemas ---

class EvidenceBase(BaseModel):
    type: str  # image, video, audio, text
    file_path: str
    source: str = "user_upload"
    analysis: Optional[str] = None
    confidence: float = 1.0

class EvidenceCreate(EvidenceBase):
    incident_id: int

class EvidenceResponse(EvidenceBase):
    id: int
    incident_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Incident Schemas ---

class IncidentBase(BaseModel):
    incident_type: str
    description: Optional[str] = None
    latitude: float
    longitude: float
    timestamp: Optional[datetime] = None
    demo_mode: Optional[bool] = False

class IncidentCreate(IncidentBase):
    pass

class IncidentUpdate(BaseModel):
    incident_type: Optional[str] = None
    description: Optional[str] = None
    demo_mode: Optional[bool] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    severity: Optional[str] = None
    severity_score: Optional[float] = None
    priority: Optional[str] = None
    confidence: Optional[float] = None
    verification_status: Optional[str] = None
    status: Optional[str] = None
    people_detected: Optional[int] = None
    people_reported: Optional[int] = None
    possible_trapped: Optional[bool] = None
    verification_explanation: Optional[str] = None
    confidence_explanation: Optional[str] = None
    ai_observations: Optional[str] = None
    recommendation: Optional[str] = None

class IncidentResponse(IncidentBase):
    id: int
    timestamp: datetime
    severity: str
    severity_score: float
    priority: str
    confidence: float
    verification_status: str
    status: str
    people_detected: int
    people_reported: int
    possible_trapped: bool
    verification_explanation: Optional[str]
    confidence_explanation: Optional[str]
    ai_observations: Optional[str]
    recommendation: Optional[str]
    created_at: datetime
    updated_at: datetime
    evidence: List[EvidenceResponse] = []

    class Config:
        from_attributes = True
