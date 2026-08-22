import datetime
import json
import logging
import re
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from .. import models

logger = logging.getLogger(__name__)

STATUS_SUPPORTED = "SUPPORTED"
STATUS_PARTIALLY = "PARTIALLY_SUPPORTED"
STATUS_CONFLICTING = "CONFLICTING"
STATUS_UNVERIFIED = "UNVERIFIED"
STATUS_INSUFFICIENT = "INSUFFICIENT_EVIDENCE"


def _extract_claims_heuristic(incident_type, description, ai_observations):
    """Extract factual claims from incident text and AI observations."""
    text = (description or "").lower()
    claims = []
    if "fire" in text or "flame" in text or "burning" in text or ai_observations.get("fire_detected"):
        claims.append({"text": "Fire is present at the scene", "type": "fire_presence"})
    if "smoke" in text or ai_observations.get("smoke_detected"):
        claims.append({"text": "Smoke detected at the scene", "type": "smoke"})
    if any(w in text for w in ["building", "floor", "structure", "school", "hospital", "warehouse", "factory"]):
        claims.append({"text": "A structure or building is affected", "type": "structure_affected"})
    if "trapped" in text or "stuck" in text:
        numbers = re.findall(r"\d+", text)
        cnt = int(numbers[0]) if numbers else None
        if cnt:
            claims.append({"text": f"{cnt} people are trapped", "type": "people_trapped", "count": cnt})
        else:
            claims.append({"text": "People are trapped at the scene", "type": "people_trapped"})
    if any(w in text for w in ["chemical", "hazmat", "gas leak", "toxic", "spill", "fumes"]):
        claims.append({"text": "Hazardous material or chemical involved", "type": "hazmat"})
    if any(w in text for w in ["evacuate", "evacuation", "fleeing", "running out"]) or ai_observations.get("evacuation_observed"):
        claims.append({"text": "Evacuation is underway", "type": "evacuation"})
    if ai_observations.get("vehicles_detected", 0) > 1 or "collision" in text or "accident" in text or "crash" in text:
        claims.append({"text": "Multiple vehicles are involved", "type": "vehicles"})
    if any(w in text for w in ["injured", "casualties", "wounded", "hurt"]):
        claims.append({"text": "Casualties or injuries reported", "type": "casualties"})
    if any(w in text for w in ["flood", "submerged", "overflow", "waterlogged"]):
        claims.append({"text": "Flooding or significant water accumulation reported", "type": "flood"})
    if any(w in text for w in ["collapse", "collapsed", "rubble", "debris"]):
        claims.append({"text": "Structural collapse has occurred", "type": "collapse"})
    return claims


def _verify_claim(claim, evidence_list, ai_obs, description):
    """Verify a single claim against available evidence."""
    claim_type = claim.get("type", "")
    claim_text = claim["text"]
    has_image = any(e["type"] == "image" for e in evidence_list)
    has_video = any(e["type"] == "video" for e in evidence_list)
    has_audio = any(e["type"] == "audio" for e in evidence_list)
    visual_fire = ai_obs.get("fire_detected", False)
    visual_smoke = ai_obs.get("smoke_detected", False)
    visual_people = ai_obs.get("people_detected", 0)
    visual_vehicles = ai_obs.get("vehicles_detected", 0)
    visual_evacuation = ai_obs.get("evacuation_observed", False)
    supporting = []
    contradicting = []
    source_count = 0
    status = STATUS_UNVERIFIED
    confidence = 0.35

    if claim_type == "fire_presence":
        if visual_fire:
            supporting.append("Visual evidence confirms fire")
            source_count += 1
        if visual_smoke:
            supporting.append("Smoke detected visually")
        if "fire" in description.lower():
            supporting.append("Text report mentions fire")
            source_count += 1
        if has_image and not visual_fire:
            contradicting.append("Image evidence does not show active fire")
        if visual_fire and source_count >= 2:
            status, confidence = STATUS_SUPPORTED, 0.92
        elif visual_fire or source_count >= 1:
            status, confidence = STATUS_PARTIALLY, 0.65
        elif has_image and not visual_fire:
            status, confidence = STATUS_CONFLICTING, 0.25
        else:
            status, confidence = STATUS_UNVERIFIED, 0.40

    elif claim_type == "smoke":
        if visual_smoke:
            supporting.append("Smoke confirmed by visual analysis")
            source_count += 1
        if "smoke" in description.lower():
            supporting.append("Smoke mentioned in text report")
            source_count += 1
        if source_count >= 2:
            status, confidence = STATUS_SUPPORTED, 0.88
        elif source_count == 1:
            status, confidence = STATUS_PARTIALLY, 0.60
        else:
            status, confidence = STATUS_UNVERIFIED, 0.35

    elif claim_type == "people_trapped":
        count = claim.get("count")
        if count and count > 10 and visual_people > 0:
            ratio = count / max(visual_people, 1)
            if ratio > 5:
                contradicting.append(f"Reported count ({count}) far exceeds visual detection ({visual_people})")
                status = STATUS_CONFLICTING
                confidence = max(0.10, 0.40 - (ratio * 0.03))
            elif ratio > 2:
                supporting.append(f"Text reports {count} trapped")
                status, confidence = STATUS_PARTIALLY, 0.45
            else:
                supporting.append(f"Visual detection supports count (~{visual_people})")
                status, confidence = STATUS_SUPPORTED, 0.78
        elif "trapped" in description.lower():
            supporting.append("Text report indicates trapped persons")
            if has_audio:
                supporting.append("Voice report supports trapped status")
                source_count += 1
            status, confidence = STATUS_PARTIALLY, 0.55
        else:
            status, confidence = STATUS_INSUFFICIENT, 0.30
        source_count = max(source_count, 1)

    elif claim_type == "structure_affected":
        supporting.append("Text report references a structure")
        source_count += 1
        if visual_fire or visual_smoke:
            supporting.append("Visual hazard confirms structure is endangered")
            source_count += 1
        status = STATUS_SUPPORTED if source_count >= 2 else STATUS_PARTIALLY
        confidence = 0.82 if source_count >= 2 else 0.60

    elif claim_type == "evacuation":
        if visual_evacuation:
            supporting.append("Visual analysis confirms evacuation activity")
            source_count += 1
        if any(w in description.lower() for w in ["evacuate", "fleeing", "running"]):
            supporting.append("Text report describes evacuation")
            source_count += 1
        if source_count >= 2:
            status, confidence = STATUS_SUPPORTED, 0.87
        elif source_count == 1:
            status, confidence = STATUS_PARTIALLY, 0.58
        else:
            status, confidence = STATUS_UNVERIFIED, 0.35

    elif claim_type == "vehicles":
        if visual_vehicles >= 2:
            supporting.append(f"Visual analysis detected {visual_vehicles} vehicle(s)")
            source_count += 2
        elif visual_vehicles == 1:
            supporting.append("One vehicle detected visually")
            source_count += 1
        if source_count >= 2:
            status, confidence = STATUS_SUPPORTED, 0.84
        elif source_count == 1:
            status, confidence = STATUS_PARTIALLY, 0.62
        else:
            status, confidence = STATUS_UNVERIFIED, 0.40

    else:
        supporting.append("Mentioned in incident report")
        source_count = 1
        status = STATUS_PARTIALLY if (has_image or has_video) else STATUS_UNVERIFIED
        confidence = 0.50 if (has_image or has_video) else 0.35

    prefix_map = {
        STATUS_SUPPORTED: "Evidence-supported.",
        STATUS_PARTIALLY: "Partially supported.",
        STATUS_CONFLICTING: "Conflicting evidence detected.",
        STATUS_UNVERIFIED: "Unverified — insufficient evidence.",
        STATUS_INSUFFICIENT: "Insufficient evidence to verify."
    }
    parts = []
    if supporting:
        parts.append("Supporting: " + "; ".join(supporting))
    if contradicting:
        parts.append("Contradicting: " + "; ".join(contradicting))
    explanation = prefix_map.get(status, "") + (" " + " | ".join(parts) if parts else "")

    return {
        "text": claim_text, "status": status, "confidence": round(confidence, 2),
        "supporting_evidence": json.dumps(supporting),
        "contradicting_evidence": json.dumps(contradicting),
        "source_count": max(source_count, 1), "explanation": explanation
    }


class ClaimService:
    """
    Extracts individual factual claims from incident reports and evidence,
    then verifies each claim against available multi-source evidence.
    """

    def extract_and_verify_claims(self, incident, evidence_list, ai_observations, db):
        logger.info(f"Extracting claims for Incident #{incident.id}")
        ev_summary = []
        for ev in evidence_list:
            analysis = {}
            if ev.analysis:
                try:
                    analysis = json.loads(ev.analysis)
                except Exception:
                    pass
            ev_summary.append({"type": ev.type, "analysis": analysis})
        raw_claims = _extract_claims_heuristic(incident.incident_type, incident.description or "", ai_observations)
        if not raw_claims:
            return []
        db.query(models.Claim).filter(models.Claim.incident_id == incident.id).delete()
        persisted = []
        for raw in raw_claims:
            v = _verify_claim(raw, ev_summary, ai_observations, incident.description or "")
            obj = models.Claim(
                incident_id=incident.id,
                text=v["text"], status=v["status"], confidence=v["confidence"],
                supporting_evidence=v["supporting_evidence"],
                contradicting_evidence=v["contradicting_evidence"],
                source_count=v["source_count"], explanation=v["explanation"]
            )
            db.add(obj)
            persisted.append(obj)
        db.commit()
        logger.info(f"Persisted {len(persisted)} claims for Incident #{incident.id}")
        return persisted

    def get_claims(self, db, incident_id):
        return db.query(models.Claim).filter(models.Claim.incident_id == incident_id).all()
