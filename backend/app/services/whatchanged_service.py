import json
import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from .. import models
from .llm_provider import get_llm_provider

logger = logging.getLogger(__name__)


class WhatChangedService:
    """
    Compares current incident state against previously recorded state
    to produce a structured What-Changed summary.
    """

    def get_what_changed(self, incident: models.Incident, db: Session) -> Dict[str, Any]:
        result = {
            "incident_id": incident.id,
            "has_changes": False,
            "severity_changed": False,
            "severity_from": None, "severity_to": None,
            "confidence_changed": False,
            "confidence_from": None, "confidence_to": None,
            "priority_changed": False,
            "priority_from": None, "priority_to": None,
            "people_count_changed": False,
            "people_from": None, "people_to": None,
            "new_evidence_count": 0,
            "new_claims_count": 0,
            "escalation_reason": incident.escalation_reason,
            "ai_summary": ""
        }

        changes = []

        if incident.previous_severity and incident.previous_severity != incident.severity:
            result["severity_changed"] = True
            result["severity_from"] = incident.previous_severity
            result["severity_to"] = incident.severity
            changes.append(f"Severity changed from {incident.previous_severity} to {incident.severity}")

        if incident.previous_confidence is not None:
            old_pct = round(incident.previous_confidence * 100)
            new_pct = round(incident.confidence * 100)
            if abs(old_pct - new_pct) >= 5:
                result["confidence_changed"] = True
                result["confidence_from"] = incident.previous_confidence
                result["confidence_to"] = incident.confidence
                direction = "increased" if new_pct > old_pct else "decreased"
                changes.append(f"Confidence {direction} from {old_pct}% to {new_pct}%")

        if incident.previous_priority and incident.previous_priority != incident.priority:
            result["priority_changed"] = True
            result["priority_from"] = incident.previous_priority
            result["priority_to"] = incident.priority
            changes.append(f"Priority changed from {incident.previous_priority} to {incident.priority}")

        if incident.previous_people_detected is not None and incident.previous_people_detected != incident.people_detected:
            result["people_count_changed"] = True
            result["people_from"] = incident.previous_people_detected
            result["people_to"] = incident.people_detected
            changes.append(f"Detected people count changed from {incident.previous_people_detected} to {incident.people_detected}")

        # Count recent evidence and claims
        evidence_count = len(incident.evidence)
        claims_count = len(incident.claims)
        result["new_evidence_count"] = evidence_count
        result["new_claims_count"] = claims_count

        if changes:
            result["has_changes"] = True
            if incident.escalation_reason:
                changes.append(f"Reason: {incident.escalation_reason}")

        # Generate AI summary
        if changes:
            summary_parts = ["Since the previous assessment: "]
            summary_parts.extend([f"• {c}" for c in changes])
            if evidence_count > 0:
                summary_parts.append(f"• {evidence_count} piece(s) of evidence on record")
            result["ai_summary"] = " ".join(summary_parts[:1]) + "\n" + "\n".join(summary_parts[1:])
        else:
            result["ai_summary"] = "No significant changes detected since last assessment. Incident state is stable."

        return result


class SimulationService:
    """
    What-If scenario simulator for RAPTOR V2.
    Uses deterministic rules with LLM explanation.
    """

    SEVERITY_LEVELS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    PRIORITY_LEVELS = ["P3", "P2", "P1"]

    def simulate(self, incident: models.Incident, scenario: str, parameter: str, value: Any, db: Session) -> Dict[str, Any]:
        original_severity = incident.severity
        original_priority = incident.priority
        simulated_severity = original_severity
        simulated_priority = original_priority
        impact_summary = ""
        resource_impact = ""

        if scenario == "people_increase":
            new_count = int(value) if value else (incident.people_reported or 0) + 10
            if new_count > 50:
                simulated_severity = "CRITICAL"
                simulated_priority = "P1"
                impact_summary = f"With {new_count} people affected, incident would escalate to CRITICAL."
                resource_impact = "Additional ambulances and rescue teams would be required."
            elif new_count > 20:
                simulated_severity = "HIGH"
                simulated_priority = "P1"
                impact_summary = f"With {new_count} people affected, incident would escalate to HIGH."
                resource_impact = "Additional medical resources would be recommended."
            else:
                impact_summary = f"With {new_count} people, current severity assessment would remain similar."
                resource_impact = "Resource requirements remain unchanged."

        elif scenario == "zone_expansion":
            simulated_severity = self._escalate_severity(original_severity)
            simulated_priority = "P1" if simulated_severity in ["HIGH", "CRITICAL"] else original_priority
            impact_summary = f"Expansion to an additional zone would escalate severity to {simulated_severity}."
            resource_impact = "Coordination of multiple response teams would be required."

        elif scenario == "resource_decrease":
            simulated_priority = "P1"
            impact_summary = "Reduced resource availability would require immediate mutual aid activation."
            resource_impact = "Mutual aid from neighboring jurisdictions would be recommended."
            simulated_severity = original_severity

        else:
            impact_summary = f"Scenario '{scenario}' analysis: Impact assessment requires operator evaluation."
            resource_impact = "Consult standard operating procedures for this scenario."

        # Generate explanation using LLM (with mock fallback)
        llm = get_llm_provider()
        try:
            resp = llm.generate_json_response(
                prompt=f"Incident: {incident.incident_type}. Scenario: {scenario}, value: {value}. Simulated severity: {simulated_severity}. Impact: {impact_summary}",
                system_instruction="You are a RAPTOR What-If simulation explainer. Explain this simulation scenario in 2-3 sentences for emergency responders. Be concise. Return JSON with key: explanation"
            )
            explanation = resp.get("explanation", impact_summary)
        except Exception:
            explanation = impact_summary

        return {
            "scenario": scenario,
            "original_severity": original_severity,
            "simulated_severity": simulated_severity,
            "original_priority": original_priority,
            "simulated_priority": simulated_priority,
            "impact_summary": impact_summary,
            "resource_impact": resource_impact,
            "ai_explanation": explanation,
            "is_simulation": True,
            "disclaimer": "SIMULATION ONLY — Not a real-world prediction. For decision support purposes."
        }

    def _escalate_severity(self, current: str) -> str:
        levels = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        idx = levels.index(current.upper()) if current.upper() in levels else 1
        return levels[min(idx + 1, len(levels) - 1)]
