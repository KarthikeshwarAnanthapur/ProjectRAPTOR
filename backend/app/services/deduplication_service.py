import json
import logging
import math
import re
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from .. import models

logger = logging.getLogger(__name__)

GEO_PROXIMITY_KM = 2.0        # incidents within 2 km are candidates
TIME_WINDOW_MINUTES = 120     # incidents within 2 hours are candidates
SIMILARITY_THRESHOLD = 0.25   # TF-IDF cosine threshold


def _haversine_km(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))


def _tokenize(text):
    return re.findall(r"\w+", (text or "").lower())


def _cosine_similarity(text1, text2):
    t1 = _tokenize(text1)
    t2 = _tokenize(text2)
    if not t1 or not t2:
        return 0.0
    vocab = set(t1) | set(t2)
    tf1 = {w: t1.count(w) for w in vocab}
    tf2 = {w: t2.count(w) for w in vocab}
    dot = sum(tf1[w] * tf2.get(w, 0) for w in vocab)
    mag1 = math.sqrt(sum(v**2 for v in tf1.values()))
    mag2 = math.sqrt(sum(v**2 for v in tf2.values()))
    if mag1 == 0 or mag2 == 0:
        return 0.0
    return dot / (mag1 * mag2)


class DeduplicationService:
    """
    Detects and links duplicate incident reports.
    Uses geographic proximity + timestamp window + semantic similarity.
    """

    def find_duplicate_candidates(self, incident: models.Incident, db: Session) -> List[Tuple[models.Incident, float, str]]:
        """Return list of (candidate_incident, similarity_score, reason) tuples."""
        candidates = []
        all_incidents = (
            db.query(models.Incident)
            .filter(models.Incident.id != incident.id)
            .filter(models.Incident.status != "resolved")
            .all()
        )
        for other in all_incidents:
            reasons = []
            score = 0.0

            # 1. Geographic proximity
            dist_km = _haversine_km(incident.latitude, incident.longitude, other.latitude, other.longitude)
            if dist_km > GEO_PROXIMITY_KM:
                continue  # too far
            geo_score = max(0, 1.0 - (dist_km / GEO_PROXIMITY_KM))
            score += geo_score * 0.4
            reasons.append(f"Geographic proximity ({dist_km:.1f} km)")

            # 2. Time window
            time_diff = abs((incident.timestamp - other.timestamp).total_seconds() / 60)
            if time_diff > TIME_WINDOW_MINUTES:
                continue  # too far in time
            time_score = max(0, 1.0 - (time_diff / TIME_WINDOW_MINUTES))
            score += time_score * 0.2
            reasons.append(f"Time proximity ({time_diff:.0f} min apart)")

            # 3. Incident type match
            if incident.incident_type.lower() == other.incident_type.lower():
                score += 0.2
                reasons.append("Matching incident type")

            # 4. Semantic similarity
            sem_score = _cosine_similarity(
                (incident.description or "") + " " + incident.incident_type,
                (other.description or "") + " " + other.incident_type
            )
            score += sem_score * 0.2
            if sem_score > SIMILARITY_THRESHOLD:
                reasons.append(f"Semantic similarity ({sem_score:.2f})")

            if score >= 0.45:  # overall threshold
                candidates.append((other, round(score, 3), "; ".join(reasons)))

        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates

    def link_duplicates(self, primary_incident: models.Incident, db: Session) -> int:
        """Find and link duplicate reports to this incident. Returns count of links created."""
        candidates = self.find_duplicate_candidates(primary_incident, db)
        linked_count = 0
        for candidate, score, reason in candidates:
            # Check if already linked
            existing = db.query(models.DuplicateLink).filter(
                models.DuplicateLink.primary_incident_id == primary_incident.id,
                models.DuplicateLink.duplicate_incident_id == candidate.id
            ).first()
            if not existing:
                link = models.DuplicateLink(
                    primary_incident_id=primary_incident.id,
                    duplicate_incident_id=candidate.id,
                    similarity_score=score,
                    dedup_reason=reason
                )
                db.add(link)
                linked_count += 1
                logger.info(f"Incident #{primary_incident.id} linked to duplicate #{candidate.id} (score: {score})")
        if linked_count > 0:
            # Update report count
            primary_incident.report_count = (primary_incident.report_count or 1) + linked_count
            db.commit()
        return linked_count
