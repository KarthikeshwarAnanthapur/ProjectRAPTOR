import os
import shutil
import uuid
import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from .. import models, schemas

router = APIRouter(prefix="/api/incidents", tags=["evidence"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Helper to validate and categorize file upload types
def get_and_validate_file_type(filename: str, content_type: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    
    # Check mime type or file extension
    image_exts = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
    video_exts = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
    audio_exts = {".mp3", ".wav", ".ogg", ".m4a"}
    text_exts = {".txt", ".json", ".md", ".pdf", ".csv"}
    
    if ext in image_exts or content_type.startswith("image/"):
        return "image"
    elif ext in video_exts or content_type.startswith("video/"):
        return "video"
    elif ext in audio_exts or content_type.startswith("audio/"):
        return "audio"
    elif ext in text_exts or content_type.startswith("text/") or content_type == "application/pdf":
        return "text"
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Extension: {ext}, Content-Type: {content_type}. Only images, videos, audio, and text/document files are allowed."
        )

from ..services.pipeline_service import PipelineService

pipeline_service = PipelineService()

@router.post("/{id}/evidence", response_model=schemas.EvidenceResponse, status_code=status.HTTP_201_CREATED)
async def upload_evidence(
    id: int,
    file: UploadFile = File(...),
    source: str = Form("user_upload"),
    db: Session = Depends(get_db)
):
    # Verify incident exists
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident with ID {id} not found"
        )
        
    evidence_type = get_and_validate_file_type(file.filename, file.content_type)
    
    # Save file locally
    unique_filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
        
    # Relative path for serving files
    relative_path = f"/uploads/{unique_filename}"
    
    # Create evidence entry with empty analysis (triggers pipeline perception execution)
    import json
    db_evidence = models.Evidence(
        incident_id=id,
        type=evidence_type,
        file_path=relative_path,
        source=source,
        analysis=json.dumps({"original_filename": file.filename, "processing_status": "pending"}),
        confidence=1.0
    )
    
    db.add(db_evidence)
    db.commit()
    db.refresh(db_evidence)
    
    # Execute the pipeline to run perception and re-calculate threat levels
    from ..services.timeline_service import TimelineService
    timeline_service = TimelineService()
    timeline_service.record_evidence_uploaded(db, id, evidence_type, source)
    await pipeline_service.run_pipeline_for_incident(id, db)
    
    db.refresh(db_evidence)
    return db_evidence

@router.get("/{id}/evidence", response_model=List[schemas.EvidenceResponse])
def get_incident_evidence(id: int, db: Session = Depends(get_db)):
    # Verify incident exists
    incident = db.query(models.Incident).filter(models.Incident.id == id).first()
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident with ID {id} not found"
        )
    return db.query(models.Evidence).filter(models.Evidence.incident_id == id).all()
