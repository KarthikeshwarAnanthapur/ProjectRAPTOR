import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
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
    verification_status = Column(String, default="unverified", nullable=False)  # unverified, verifying, verified, rejected
    status = Column(String, default="active", nullable=False)            # active, resolved
    people_detected = Column(Integer, default=0, nullable=False)
    people_reported = Column(Integer, default=0, nullable=False)
    possible_trapped = Column(Boolean, default=False, nullable=False)
    demo_mode = Column(Boolean, default=False, nullable=False)
    verification_explanation = Column(String, default="Pending evidence analysis.", nullable=True)
    confidence_explanation = Column(String, default="Pending calculation.", nullable=True)
    ai_observations = Column(String, default="{}", nullable=True)
    recommendation = Column(String, default="{}", nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow, nullable=False)

    # Relationships
    evidence = relationship("Evidence", back_populates="incident", cascade="all, delete-orphan")


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    incident_id = Column(Integer, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    type = Column(String, nullable=False)  # image, video, audio, text
    file_path = Column(String, nullable=False)
    source = Column(String, default="user_upload", nullable=False)
    analysis = Column(String, nullable=True)  # JSON or text field detailing AI insights
    confidence = Column(Float, default=1.0, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    # Relationships
    incident = relationship("Incident", back_populates="evidence")
