from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from datetime import datetime

# --- Evidence Schemas ---

class EvidenceBase(BaseModel):
    type: str  # image, video, audio, text
    file_path: str
    source: str = "user_upload"
    analysis: Optional[str] = None
    confidence: float = 1.0
    extracted_claims: Optional[str] = None
    reliability_score: float = 1.0
    content_summary: Optional[str] = None

class EvidenceCreate(EvidenceBase):
    incident_id: int

class EvidenceResponse(EvidenceBase):
    id: int
    incident_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- Claim Schemas ---

class ClaimResponse(BaseModel):
    id: int
    incident_id: int
    text: str
    status: str  # SUPPORTED, PARTIALLY_SUPPORTED, CONFLICTING, UNVERIFIED, INSUFFICIENT_EVIDENCE
    confidence: float
    supporting_evidence: Optional[str] = "[]"   # JSON list
    contradicting_evidence: Optional[str] = "[]"  # JSON list
    source_count: int
    explanation: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# --- Incident Timeline Event Schemas ---

class IncidentEventResponse(BaseModel):
    id: int
    incident_id: int
    event_type: str
    title: str
    description: Optional[str] = None
    timestamp: datetime
    metadata_json: Optional[str] = "{}"

    class Config:
        from_attributes = True


# --- Resource Schemas ---

class ResourceResponse(BaseModel):
    id: int
    resource_type: str
    name: str
    status: str
    latitude: float
    longitude: float
    current_assignment: Optional[int] = None
    unit_number: Optional[str] = None
    capabilities: Optional[str] = "[]"
    # Computed distance (not stored)
    distance_km: Optional[float] = None

    class Config:
        from_attributes = True


# --- DuplicateLink Schemas ---

class DuplicateLinkResponse(BaseModel):
    id: int
    primary_incident_id: int
    duplicate_incident_id: int
    similarity_score: float
    dedup_reason: Optional[str] = None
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
    # V2 fields
    previous_severity: Optional[str] = None
    previous_confidence: Optional[float] = None
    previous_priority: Optional[str] = None
    previous_people_detected: Optional[int] = None
    escalation_reason: Optional[str] = None
    report_count: int = 1
    normalized_description: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    evidence: List[EvidenceResponse] = []
    claims: List[ClaimResponse] = []
    timeline_events: List[IncidentEventResponse] = []
    duplicate_links: List[DuplicateLinkResponse] = []

    class Config:
        from_attributes = True


# --- After-Action Review Schema ---

class AfterActionReview(BaseModel):
    incident_id: int
    incident_type: str
    summary: str
    total_reports: int
    total_evidence: int
    verified_claims: int
    conflicting_claims: int
    unverified_claims: int
    peak_severity: str
    final_status: str
    response_duration_minutes: Optional[float] = None
    timeline_event_count: int
    major_evidence: List[str] = []
    major_uncertainties: List[str] = []
    ai_summary: str
    resource_types_recommended: List[str] = []


# --- What-Changed Schema ---

class WhatChangedResponse(BaseModel):
    incident_id: int
    has_changes: bool
    severity_changed: bool = False
    severity_from: Optional[str] = None
    severity_to: Optional[str] = None
    confidence_changed: bool = False
    confidence_from: Optional[float] = None
    confidence_to: Optional[float] = None
    priority_changed: bool = False
    priority_from: Optional[str] = None
    priority_to: Optional[str] = None
    people_count_changed: bool = False
    people_from: Optional[int] = None
    people_to: Optional[int] = None
    new_evidence_count: int = 0
    new_claims_count: int = 0
    escalation_reason: Optional[str] = None
    ai_summary: str = ""


# --- What-If Simulation Schema ---

class SimulationRequest(BaseModel):
    scenario: str  # e.g. "people_increase", "zone_expansion", "resource_decrease"
    parameter: Optional[str] = None
    value: Optional[Any] = None

class SimulationResponse(BaseModel):
    scenario: str
    original_severity: str
    simulated_severity: str
    original_priority: str
    simulated_priority: str
    impact_summary: str
    resource_impact: str
    ai_explanation: str
    is_simulation: bool = True
    disclaimer: str = "SIMULATION ONLY — Not a real-world prediction. For decision support purposes."

