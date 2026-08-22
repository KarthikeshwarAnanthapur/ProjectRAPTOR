from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import datetime

from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/api/incidents", tags=["incidents"])

def estimate_incident_metrics(description: str, incident_type: str):
    """
    Helper to simulate initial AI insights (severity, priority, trapped status)
    based on the incident description and type.
    """
    desc_lower = (description or "").lower()
    type_lower = incident_type.lower()
    
    # Default values
    severity = "medium"
    severity_score = 0.5
    priority = "medium"
    possible_trapped = False
    people_detected = 0
    people_reported = 0
    
    # Dynamic heuristic simulation
    if "fire" in desc_lower or "explosion" in desc_lower or "crash" in desc_lower:
        severity = "high"
        severity_score = 0.8
        priority = "high"
    if "trapped" in desc_lower or "stuck" in desc_lower:
        possible_trapped = True
        severity = "critical"
        severity_score = 0.95
        priority = "critical"
        people_reported = 1
    if "injured" in desc_lower or "hurt" in desc_lower:
        severity = "high"
        severity_score = 0.85
        priority = "high"
        people_reported = 2
    if "minor" in desc_lower or "small" in desc_lower:
        severity = "low"
        severity_score = 0.2
        priority = "low"
    if "all clear" in desc_lower or "sunny sky" in desc_lower or "locked and secure" in desc_lower or "calm" in desc_lower or "intact" in desc_lower or "normal business" in desc_lower or "safe" in type_lower:
        severity = "low"
        severity_score = 0.1
        priority = "low"

    return severity, severity_score, priority, possible_trapped, people_detected, people_reported

from ..services.pipeline_service import PipelineService

pipeline_service = PipelineService()

@router.post("", response_model=schemas.IncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_incident(incident_in: schemas.IncidentCreate, db: Session = Depends(get_db)):
    # Calculate simulated initial fields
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
        severity=severity,
        severity_score=severity_score,
        priority=priority,
        confidence=0.25, # initial estimate before evidence
        verification_status="unverified",
        status="active",
        people_detected=people_detected,
        people_reported=people_reported,
        possible_trapped=possible_trapped
    )
    
    db.add(db_incident)
    db.commit()
    db.refresh(db_incident)
    
    # Run the intelligence pipeline asynchronously immediately to extract text/LLM details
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
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident with ID {id} not found"
        )
    return incident

from ..services.recommendation_service import RecommendationService

recommendation_service = RecommendationService()

@router.post("/{id}/recommend", response_model=schemas.IncidentResponse)
async def generate_incident_recommendations(id: int, db: Session = Depends(get_db)):
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident with ID {id} not found"
        )
    
    rec_dict = await recommendation_service.generate_recommendations(id, db)
    
    # Store recommendation JSON in Incident model
    import json
    incident.recommendation = json.dumps(rec_dict)
    db.commit()
    db.refresh(incident)
    return incident

@router.patch("/{id}", response_model=schemas.IncidentResponse)
async def update_incident(id: int, update: schemas.IncidentUpdate, db: Session = Depends(get_db)):
    """Update incident information (type, description, status, priority, coordinates) and re-run AI pipeline if needed."""
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident with ID {id} not found")
    
    re_analyze = False
    if update.incident_type is not None and update.incident_type != incident.incident_type:
        incident.incident_type = update.incident_type
        re_analyze = True
    if update.description is not None and update.description != incident.description:
        incident.description = update.description
        re_analyze = True
    if update.latitude is not None:
        incident.latitude = update.latitude
    if update.longitude is not None:
        incident.longitude = update.longitude
    if update.status is not None:
        incident.status = update.status
    if update.priority is not None:
        incident.priority = update.priority
    if update.demo_mode is not None:
        incident.demo_mode = update.demo_mode

    incident.updated_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(incident)
    
    # If description or type changed, re-run intelligence pipeline to update AI observations & recommendations!
    if re_analyze:
        await pipeline_service.run_pipeline_for_incident(incident.id, db)
        db.refresh(incident)
        
    return incident

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_incident(id: int, db: Session = Depends(get_db)):
    """Delete an incident record and its associated evidence."""
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Incident with ID {id} not found")
    
    db.delete(incident)
    db.commit()
    return None
