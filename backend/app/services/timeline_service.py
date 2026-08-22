import datetime
import json
import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from .. import models

logger = logging.getLogger(__name__)


class TimelineService:
    """
    Creates and retrieves chronological timeline events for incidents.
    Each significant pipeline step produces a timeline entry.
    """

    def create_event(self, db, incident_id, event_type, title, description=None, metadata=None, timestamp=None):
        event = models.IncidentEvent(
            incident_id=incident_id,
            event_type=event_type,
            title=title,
            description=description,
            timestamp=timestamp or datetime.datetime.utcnow(),
            metadata_json=json.dumps(metadata or {})
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        logger.info(f"Timeline event for Incident #{incident_id}: [{event_type}] {title}")
        return event

    def get_timeline(self, db, incident_id):
        return (
            db.query(models.IncidentEvent)
            .filter(models.IncidentEvent.incident_id == incident_id)
            .order_by(models.IncidentEvent.timestamp.asc())
            .all()
        )

    def record_report_received(self, db, incident_id, incident_type, source="Operator"):
        return self.create_event(
            db, incident_id, event_type="report_received",
            title="Initial report received",
            description=f"{incident_type} incident report submitted by {source}.",
            metadata={"source": source, "incident_type": incident_type}
        )

    def record_evidence_uploaded(self, db, incident_id, evidence_type, source):
        return self.create_event(
            db, incident_id, event_type="evidence_uploaded",
            title=f"{evidence_type.capitalize()} evidence attached",
            description=f"New {evidence_type} evidence uploaded from {source}.",
            metadata={"evidence_type": evidence_type, "source": source}
        )

    def record_pipeline_analyzed(self, db, incident_id, severity, confidence):
        return self.create_event(
            db, incident_id, event_type="pipeline_analyzed",
            title="AI intelligence pipeline executed",
            description=f"Evidence analyzed. Assessed severity: {severity}, confidence: {int(confidence * 100)}%.",
            metadata={"severity": severity, "confidence": confidence}
        )

    def record_severity_change(self, db, incident_id, from_severity, to_severity, reason):
        return self.create_event(
            db, incident_id, event_type="severity_changed",
            title=f"Severity escalated: {from_severity} to {to_severity}",
            description=reason,
            metadata={"from": from_severity, "to": to_severity, "reason": reason}
        )

    def record_claims_extracted(self, db, incident_id, claim_count):
        return self.create_event(
            db, incident_id, event_type="claims_extracted",
            title=f"{claim_count} claim(s) extracted and verified",
            description="Claim-level verification completed for this evidence set.",
            metadata={"claim_count": claim_count}
        )

    def record_rag_retrieved(self, db, incident_id, chunk_count):
        return self.create_event(
            db, incident_id, event_type="rag_retrieved",
            title=f"RAG knowledge base queried — {chunk_count} protocol(s) retrieved",
            description="Decision-support recommendations generated from knowledge base.",
            metadata={"chunks_retrieved": chunk_count}
        )

    def record_operator_action(self, db, incident_id, action, operator="Operator"):
        return self.create_event(
            db, incident_id, event_type="operator_action",
            title=f"Operator action: {action.upper()}",
            description=f"{operator} marked incident as {action}.",
            metadata={"action": action, "operator": operator}
        )

    def record_dedup_linked(self, db, incident_id, duplicate_count):
        return self.create_event(
            db, incident_id, event_type="dedup_linked",
            title=f"{duplicate_count} additional report(s) linked as duplicates",
            description="RAPTOR identified duplicate reports describing the same underlying incident.",
            metadata={"duplicate_count": duplicate_count}
        )
