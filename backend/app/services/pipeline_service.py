import json
import logging
from sqlalchemy.orm import Session
from .. import models

from .vision_service import VisionService
from .video_service import VideoService
from .speech_service import SpeechService
from .llm_service import LLMService
from .verification_service import VerificationService
from .confidence_service import ConfidenceService
from .severity_service import SeverityService
from .priority_service import PriorityService

logger = logging.getLogger(__name__)

class PipelineService:
    def __init__(self):
        self.vision = VisionService()
        self.video = VideoService()
        self.speech = SpeechService()
        self.llm = LLMService()
        self.verification = VerificationService()
        self.confidence = ConfidenceService()
        self.severity = SeverityService()
        self.priority = PriorityService()

    async def run_pipeline_for_incident(self, incident_id: int, db: Session) -> models.Incident:
        logger.info(f"Running intelligence pipeline for incident #{incident_id}")
        
        # 1. Retrieve incident and all associated evidence
        incident = db.query(models.Incident).filter(models.Incident.id == incident_id).first()
        if not incident:
            logger.error(f"Incident #{incident_id} not found in database.")
            return None

        # Get evidence
        evidence_list = db.query(models.Evidence).filter(models.Evidence.incident_id == incident_id).all()
        
        # 2. Process unprocessed evidence
        evidence_summary = []
        people_detected_list = []
        vehicles_detected_list = []
        fire_detected = False
        smoke_detected = False

        for ev in evidence_list:
            analysis_dict = {}
            if ev.analysis:
                try:
                    analysis_dict = json.loads(ev.analysis)
                except Exception:
                    pass

            # If evidence has not been analyzed or is in default/empty state, run perception
            # Wait, or if it was just uploaded, re-run analysis to make sure we have structured data
            if not analysis_dict or analysis_dict.get("processing_status") != "completed":
                logger.info(f"Analyzing unprocessed evidence #{ev.id} (type: {ev.type})")
                if ev.type == "image":
                    analysis_dict = await self.vision.analyze_image(ev.file_path)
                elif ev.type == "video":
                    analysis_dict = await self.video.analyze_video(ev.file_path)
                elif ev.type == "audio":
                    analysis_dict = await self.speech.transcribe_audio(ev.file_path)
                
                # Mark as completed
                analysis_dict["processing_status"] = "completed"
                ev.analysis = json.dumps(analysis_dict)
                db.add(ev)

            evidence_summary.append({
                "type": ev.type,
                "analysis": analysis_dict
            })

            # Extract counts for aggregation
            if ev.type == "image":
                people_detected_list.append(analysis_dict.get("people_detected", 0))
                vehicles_detected_list.append(analysis_dict.get("vehicles_detected", 0))
                if analysis_dict.get("fire_detected"):
                    fire_detected = True
                if analysis_dict.get("smoke_detected"):
                    smoke_detected = True
            elif ev.type == "video":
                people_detected_list.append(analysis_dict.get("people_estimate", 0))
                vehicles_detected_list.append(analysis_dict.get("vehicles_estimate", 0))
                if analysis_dict.get("fire_detected"):
                    fire_detected = True
                if analysis_dict.get("smoke_detected"):
                    smoke_detected = True

        # Aggregate counts
        max_people_detected = max(people_detected_list) if people_detected_list else 0
        max_vehicles_detected = max(vehicles_detected_list) if vehicles_detected_list else 0

        # 3. If no text evidence exists, create text analysis using the incident description
        # This triggers the LLM structuring for the incident report itself!
        text_structure = self.llm.query_llm_json(
            prompt=f"Incident Type: {incident.incident_type}. Description: {incident.description}",
            system_instruction=(
                "You are the RAPTOR Text Extraction Module. Extract structured information from the report. "
                "Output JSON format with keys: incident_type, location_description, evacuation_observed (boolean), "
                "possible_trapped_person (boolean), people_reported (integer)."
            )
        )

        evidence_summary.append({
            "type": "text",
            "analysis": text_structure
        })

        # Update initial civilian reported metrics from the LLM text analysis
        incident.people_reported = text_structure.get("people_reported", incident.people_reported)
        incident.possible_trapped = text_structure.get("possible_trapped_person", incident.possible_trapped)

        # 4. Run Verification Engine
        verification_result = self.verification.verify_incident_profile(
            incident.incident_type, incident.description, evidence_summary
        )

        # 5. Run Confidence Engine
        confidence_result = self.confidence.calculate_confidence(
            evidence_summary, verification_result
        )

        # 6. Run Severity Engine
        severity_result = self.severity.assess_severity(
            incident.incident_type, incident.description, evidence_summary
        )

        # 7. Run Priority Engine
        priority_result = self.priority.calculate_priority(
            severity_result["severity"], incident.possible_trapped, verification_result["verification_status"]
        )

        # 8. Update database incident record
        incident.people_detected = max_people_detected
        incident.verification_status = verification_result["verification_status"]
        incident.verification_explanation = verification_result["explanation"]
        
        incident.confidence = confidence_result["confidence_score"]
        incident.confidence_explanation = confidence_result["explanation"]
        
        incident.severity = severity_result["severity"]
        incident.severity_score = severity_result["severity_score"]
        
        incident.priority = priority_result["priority"]

        # Compile comprehensive observations dictionary
        obs_dict = {
            "fire_detected": fire_detected,
            "smoke_detected": smoke_detected,
            "people_detected": max_people_detected,
            "vehicles_detected": max_vehicles_detected,
            "location_details": text_structure.get("location_description", "unknown"),
            "evacuation_observed": text_structure.get("evacuation_observed", False),
            "verification_conflicts": verification_result["conflicts"],
            "confidence_factors": confidence_result["confidence_factors"]
        }
        incident.ai_observations = json.dumps(obs_dict)

        # Run RAG Recommendations automatically
        from .recommendation_service import RecommendationService
        rec_service = RecommendationService()
        rec_dict = await rec_service.generate_recommendations(incident_id, db)
        incident.recommendation = json.dumps(rec_dict)

        db.commit()
        db.refresh(incident)
        logger.info(f"Pipeline processing complete for Incident #{incident_id}. Priority: {incident.priority}, Verification: {incident.verification_status}")
        
        return incident
