import json
import logging
import math
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from .. import models

logger = logging.getLogger(__name__)

# Default resource types recommended per incident type
INCIDENT_RESOURCE_MAP = {
    "fire": ["fire_unit", "ambulance", "police"],
    "building fire": ["fire_unit", "ambulance", "police", "rescue_team"],
    "industrial fire": ["fire_unit", "hazmat", "ambulance", "police"],
    "chemical": ["hazmat", "ambulance", "police", "fire_unit"],
    "hazardous spill": ["hazmat", "ambulance", "police"],
    "vehicle accident": ["ambulance", "police", "rescue_team"],
    "road accident": ["ambulance", "police", "rescue_team"],
    "flood": ["rescue_team", "ambulance", "police"],
    "natural disaster": ["rescue_team", "ambulance", "police", "medical_team"],
    "medical emergency": ["ambulance", "medical_team"],
    "building collapse": ["rescue_team", "ambulance", "fire_unit", "medical_team"],
    "crowd crush": ["police", "ambulance", "medical_team"],
    "railway accident": ["ambulance", "police", "rescue_team", "fire_unit"],
    "electrical fire": ["fire_unit", "ambulance", "police"],
    "gas leak": ["hazmat", "fire_unit", "ambulance", "police"],
    "default": ["ambulance", "police"]
}


def _haversine_km(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))


SIMULATED_RESOURCES = [
    {"resource_type": "fire_unit", "name": "Fire Unit 01", "unit_number": "01", "status": "available", "latitude": 17.3920, "longitude": 78.4800, "capabilities": ["firefighting", "rescue"]},
    {"resource_type": "fire_unit", "name": "Fire Unit 02", "unit_number": "02", "status": "available", "latitude": 17.3750, "longitude": 78.5100, "capabilities": ["firefighting", "hazmat_basic"]},
    {"resource_type": "fire_unit", "name": "Fire Unit 03", "unit_number": "03", "status": "busy", "latitude": 17.4100, "longitude": 78.4600, "capabilities": ["firefighting"]},
    {"resource_type": "ambulance", "name": "Ambulance 01", "unit_number": "01", "status": "available", "latitude": 17.3880, "longitude": 78.4850, "capabilities": ["ems", "trauma"]},
    {"resource_type": "ambulance", "name": "Ambulance 02", "unit_number": "02", "status": "available", "latitude": 17.3700, "longitude": 78.4950, "capabilities": ["ems"]},
    {"resource_type": "ambulance", "name": "Ambulance 03", "unit_number": "03", "status": "en_route", "latitude": 17.3600, "longitude": 78.5200, "capabilities": ["ems", "critical_care"]},
    {"resource_type": "ambulance", "name": "Ambulance 04", "unit_number": "04", "status": "available", "latitude": 17.4050, "longitude": 78.4700, "capabilities": ["ems"]},
    {"resource_type": "police", "name": "Police Unit 11", "unit_number": "11", "status": "available", "latitude": 17.3830, "longitude": 78.4820, "capabilities": ["crowd_control", "perimeter"]},
    {"resource_type": "police", "name": "Police Unit 12", "unit_number": "12", "status": "busy", "latitude": 17.3950, "longitude": 78.4750, "capabilities": ["crowd_control", "traffic"]},
    {"resource_type": "police", "name": "Police Unit 13", "unit_number": "13", "status": "available", "latitude": 17.3650, "longitude": 78.5050, "capabilities": ["crowd_control"]},
    {"resource_type": "rescue_team", "name": "Rescue Team Alpha", "unit_number": "A", "status": "available", "latitude": 17.3900, "longitude": 78.4900, "capabilities": ["urban_rescue", "confined_space"]},
    {"resource_type": "rescue_team", "name": "Rescue Team Beta", "unit_number": "B", "status": "available", "latitude": 17.3780, "longitude": 78.5020, "capabilities": ["water_rescue", "rope_rescue"]},
    {"resource_type": "medical_team", "name": "Medical Team 01", "unit_number": "01", "status": "available", "latitude": 17.3860, "longitude": 78.4880, "capabilities": ["triage", "field_surgery"]},
    {"resource_type": "hazmat", "name": "HazMat Unit 01", "unit_number": "01", "status": "available", "latitude": 17.3820, "longitude": 78.4960, "capabilities": ["chemical", "decontamination", "hazmat_full"]},
    {"resource_type": "hazmat", "name": "HazMat Unit 02", "unit_number": "02", "status": "offline", "latitude": 17.4000, "longitude": 78.4680, "capabilities": ["chemical", "bio"]},
]


class ResourceService:
    """
    Simulated resource management layer for RAPTOR V2.
    Provides resource availability, proximity, and recommendation.
    """

    def seed_resources(self, db: Session):
        """Initialize simulated resources in the database if not already seeded."""
        existing = db.query(models.Resource).count()
        if existing >= len(SIMULATED_RESOURCES):
            return
        for r in SIMULATED_RESOURCES:
            res = models.Resource(
                resource_type=r["resource_type"],
                name=r["name"],
                unit_number=r["unit_number"],
                status=r["status"],
                latitude=r["latitude"],
                longitude=r["longitude"],
                capabilities=json.dumps(r.get("capabilities", []))
            )
            db.add(res)
        db.commit()
        logger.info(f"Seeded {len(SIMULATED_RESOURCES)} simulated resources")

    def get_all_resources(self, db: Session) -> List[Dict[str, Any]]:
        self.seed_resources(db)
        resources = db.query(models.Resource).all()
        result = []
        for r in resources:
            result.append({
                "id": r.id, "resource_type": r.resource_type, "name": r.name,
                "status": r.status, "latitude": r.latitude, "longitude": r.longitude,
                "current_assignment": r.current_assignment, "unit_number": r.unit_number,
                "capabilities": r.capabilities, "distance_km": None
            })
        return result

    def get_resources_for_incident(self, incident: models.Incident, db: Session) -> Dict[str, Any]:
        """Return recommended and available resources for an incident."""
        self.seed_resources(db)
        incident_type_lower = incident.incident_type.lower()
        recommended_types = INCIDENT_RESOURCE_MAP.get(incident_type_lower, INCIDENT_RESOURCE_MAP["default"])

        all_resources = db.query(models.Resource).all()
        result = {
            "recommended_types": recommended_types,
            "resources_by_type": {},
            "summary": []
        }

        for res_type in recommended_types:
            typed_resources = [r for r in all_resources if r.resource_type == res_type]
            typed_with_dist = []
            for r in typed_resources:
                dist = _haversine_km(incident.latitude, incident.longitude, r.latitude, r.longitude)
                typed_with_dist.append({
                    "id": r.id, "resource_type": r.resource_type, "name": r.name,
                    "status": r.status, "distance_km": round(dist, 2),
                    "unit_number": r.unit_number, "capabilities": r.capabilities,
                    "current_assignment": r.current_assignment
                })
            typed_with_dist.sort(key=lambda x: x["distance_km"])
            result["resources_by_type"][res_type] = typed_with_dist

            available = [r for r in typed_with_dist if r["status"] == "available"]
            busy = [r for r in typed_with_dist if r["status"] == "busy"]
            en_route = [r for r in typed_with_dist if r["status"] == "en_route"]
            nearest = typed_with_dist[0] if typed_with_dist else None

            result["summary"].append({
                "type": res_type,
                "total": len(typed_resources),
                "available_count": len(available),
                "nearest": nearest,
                "availability_status": "available" if available else ("en_route" if en_route else "unavailable")
            })

        return result
