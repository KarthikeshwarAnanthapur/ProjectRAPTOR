import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class VerificationService:
    """
    Verification Engine for RAPTOR.
    Compares visual, textual, video, and vocal evidence to determine consistency.
    """
    def __init__(self):
        logger.info("Initializing Verification Service")

    def verify_incident_profile(
        self,
        incident_type: str,
        description: str,
        evidence_summary: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Runs rules to evaluate consistency between evidence files and the incident report.
        """
        logger.info(f"Running verification rules for incident type: {incident_type}")
        
        has_visual = False
        has_video = False
        has_voice = False
        has_text = False

        visual_people = 0
        video_people = 0
        reported_people = 0
        
        visual_fire = False
        video_fire = False
        voice_fire = False
        text_fire = incident_type.lower() == "fire" or "explosion" in description.lower()

        factors = []
        conflicts = []

        video_gathering = False
        for ev in evidence_summary:
            ev_type = ev.get("type")
            analysis = ev.get("analysis", {})
            
            if ev_type == "image":
                has_visual = True
                visual_people = max(visual_people, analysis.get("people_detected", 0))
                if analysis.get("fire_detected"):
                    visual_fire = True
            elif ev_type == "video":
                has_video = True
                video_people = max(video_people, analysis.get("people_estimate", 0))
                if analysis.get("fire_detected"):
                    video_fire = True
                if analysis.get("group_gathering_detected"):
                    video_gathering = True
            elif ev_type == "audio":
                has_voice = True
                if analysis.get("possible_trapped_person"):
                    voice_fire = True
            elif ev_type == "text":
                has_text = True
                reported_people = max(reported_people, analysis.get("people_reported", 0))

        # Check for contradictions/disagreements
        # 1. Fire contradiction
        if text_fire:
            if has_visual or has_video:
                if not (visual_fire or video_fire):
                    conflicts.append("Fire reported in text, but visual evidence does not show any fire or smoke.")
                else:
                    factors.append("Fire presence confirmed by visual analysis.")
        
        # Group gathering confirmation
        has_group_gathering_reported = any(kw in description.lower() or kw in incident_type.lower() for kw in ["crowd", "gathering", "stampede", "riot", "unrest", "protest", "assembly"])
        if has_group_gathering_reported and video_gathering:
            factors.append("Group gathering presence confirmed by visual analysis.")
        
        # 2. People scale contradiction (e.g. 100 people reported trapped, but vision only sees 2)
        desc_lower = description.lower()
        import re
        numbers = re.findall(r"\d+", desc_lower)
        text_people_count = int(numbers[0]) if numbers else 0
        
        # Look for words like "hundreds" or "many"
        if "hundred" in desc_lower or "100" in desc_lower:
            text_people_count = max(text_people_count, 100)
        elif "dozens" in desc_lower or "many" in desc_lower:
            text_people_count = max(text_people_count, 20)

        max_visual_people = max(visual_people, video_people)
        if text_people_count > 10 and max_visual_people > 0:
            ratio = text_people_count / max_visual_people
            if ratio > 5:  # visual count is vastly smaller than reported
                conflicts.append(
                    f"Reported affected population ({text_people_count}) is significantly higher "
                    f"than visual count ({max_visual_people})."
                )

        # 3. Location mismatch
        # Simulating location consistency checks (e.g. coordinates align with street description)
        if "block b" in desc_lower and "zone 4" in desc_lower:
            conflicts.append("Location descriptors mismatch (Block B vs Zone 4).")

        # Determine overall verification status
        if not evidence_summary:
            status = "UNVERIFIED"
            explanation = "No evidence files have been uploaded yet to support this incident."
            confidence_delta = 0
        elif conflicts:
            status = "CONFLICTING"
            explanation = " | ".join(conflicts)
            confidence_delta = -20
        elif has_visual and has_video and (visual_fire or video_fire) and text_fire:
            status = "SUPPORTED"
            explanation = "Incident details are strongly verified by multiple independent visual feeds."
            confidence_delta = 20
        elif has_visual or has_video or has_voice:
            status = "PARTIALLY_VERIFIED"
            explanation = "Initial evidence files uploaded support the report, but full cross-media validation is pending."
            confidence_delta = 10
        else:
            status = "LOW_CONFIDENCE"
            explanation = "Only non-visual or generic evidence reports uploaded."
            confidence_delta = -5

        if factors:
            explanation = explanation + " | " + " | ".join(factors)

        return {
            "verification_status": status,
            "confidence_adjustment": confidence_delta,
            "explanation": explanation,
            "conflicts": conflicts,
            "factors": factors
        }
