import json
import logging
from typing import Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session
from .. import models
from .llm_provider import get_llm_provider

logger = logging.getLogger(__name__)


class AfterActionService:
    """
    Generates After-Action Reviews for closed incidents.
    Uses actual incident data — does not invent statistics.
    """

    def generate_review(self, incident: models.Incident, db: Session) -> Dict[str, Any]:
        logger.info(f"Generating after-action review for Incident #{incident.id}")

        # Timeline analysis
        timeline = incident.timeline_events
        event_count = len(timeline)
        response_duration = None
        if timeline:
            first_event = timeline[0].timestamp
            last_event = timeline[-1].timestamp
            response_duration = round((last_event - first_event).total_seconds() / 60, 1)

        # Claims analysis
        claims = incident.claims
        verified = [c for c in claims if c.status == "SUPPORTED"]
        conflicting = [c for c in claims if c.status == "CONFLICTING"]
        unverified = [c for c in claims if c.status in ("UNVERIFIED", "INSUFFICIENT_EVIDENCE")]
        partially = [c for c in claims if c.status == "PARTIALLY_SUPPORTED"]

        # Evidence analysis
        evidence = incident.evidence
        evidence_types = list(set(e.type for e in evidence))
        major_evidence = [f"{e.type.capitalize()} from {e.source}" for e in evidence[:5]]

        # Major uncertainties from conflicting/unverified claims
        major_uncertainties = [c.text for c in conflicting + unverified][:5]

        # Determine peak severity (from timeline events or current)
        severity_events = [e for e in timeline if e.event_type == "severity_changed"]
        peak_severity = incident.severity
        if severity_events:
            # Find highest severity mentioned in timeline
            sev_order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}
            for ev in severity_events:
                try:
                    meta = json.loads(ev.metadata_json or "{}")
                    to_sev = meta.get("to", "").upper()
                    if sev_order.get(to_sev, 0) > sev_order.get(peak_severity, 0):
                        peak_severity = to_sev
                except Exception:
                    pass

        # Resource types recommended (from recommendation JSON)
        resource_types = []
        if incident.recommendation:
            try:
                rec = json.loads(incident.recommendation)
                sources = rec.get("sources", [])
                if "fire" in incident.incident_type.lower():
                    resource_types = ["fire_unit", "ambulance", "police"]
                elif "accident" in incident.incident_type.lower():
                    resource_types = ["ambulance", "police", "rescue_team"]
            except Exception:
                pass

        # Generate AI summary
        summary_data = {
            "incident_type": incident.incident_type,
            "severity": incident.severity,
            "priority": incident.priority,
            "evidence_count": len(evidence),
            "claim_count": len(claims),
            "verified_count": len(verified),
            "conflicting_count": len(conflicting),
            "response_duration": response_duration,
            "status": incident.status
        }

        llm = get_llm_provider()
        try:
            resp = llm.generate_json_response(
                prompt=f"After-action data: {json.dumps(summary_data)}. Incident description: {incident.description}",
                system_instruction=(
                    "You are a RAPTOR After-Action Review synthesizer. Write a professional 3-4 sentence "
                    "summary for emergency management records. Focus on what was known, what was uncertain, "
                    "and what the intelligence picture showed. Return JSON with key: summary"
                )
            )
            ai_summary = resp.get("summary", f"Incident #{incident.id} ({incident.incident_type}) was processed with {len(evidence)} evidence sources and {len(claims)} verified claims.")
        except Exception:
            ai_summary = (
                f"Incident #{incident.id} ({incident.incident_type}) reached peak severity {peak_severity} "
                f"with {len(verified)} verified and {len(conflicting)} conflicting claims from {len(evidence)} evidence sources."
            )

        return {
            "incident_id": incident.id,
            "incident_type": incident.incident_type,
            "summary": ai_summary,
            "total_reports": incident.report_count or 1,
            "total_evidence": len(evidence),
            "verified_claims": len(verified),
            "conflicting_claims": len(conflicting),
            "unverified_claims": len(unverified) + len(partially),
            "peak_severity": peak_severity,
            "final_status": incident.status,
            "response_duration_minutes": response_duration,
            "timeline_event_count": event_count,
            "major_evidence": major_evidence,
            "major_uncertainties": major_uncertainties,
            "ai_summary": ai_summary,
            "resource_types_recommended": resource_types
        }
