import urllib.request
import json

API_BASE = "http://127.0.0.1:8000/api"

def make_request(url, method="GET", data=None):
    req = urllib.request.Request(url, method=method)
    if data:
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(data).encode("utf-8")
    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as e:
        print(f"Request failed: {e}")
        raise

def test_safe_scenarios():
    print("Testing RAPTOR Safe Scenario Classifications in Demo Mode...")

    # 1. Test SAFE_STREET
    print("\n[TEST SAFE SCENARIO 1] Submitting Safe Street in Demo Mode...")
    payload = {
        "incident_type": "Safe / No Incident",
        "description": "All clear. Normal traffic flow on Main Street with no hazards or obstructions.",
        "latitude": 37.7850,
        "longitude": -122.4060,
        "demo_mode": True
    }
    
    incident = make_request(f"{API_BASE}/incidents", method="POST", data=payload)
    print(f"Registered Incident #{incident['id']}")
    print(f"Severity: {incident['severity']} (Score: {incident['severity_score']})")
    print(f"Priority: {incident['priority']}")
    print(f"Verification: {incident['verification_status']}")
    print(f"Confidence: {incident['confidence'] * 100}%")
    print(f"Verification Explanation: {incident['verification_explanation']}")
    print(f"AI Observations JSON: {incident['ai_observations']}")
    print(f"RAG Recommendations JSON: {incident['recommendation']}")

    # Asserts
    assert incident['demo_mode'] is True
    assert incident['severity'].upper() == "LOW"
    assert incident['priority'].upper() == "P3"
    assert incident['verification_status'].upper() == "SUPPORTED"
    assert incident['people_detected'] == 0
    assert abs(incident['confidence'] - 0.95) < 0.01
    
    rec_dict = json.loads(incident['recommendation'])
    assert "Routine monitoring protocol" in rec_dict.get("summary", "")
    assert len(rec_dict.get("recommendations", [])) > 0

    print("\n>>> Safe Scenario Validation: PASSED! <<<")

if __name__ == "__main__":
    test_safe_scenarios()
