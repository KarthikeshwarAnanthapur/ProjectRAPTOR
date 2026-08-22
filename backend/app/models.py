import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from .database import Base


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    incident_type = Column(String, nullable=False)
    description = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    severity = Column(String, default="medium", nullable=False)          # low, medium, high, critical
    severity_score = Column(Float, default=0.5, nullable=False)
    priority = Column(String, default="medium", nullable=False)          # low, medium, high, critical
    confidence = Column(Float, default=1.0, nullable=False)
    verification_status = Column(String, default="unverified", nullable=False)
    status = Column(String, default="active", nullable=False)            # active, acknowledged, escalated, resolved
    people_detected = Column(Integer, default=0, nullable=False)
    people_reported = Column(Integer, default=0, nullable=False)
    possible_trapped = Column(Boolean, default=False, nullable=False)
    demo_mode = Column(Boolean, default=False, nullable=False)
    verification_explanation = Column(String, default="Pending evidence analysis.", nullable=True)
    confidence_explanation = Column(String, default="Pending calculation.", nullable=True)
    ai_observations = Column(String, default="{}", nullable=True)
    recommendation = Column(String, default="{}", nullable=True)
    # V2 tracking fields
    previous_severity = Column(String, nullable=True)
    previous_confidence = Column(Float, nullable=True)
    previous_priority = Column(String, nullable=True)
    previous_people_detected = Column(Integer, nullable=True)
    escalation_reason = Column(String, nullable=True)
    report_count = Column(Integer, default=1, nullable=False)
    normalized_description = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)

    # Relationships
    evidence = relationship("Evidence", back_populates="incident", cascade="all, delete-orphan")
    claims = relationship("Claim", back_populates="incident", cascade="all, delete-orphan")
    timeline_events = relationship("IncidentEvent", back_populates="incident", cascade="all, delete-orphan",
                                   order_by="IncidentEvent.timestamp")
    duplicate_links = relationship("DuplicateLink", foreign_keys="DuplicateLink.primary_incident_id",
                                   back_populates="primary_incident", cascade="all, delete-orphan")


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    type = Column(String, nullable=False)  # image, video, audio, text, location
    file_path = Column(String, nullable=False)
    source = Column(String, default="user_upload", nullable=False)
    analysis = Column(String, nullable=True)  # JSON field detailing AI insights
    confidence = Column(Float, default=1.0, nullable=False)
    extracted_claims = Column(Text, nullable=True)    # JSON list of claim texts
    reliability_score = Column(Float, default=1.0, nullable=False)
    content_summary = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    # Relationships
    incident = relationship("Incident", back_populates="evidence")


class Claim(Base):
    """Individual factual claim extracted from an incident report."""
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    text = Column(String, nullable=False)
    status = Column(String, default="UNVERIFIED", nullable=False)  # SUPPORTED, PARTIALLY_SUPPORTED, CONFLICTING, UNVERIFIED, INSUFFICIENT_EVIDENCE
    confidence = Column(Float, default=0.5, nullable=False)
    supporting_evidence = Column(Text, default="[]", nullable=True)   # JSON list
    contradicting_evidence = Column(Text, default="[]", nullable=True)  # JSON list
    source_count = Column(Integer, default=1, nullable=False)
    explanation = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    incident = relationship("Incident", back_populates="claims")


class IncidentEvent(Base):
    """Chronological timeline event for an incident."""
    __tablename__ = "incident_events"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    event_type = Column(String, nullable=False)    # report_received, evidence_uploaded, severity_changed, claim_verified, rag_retrieved, operator_action, dedup_linked
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    metadata_json = Column(Text, default="{}", nullable=True)

    incident = relationship("Incident", back_populates="timeline_events")


class Resource(Base):
    """Simulated emergency resource unit."""
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    resource_type = Column(String, nullable=False)    # fire_unit, ambulance, police, rescue_team, medical_team, hazmat
    name = Column(String, nullable=False)
    status = Column(String, default="available", nullable=False)   # available, busy, offline, en_route
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    current_assignment = Column(Integer, nullable=True)
    unit_number = Column(String, nullable=True)
    capabilities = Column(String, default="[]", nullable=True)


class DuplicateLink(Base):
    """Links duplicate report to the primary consolidated incident."""
    __tablename__ = "duplicate_links"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    primary_incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    duplicate_incident_id = Column(Integer, nullable=False)
    similarity_score = Column(Float, default=0.0, nullable=False)
    dedup_reason = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    primary_incident = relationship("Incident", foreign_keys=[primary_incident_id],
                                    back_populates="duplicate_links")
