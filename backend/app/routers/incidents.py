from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
import datetime
import json

from ..database import get_db
from .. import models, schemas
from pydantic import BaseModel as PydanticBase

router = APIRouter(prefix="/api/incidents", tags=["incidents"])

# Import services
from ..services.pipeline_service import PipelineService
from ..services.timeline_service import TimelineService
from ..services.claim_service import ClaimService
from ..services.resource_service import ResourceService
from ..services.whatchanged_service import WhatChangedService, SimulationService
from ..services.afteraction_service import AfterActionService
from ..services.recommendation_service import RecommendationService

from ..services.batch_service import BatchService

pipeline_service = PipelineService()
timeline_service = TimelineService()
claim_service = ClaimService()
resource_service = ResourceService()
whatchanged_service = WhatChangedService()
simulation_service = SimulationService()
afteraction_service = AfterActionService()
recommendation_service = RecommendationService()
batch_service = BatchService()

class BatchRequest(PydanticBase):
    incident_ids: Optional[List[int]] = None
    all_unprocessed: Optional[bool] = False


def estimate_incident_metrics(description: str, incident_type: str):
    """Initial heuristic severity estimation before pipeline runs."""
    desc_lower = (description or "").lower()
    severity = "medium"
    severity_score = 0.5
    priority = "medium"
    possible_trapped = False
    people_detected = 0
    people_reported = 0
    
    if "fire" in desc_lower or "explosion" in desc_lower or "crash" in desc_lower:
        severity = "high"; severity_score = 0.8; priority = "high"
    if "trapped" in desc_lower or "stuck" in desc_lower:
        possible_trapped = True; severity = "critical"; severity_score = 0.95; priority = "critical"; people_reported = 1
    if "injured" in desc_lower or "hurt" in desc_lower:
        severity = "high"; severity_score = 0.85; priority = "high"; people_reported = 2
    if "minor" in desc_lower or "small" in desc_lower:
        severity = "low"; severity_score = 0.2; priority = "low"
    return severity, severity_score, priority, possible_trapped, people_detected, people_reported


@router.post("", response_model=schemas.IncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_incident(incident_in: schemas.IncidentCreate, db: Session = Depends(get_db)):
    severity, severity_score, priority, possible_trapped, people_detected, people_reported = estimate_incident_metrics(
        incident_in.description, incident_in.incident_type
    )
    db_incident = models.Incident(
        incident_type=incident_in.incident_type,
        description=incident_in.description,
        latitude=incident_in.latitude,
        longitude=incident_in.longitude,
        demo_mode=incident_in.demo_mode,
        timestamp=incident_in.timestamp or datetime.datetime.utcnow(),
        severity=severity, severity_score=severity_score, priority=priority,
        confidence=0.25, verification_status="unverified", status="active",
        people_detected=people_detected, people_reported=people_reported,
        possible_trapped=possible_trapped, report_count=1
    )
    db.add(db_incident)
    db.commit()
    db.refresh(db_incident)

    # V2: Record initial report received event
    timeline_service.record_report_received(db, db_incident.id, incident_in.incident_type)
    
    # Run intelligence pipeline
    await pipeline_service.run_pipeline_for_incident(db_incident.id, db)
    db.refresh(db_incident)
    return db_incident


@router.get("", response_model=List[schemas.IncidentResponse])
def list_incidents(db: Session = Depends(get_db)):
    return db.query(models.Incident).order_by(models.Incident.created_at.desc()).all()


@router.get("/{id}", response_model=schemas.IncidentResponse)
def get_incident(id: int, db: Session = Depends(get_db)):
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident with ID {id} not found")
    return incident


@router.post("/{id}/recommend", response_model=schemas.IncidentResponse)
async def generate_incident_recommendations(id: int, db: Session = Depends(get_db)):
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident with ID {id} not found")
    rec_dict = await recommendation_service.generate_recommendations(id, db)
    incident.recommendation = json.dumps(rec_dict)
    db.commit()
    db.refresh(incident)
    return incident


class IncidentStatusUpdate(PydanticBase):
    status: Optional[str] = None
    priority: Optional[str] = None


@router.patch("/{id}", response_model=schemas.IncidentResponse)
def update_incident_status(id: int, update: IncidentStatusUpdate, db: Session = Depends(get_db)):
    """Update incident status — operator actions: Acknowledge, Escalate, or Resolve."""
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {id} not found")
    
    allowed_statuses = {"active", "acknowledged", "escalated", "resolved"}
    if update.status and update.status in allowed_statuses:
        incident.status = update.status
        # V2: Record operator action in timeline
        timeline_service.record_operator_action(db, id, update.status)
    if update.priority:
        incident.priority = update.priority
    
    incident.updated_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(incident)
    return incident


# =====================================================================
# V2 ENDPOINTS
# =====================================================================

@router.get("/{id}/claims", response_model=List[schemas.ClaimResponse])
def get_incident_claims(id: int, db: Session = Depends(get_db)):
    """Get all extracted and verified claims for an incident."""
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {id} not found")
    return claim_service.get_claims(db, id)


@router.get("/{id}/timeline", response_model=List[schemas.IncidentEventResponse])
def get_incident_timeline(id: int, db: Session = Depends(get_db)):
    """Get chronological timeline of events for an incident."""
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {id} not found")
    return timeline_service.get_timeline(db, id)


@router.get("/{id}/changes", response_model=schemas.WhatChangedResponse)
def get_what_changed(id: int, db: Session = Depends(get_db)):
    """Get structured what-changed analysis for an incident."""
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {id} not found")
    return whatchanged_service.get_what_changed(incident, db)


@router.post("/{id}/simulate", response_model=schemas.SimulationResponse)
def simulate_what_if(id: int, request: schemas.SimulationRequest, db: Session = Depends(get_db)):
    """Run a what-if simulation for an incident scenario."""
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {id} not found")
    return simulation_service.simulate(incident, request.scenario, request.parameter, request.value, db)


@router.get("/{id}/after-action", response_model=schemas.AfterActionReview)
def get_after_action_review(id: int, db: Session = Depends(get_db)):
    """Generate an after-action review for a completed incident."""
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {id} not found")
    return afteraction_service.generate_review(incident, db)


@router.get("/{id}/resources", response_model=dict)
def get_incident_resources(id: int, db: Session = Depends(get_db)):
    """Get recommended and available resources for an incident."""
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident {id} not found")
    return resource_service.get_resources_for_incident(incident, db)


@router.post("/batch")
async def run_batch_incidents(req: BatchRequest, db: Session = Depends(get_db)):
    """
    Batch processing endpoint for RocketRide Buildathon compliance.
    Executes multiple incidents and returns record count, wall-clock timing, cost, and human gate metrics.
    """
    if req.incident_ids:
        target_ids = req.incident_ids
    else:
        incidents = db.query(models.Incident).all()
        target_ids = [inc.id for inc in incidents]

    if not target_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No incidents found for batch processing.")

    return await batch_service.process_batch(target_ids, db)

