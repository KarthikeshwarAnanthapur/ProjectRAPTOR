import os
import json
import urllib.request
import urllib.error
import logging

logger = logging.getLogger(__name__)

class LLMService:
    """
    LLM Service powered by Groq API.
    Provides robust structured data extraction with failover mock handling.
    """
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY", "").strip()
        self.model = "llama3-8b-8192"
        self.endpoint = "https://api.groq.com/openai/v1/chat/completions"
        if not self.api_key:
            logger.warning("GROQ_API_KEY not set. LLM service will run in MOCK FALLBACK mode.")
        else:
            logger.info("LLM Service initialized with Groq API.")

    def query_llm_json(self, prompt: str, system_instruction: str) -> dict:
        """
        Sends request to Groq LLM requesting a JSON response.
        If key is missing or network fails, triggers fallback heuristic parser.
        """
        if not self.api_key:
            return self._fallback_keyword_parser(prompt)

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
            # Short 10-second timeout to prevent stalling
            with urllib.request.urlopen(req, timeout=10) as response:
                res_body = json.loads(response.read().decode("utf-8"))
                content = res_body["choices"][0]["message"]["content"]
                return json.loads(content)
        except urllib.error.URLError as e:
            logger.error(f"Groq API connection error: {e}. Falling back to keywords parser.")
            return self._fallback_keyword_parser(prompt)
        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}. Falling back.")
            return self._fallback_keyword_parser(prompt)

    def _fallback_keyword_parser(self, text: str) -> dict:
        """
        Grounded keyword parser fallback to ensure system operates if API/Internet is offline.
        """
        text_lower = text.lower()
        incident_type = "other"
        location_description = "unknown location"
        evacuation_observed = False
        possible_trapped_person = False
        people_reported = 0

        # Heuristics
        if "fire" in text_lower or "smoke" in text_lower or "flame" in text_lower:
            incident_type = "fire"
        elif "accident" in text_lower or "crash" in text_lower or "collision" in text_lower:
            incident_type = "traffic_accident"
        elif "spill" in text_lower or "chemical" in text_lower:
            incident_type = "hazardous_spill"

        if "trapped" in text_lower or "stuck" in text_lower or "inside" in text_lower:
            possible_trapped_person = True
            people_reported = 1
        
        if "run" in text_lower or "evacuat" in text_lower or "escap" in text_lower:
            evacuation_observed = True

        # Try to locate numbers for people reported
        import re
        numbers = re.findall(r"\d+", text_lower)
        if numbers:
            people_reported = int(numbers[0])

        # Simple location guess
        if "block" in text_lower:
            match = re.search(r"block\s+\w+", text_lower)
            if match:
                location_description = match.group(0).upper()
        elif "zone" in text_lower:
            match = re.search(r"zone\s+\w+", text_lower)
            if match:
                location_description = match.group(0).upper()

        return {
            "incident_type": incident_type,
            "location_description": location_description,
            "evacuation_observed": evacuation_observed,
            "possible_trapped_person": possible_trapped_person,
            "people_reported": people_reported,
            "ai_engine_status": "fallback_mode_active"
        }
