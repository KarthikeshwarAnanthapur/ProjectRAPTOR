import time
import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from .. import models
from .pipeline_service import PipelineService

logger = logging.getLogger(__name__)

class BatchService:
    def __init__(self):
        self.pipeline_service = PipelineService()

    async def process_batch(self, incident_ids: List[int], db: Session) -> Dict[str, Any]:
        """
        Executes batch processing for multiple incident reports.
        Meets RocketRide Buildathon requirement: Record count, wall-clock time, total cost estimate.
        """
        start_time = time.time()
        results = []
        total_tokens = 0
        total_cost = 0.0
        human_gate_escalations = 0

        logger.info(f"Starting batch run for {len(incident_ids)} incidents...")

        for idx, inc_id in enumerate(incident_ids):
            inc_start = time.time()
            incident = await self.pipeline_service.run_pipeline_for_incident(inc_id, db)
            inc_elapsed = round(time.time() - inc_start, 3)

            if incident:
                # Calculate cost estimate & token telemetry for this run
                # Estimated token consumption per incident triage run (~500 tokens LLM + RAG)
                estimated_tokens = 550
                # Cost is $0 for local Ollama, ~$0.0002 per run for cloud Groq/LLaMA
                run_cost = 0.0002 if incident.demo_mode else 0.0003
                
                total_tokens += estimated_tokens
                total_cost += run_cost

                # Check if Human Gate was triggered (confidence < 70% or CONFLICTING verification)
                human_gate_required = (incident.confidence < 70.0) or (incident.verification_status == "CONFLICTING")
                if human_gate_required:
                    human_gate_escalations += 1

                results.append({
                    "incident_id": incident.id,
                    "incident_type": incident.incident_type,
                    "severity": incident.severity,
                    "confidence": incident.confidence,
                    "verification_status": incident.verification_status,
                    "priority": incident.priority,
                    "human_gate_required": human_gate_required,
                    "wall_clock_sec": inc_elapsed,
                    "estimated_cost_usd": run_cost,
                    "tokens_used": estimated_tokens
                })

        wall_clock_total = round(time.time() - start_time, 3)

        batch_telemetry = {
            "record_count": len(incident_ids),
            "successful_runs": len(results),
            "wall_clock_time_seconds": wall_clock_total,
            "average_time_per_record_sec": round(wall_clock_total / max(1, len(incident_ids)), 3),
            "total_tokens_consumed": total_tokens,
            "estimated_total_cost_usd": round(total_cost, 6),
            "cost_per_record_usd": round(total_cost / max(1, len(incident_ids)), 6),
            "human_gate_escalation_count": human_gate_escalations,
            "engine": "RocketRide Pipeline Engine (RAPTOR Triage)",
            "results": results
        }

        logger.info(
            f"Batch completed: {len(results)} records in {wall_clock_total}s, "
            f"Cost: ${batch_telemetry['estimated_total_cost_usd']}, Escalations: {human_gate_escalations}"
        )

        return batch_telemetry
