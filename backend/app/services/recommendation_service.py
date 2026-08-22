import logging
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from .. import models
from .vector_storage import VectorStorage
from .llm_provider import get_llm_provider

logger = logging.getLogger(__name__)

class RecommendationService:
    """
    Retrieves knowledge base protocols and prompts LLM to generate
    highly grounded, safety-framed dispatcher suggestions with source tracing.
    """
    def __init__(self):
        logger.info("Initializing Recommendation Service")
        self.vector_store = VectorStorage()

    async def generate_recommendations(self, incident_id: int, db: Session) -> Dict[str, Any]:
        logger.info(f"Generating decision support recommendation for incident #{incident_id}")
        
        # 1. Load incident
        incident = db.query(models.Incident).filter(models.Incident.id == incident_id).first()
        if not incident:
            return {"status": "error", "message": "Incident not found"}

        # 2. Construct retrieval query based on incident characteristics
        query_text = (
            f"{incident.incident_type} fire smoke crash accident trapped people affected: "
            f"{incident.description or ''}"
        )
        logger.info(f"RAG query constructed: '{query_text}'")

        # 3. Retrieve relevant chunks
        chunks = self.vector_store.retrieve_relevant_chunks(query_text)
        
        # 4. RAG Fallback: If no protocols meet the threshold, return standard notice
        if not chunks:
            logger.warning("No relevant protocols met the similarity threshold. Triggering RAG Fallback.")
            return {
                "summary": "RAG Fallback Triggered",
                "recommendations": [
                    "No sufficiently relevant protocol was found in the RAPTOR knowledge base."
                ],
                "rationale": "All emergency response manuals in index fell below the configured similarity threshold.",
                "sources": [],
                "retrieved_chunks": []
            }

        # 5. Format prompt with context constraints
        retrieved_context = ""
        retrieved_list = []
        for idx, c in enumerate(chunks):
            retrieved_context += (
                f"\n--- Document Chunk {idx+1} ---\n"
                f"Source: {c['document_name']}, Section: {c['section']}\n"
                f"Text: {c['text']}\n"
            )
            retrieved_list.append({
                "document_name": c["document_name"],
                "section": c["section"],
                "score": round(c.get("relevance_score", 0.0) * 100),
                "text": c["text"]
            })

        system_instruction = (
            "You are the RAPTOR decision-support system helper. Synthesize a response consideration guide.\n"
            "CRITICAL INSTRUCTIONS:\n"
            "1. You may ONLY use the retrieved protocol material to generate recommendations.\n"
            "2. Do NOT invent procedures. Do NOT claim absolute certainty.\n"
            "3. Every recommendation must be framed as a suggested consideration rather than guaranteed rules.\n"
            "4. Append the source details [Source: document_name, Section: section] to each list item.\n"
            "5. Output standard JSON format with keys: summary, recommendations (list of strings), rationale, sources (list of strings)."
        )

        prompt = (
            f"Incident Profile: Type: {incident.incident_type}, Severity: {incident.severity}, "
            f"Trapped: {incident.possible_trapped}, Description: {incident.description}\n"
            f"Retrieved Protocols Context:\n{retrieved_context}\n"
        )

        # 6. Execute grounded LLM generation
        llm = get_llm_provider()
        response_dict = llm.generate_json_response(prompt, system_instruction)
        
        # Inject retrieved chunks information for dashboard tracing
        response_dict["retrieved_chunks"] = retrieved_list
        return response_dict
