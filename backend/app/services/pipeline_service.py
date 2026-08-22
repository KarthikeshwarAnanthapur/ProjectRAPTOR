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
from .timeline_service import TimelineService
from .claim_service import ClaimService
from .deduplication_service import DeduplicationService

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
        self.timeline = TimelineService()
        self.claims = ClaimService()
        self.dedup = DeduplicationService()

    async def run_pipeline_for_incident(self, incident_id: int, db: Session) -> models.Incident:
        logger.info(f"Running intelligence pipeline for incident #{incident_id}")
        
        # 1. Retrieve incident and all associated evidence
        incident = db.query(models.Incident).filter(models.Incident.id == incident_id).first()
        if not incident:
            logger.error(f"Incident #{incident_id} not found in database.")
            return None

        # Check if demo_mode is active
        if incident.demo_mode:
            logger.info(f"[DEMO MODE] Injecting scenario datasets for incident #{incident_id}")
            self._inject_demo_scenario(incident, db)
            return incident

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

        # 8. Update database incident record — track previous state for What-Changed
        old_severity = incident.severity
        old_confidence = incident.confidence
        old_priority = incident.priority
        old_people = incident.people_detected

        incident.previous_severity = old_severity
        incident.previous_confidence = old_confidence
        incident.previous_priority = old_priority
        incident.previous_people_detected = old_people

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

        # 9. Run RAG Recommendations automatically
        from .recommendation_service import RecommendationService
        rec_service = RecommendationService()
        rec_dict = await rec_service.generate_recommendations(incident_id, db)
        incident.recommendation = json.dumps(rec_dict)

        db.commit()

        # 10. Extract and verify claims (V2)
        try:
            extracted_claims = self.claims.extract_and_verify_claims(
                incident, evidence_list, obs_dict, db
            )
            if extracted_claims:
                self.timeline.record_claims_extracted(db, incident_id, len(extracted_claims))
        except Exception as e:
            logger.error(f"Claim extraction failed: {e}")

        # 11. Record severity escalation in timeline if changed
        if old_severity and old_severity != incident.severity:
            escalation_reason = f"New evidence changed severity from {old_severity} to {incident.severity}."
            incident.escalation_reason = escalation_reason
            self.timeline.record_severity_change(db, incident_id, old_severity, incident.severity, escalation_reason)
            db.commit()

        # 12. Record RAG retrieval in timeline
        chunk_count = len(rec_dict.get("retrieved_chunks", []))
        if chunk_count > 0:
            self.timeline.record_rag_retrieved(db, incident_id, chunk_count)

        # 13. Record pipeline analysis event in timeline
        self.timeline.record_pipeline_analyzed(db, incident_id, incident.severity, incident.confidence)

        # 14. Run deduplication (V2)
        try:
            dedup_count = self.dedup.link_duplicates(incident, db)
            if dedup_count > 0:
                self.timeline.record_dedup_linked(db, incident_id, dedup_count)
        except Exception as e:
            logger.error(f"Deduplication failed: {e}")

        db.refresh(incident)
        logger.info(f"Pipeline V2 complete for Incident #{incident_id}. Priority: {incident.priority}, Verification: {incident.verification_status}")
        
        return incident

    def _inject_demo_scenario(self, incident, db: Session):
        desc = (incident.description or "").lower()
        import json
        
        # Scenario 3: Conflicting Report
        if "100 people" in desc or "chemical" in desc:
            incident.people_reported = 100
            incident.possible_trapped = True
            incident.people_detected = 13
            incident.verification_status = "CONFLICTING"
            incident.verification_explanation = (
                "CONFLICTING: Fire reported in text, but visual evidence does not show any fire or smoke. | "
                "Reported population (100) is significantly higher than visual count (13)."
            )
            incident.confidence = 0.25
            incident.confidence_explanation = (
                "Confidence reduced to 25% due to severe contradictions between reported data and visual sensors."
            )
            incident.severity = "CRITICAL"
            incident.severity_score = 0.95
            incident.priority = "P1"
            
            obs_dict = {
                "fire_detected": False,
                "smoke_detected": False,
                "people_detected": 13,
                "vehicles_detected": 2,
                "location_details": "Block B chemical complex",
                "evacuation_observed": False,
                "verification_conflicts": ["Fire reported in text but visual shows no fire.", "Reported count 100 vs detected 13."],
                "confidence_factors": ["Contradictions penalization (-20%)", "No fire visual proof (-20%)"]
            }
            incident.ai_observations = json.dumps(obs_dict)
            
            rec_dict = {
                "summary": "High priority monitor dispatch triggered despite severe data conflicts.",
                "recommendations": [
                    "Deploy reconnaissance drone to verify situation scale immediately. [Source: Prototype Demonstration Knowledge Base]",
                    "Hold full medical responder group dispatch until video verification is complete. [Source: Prototype Demonstration Knowledge Base]"
                ],
                "rationale": "Mitigates high-scale potential threat while preventing resource locking on false alarms.",
                "sources": ["Prototype Demonstration Knowledge Base"],
                "retrieved_chunks": []
            }
            incident.recommendation = json.dumps(rec_dict)

        # Scenario 1: Building Fire
        elif incident.incident_type.lower() == "fire":
            incident.people_reported = 12
            incident.possible_trapped = True
            incident.people_detected = 13
            incident.verification_status = "SUPPORTED"
            incident.verification_explanation = (
                "SUPPORTED: Thermal cameras and text reports align on active fire, smoke, and trapped status."
            )
            incident.confidence = 0.91
            incident.confidence_explanation = (
                "High confidence (91%) established by visual verification of fire and matching trapped counts."
            )
            incident.severity = "CRITICAL"
            incident.severity_score = 0.95
            incident.priority = "P1"
            
            obs_dict = {
                "fire_detected": True,
                "smoke_detected": True,
                "people_detected": 13,
                "vehicles_detected": 0,
                "location_details": "Block B multi-storey structure",
                "evacuation_observed": True,
                "verification_conflicts": [],
                "confidence_factors": ["Visual confirmation (+30%)", "Location coordinates verification (+10%)", "Coherent reports (+20%)"]
            }
            incident.ai_observations = json.dumps(obs_dict)
            
            rec_dict = {
                "summary": "Critical building fire response considerations for high-occupancy structures.",
                "recommendations": [
                    "Evacuate building immediately. Direct occupants away from elevator shafts and instruct to use fire escape stairwells. [Source: Evacuation Protocol, Section 1]",
                    "Isolate gas mains and regional electric grids to prevent containment failures. [Source: Building Fire Response, Section 3]",
                    "Set up civilian assembly perimeter at least 100 meters away from structure. [Source: Evacuation Protocol, Section 1]"
                ],
                "rationale": "Prioritizes immediate evacuation of trapped civilians and containment of explosive gas/electric connections.",
                "sources": ["Building Fire Response, Section 3", "Evacuation Protocol, Section 1"],
                "retrieved_chunks": [
                    {"document_name": "building_fire.md", "section": "Section 1: Ingestion and Assessment", "score": 92, "text": "Upon confirmation of a structural building fire, dispatch operators must immediately categorize severity. If occupants are reported trapped, dispatch a P1 response code."},
                    {"document_name": "evacuation.md", "section": "Section 1: Crowd Movement Control", "score": 87, "text": "When coordinating evacuations, establish clear directional pathways. Command civilians to proceed in an orderly fashion."}
                ]
            }
            incident.recommendation = json.dumps(rec_dict)

        # Scenario 2: Road Accident
        else:
            incident.people_reported = 3
            incident.possible_trapped = False
            incident.people_detected = 3
            incident.verification_status = "SUPPORTED"
            incident.verification_explanation = (
                "SUPPORTED: Video feeds match reported passenger counts and show vehicle chassis collision."
            )
            incident.confidence = 0.85
            incident.confidence_explanation = (
                "High confidence (85%) established by video evidence analysis showing vehicle collision."
            )
            incident.severity = "HIGH"
            incident.severity_score = 0.75
            incident.priority = "P2"
            
            obs_dict = {
                "fire_detected": False,
                "smoke_detected": False,
                "people_detected": 3,
                "vehicles_detected": 2,
                "location_details": "Highway intersection",
                "evacuation_observed": False,
                "verification_conflicts": [],
                "confidence_factors": ["Video confirmation (+20%)", "Location alignment (+10%)"]
            }
            incident.ai_observations = json.dumps(obs_dict)
            
            rec_dict = {
                "summary": "High priority vehicular collision response considerations.",
                "recommendations": [
                    "Deploy safety barriers at least 200 meters ahead of accident scene to divert highway traffic. [Source: Road Accident Response, Section 1]",
                    "Assess chassis stability using stabilization blocks before deploying jaws-of-life cutters. [Source: Road Accident Response, Section 2]",
                    "Triage victims immediately using START method to classify treatment priority. [Source: Medical Response, Section 1]"
                ],
                "rationale": "Focuses on scene security for incoming responders and prevents chassis slips during passenger extrication.",
                "sources": ["Road Accident Response, Section 1", "Road Accident Response, Section 2", "Medical Response, Section 1"],
                "retrieved_chunks": [
                    {"document_name": "road_accident.md", "section": "Section 1: Scene Safety and Security", "score": 91, "text": "Deploy highway service units to establish a safety barrier around the collision site. Position warning signs 200 meters ahead."},
                    {"document_name": "medical_response.md", "section": "Section 1: Triage Classification", "score": 84, "text": "Triage victims at the assembly area immediately using the START method."}
                ]
            }
            incident.recommendation = json.dumps(rec_dict)

        db.commit()
        db.refresh(incident)
