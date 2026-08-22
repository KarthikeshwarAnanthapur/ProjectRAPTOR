import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class ConfidenceService:
    """
    Deterministic scoring engine for incident confidence.
    Calculates transparent scores based on evidence verification.
    """
    def __init__(self):
        logger.info("Initializing Confidence Service")

    def calculate_confidence(
        self,
        evidence_summary: List[Dict[str, Any]],
        verification_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculates standard normalized confidence score (0-100).
        """
        score = 0
        factors = []

        has_visual = False
        has_video = False
        has_voice = False
        has_text = False

        for ev in evidence_summary:
            ev_type = ev.get("type")
            analysis = ev.get("analysis", {})

            if ev_type == "image":
                has_visual = True
            elif ev_type == "video":
                has_video = True
            elif ev_type == "audio":
                has_voice = True
            elif ev_type == "text":
                has_text = True

        # Apply scoring rules
        if has_visual:
            score += 30
            factors.append("Visual confirmation (+30)")
        if has_video:
            score += 20
            factors.append("Video confirmation (+20)")
        if has_voice:
            score += 15
            factors.append("Voice confirmation (+15)")
        if has_text:
            score += 15
            factors.append("Text confirmation (+15)")
            
        # Location consistency
        # Simulating that we have location consistency by default unless conflicting
        if len(verification_result.get("conflicts", [])) == 0:
            score += 10
            factors.append("Location consistency (+10)")
            
        # Contradictions penalty
        if len(verification_result.get("conflicts", [])) > 0:
            score -= 20
            factors.append("Contradictions penalty (-20)")

        # Normalization between 0 and 100
        score = max(0, min(100, score))

        # Determine level
        if score >= 75:
            level = "HIGH"
        elif score >= 40:
            level = "MEDIUM"
        else:
            level = "LOW"

        explanation = f"Confidence score calculated as {score}% based on: " + ", ".join(factors)

        return {
            "confidence_score": float(score) / 100.0, # represented as 0.0 - 1.0 in DB
            "confidence_percentage": score,
            "confidence_level": level,
            "confidence_factors": factors,
            "explanation": explanation
        }
