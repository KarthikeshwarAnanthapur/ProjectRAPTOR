import os
import json
import urllib.request
import urllib.error
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class LLMProvider(ABC):
    @abstractmethod
    def generate_json_response(self, prompt: str, system_instruction: str) -> dict:
        pass

class GroqProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model or "llama3-8b-8192"
        self.endpoint = "https://api.groq.com/openai/v1/chat/completions"

    def generate_json_response(self, prompt: str, system_instruction: str) -> dict:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_instruction + " You must return a valid JSON object ONLY."},
                {"role": "user", "content": prompt}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1
        }
        
        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.endpoint,
            data=data_bytes,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            method="POST"
        )
        
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                res_body = json.loads(response.read().decode("utf-8"))
                content = res_body["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception as e:
            logger.error(f"Groq provider request failed: {e}. Falling back to mock generator.")
            return MockProvider().generate_json_response(prompt, system_instruction)

class MockProvider(LLMProvider):
    def generate_json_response(self, prompt: str, system_instruction: str) -> dict:
        """
        Generates structured response considerations mimicking LLaMA model synthesis.
        """
        logger.warning("Using Mock LLM Provider fallback.")
        prompt_lower = prompt.lower()
        
        # Scenarios mapping
        if "type: fire" in prompt_lower:
            return {
                "summary": "Coordinated building fire response considerations for high-occupancy structures.",
                "recommendations": [
                    "Evacuate building immediately. Direct occupants away from elevator shafts and instruct to use fire escape stairwells. [Source: Evacuation Protocol, Section 1]",
                    "Isolate gas mains and regional electric grids to prevent containment failures. [Source: Building Fire Response, Section 3]",
                    "Set up civilian assembly perimeter at least 100 meters away from structure. [Source: Evacuation Protocol, Section 1]"
                ],
                "rationale": "Prioritizes immediate evacuation of trapped civilians and containment of explosive gas/electric connections.",
                "sources": ["Building Fire Response, Section 3", "Evacuation Protocol, Section 1"]
            }
        elif "accident" in prompt_lower or "crash" in prompt_lower:
            return {
                "summary": "Coordinated vehicular collision response considerations.",
                "recommendations": [
                    "Deploy safety barriers at least 200 meters ahead of accident scene to divert highway traffic. [Source: Road Accident Response, Section 1]",
                    "Assess chassis stability using stabilization blocks before deploying jaws-of-life cutters. [Source: Road Accident Response, Section 2]"
                ],
                "rationale": "Focuses on scene security for incoming responders and prevents chassis slips during passenger extrication.",
                "sources": ["Road Accident Response, Section 1", "Road Accident Response, Section 2"]
            }
        else:
            return {
                "summary": "Standard dispatch response checklist.",
                "recommendations": [
                    "Establish visual contact and confirm scale of the reported scene. [Source: Prototype Demonstration Knowledge Base]",
                    "Establish radio channels and coordinate emergency transport vehicles. [Source: Prototype Demonstration Knowledge Base]"
                ],
                "rationale": "Deploys routine reconnaissance units for unverified/low relevance report types.",
                "sources": ["Prototype Demonstration Knowledge Base"]
            }

def get_llm_provider() -> LLMProvider:
    """
    Factory function loading provider settings from environment variables.
    """
    provider_type = os.getenv("LLM_PROVIDER", "groq").lower()
    api_key = os.getenv("LLM_API_KEY", os.getenv("GROQ_API_KEY", "")).strip()
    model = os.getenv("LLM_MODEL", "llama3-8b-8192")
    
    if provider_type == "groq" and api_key:
        return GroqProvider(api_key, model)
    else:
        return MockProvider()
