import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class PriorityService:
    """
    Priority assessment engine for dispatch resource planning.
    Classifies incidents into P1, P2, P3 responses.
    """
    def __init__(self):
        logger.info("Initializing Priority Service")

    def calculate_priority(
        self,
        severity: str,
        possible_trapped: bool,
        verification_status: str
    ) -> Dict[str, Any]:
        """
        Calculates P1 (Urgent/Immediate), P2 (High), P3 (Medium/Low) priorities.
        """
        reasons = []
        
        # P1 (Immediate Dispatch)
        if possible_trapped and verification_status != "CONFLICTING":
            level = "P1"
            reasons.append("Trapped civilians confirmed with consistent evidence. Immediate life safety threat.")
        elif severity == "CRITICAL":
            level = "P1"
            reasons.append("Critical scale hazard. Immediate response dispatch required.")
            
        # P2 (High Priority Dispatch)
        elif severity == "HIGH" or (severity == "MEDIUM" and verification_status == "SUPPORTED"):
            level = "P2"
            reasons.append("High severity threat. Coordinate rapid support response.")
            
        # P3 (Routine/Monitor Dispatch)
        else:
            level = "P3"
            if verification_status == "CONFLICTING":
                reasons.append("High conflict in reports. Deploy single unit for reconnaissance first.")
            else:
                reasons.append("Low threat level. Process via standard routine protocols.")

        return {
            "priority": level,
            "explanation": " ".join(reasons)
        }
