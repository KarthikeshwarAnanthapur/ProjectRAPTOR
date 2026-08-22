import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class SeverityService:
    """
    Severity assessment engine for RAPTOR.
    Calculates threat levels based on fire, trapped people, and scale.
    """
    def __init__(self):
        logger.info("Initializing Severity Service")

    def assess_severity(
        self,
        incident_type: str,
        description: str,
        evidence_summary: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculates severity level based on hazardous factors.
        """
        desc_lower = description.lower()
        
        has_fire = "fire" in desc_lower or "smoke" in desc_lower or "explosion" in desc_lower
        has_trapped = "trapped" in desc_lower or "stuck" in desc_lower
        has_group_gathering = False
        people_reported = 0
        
        # Check evidence files for confirmation
        for ev in evidence_summary:
            analysis = ev.get("analysis", {})
            if analysis.get("fire_detected"):
                has_fire = True
            if analysis.get("possible_trapped_person"):
                has_trapped = True
            if analysis.get("group_gathering_detected"):
                has_group_gathering = True
            people_reported = max(people_reported, analysis.get("people_detected", 0), analysis.get("people_estimate", 0))

        reasons = []
        score = 0.3 # base score

        if has_fire:
            score += 0.3
            reasons.append("Active fire or toxic smoke confirmed.")
        if has_trapped:
            score += 0.35
            reasons.append("Report of trapped individuals.")
        if has_group_gathering:
            score += 0.2
            reasons.append("Group gathering of members detected in video.")
        if people_reported > 5:
            score += 0.15
            reasons.append(f"Multiple casualties/people affected (Count: {people_reported}).")

        # Determine level
        if score >= 0.85:
            level = "CRITICAL"
        elif score >= 0.6:
            level = "HIGH"
        elif score >= 0.4:
            level = "MEDIUM"
        else:
            level = "LOW"

        score = min(1.0, score)

        return {
            "severity": level,
            "severity_score": score,
            "reasons": reasons,
            "explanation": f"Incident severity is assessed as {level} because: " + " ".join(reasons) if reasons else "No severe risk factors detected."
        }
