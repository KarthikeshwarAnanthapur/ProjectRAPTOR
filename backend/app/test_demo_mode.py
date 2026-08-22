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

def test_demo_scenarios():
    print("Testing RAPTOR Controlled Demo Mode Override Logic...")

    # 1. Test Scenario 1: Building Fire in Demo Mode
    print("\n[TEST SCENARIO 1] Submitting Fire Incident in Demo Mode...")
    payload = {
        "incident_type": "Fire",
        "description": "Block B structural fire breakout. Requesting simulated metrics.",
        "latitude": 37.7749,
        "longitude": -122.4194,
        "demo_mode": True
    }
    
    incident = make_request(f"{API_BASE}/incidents", method="POST", data=payload)
    print(f"Registered Incident #{incident['id']}")
    print(f"Severity: {incident['severity']} (Score: {incident['severity_score']})")
    print(f"Priority: {incident['priority']}")
    print(f"Verification: {incident['verification_status']}")
    print(f"Confidence: {incident['confidence'] * 100}%")
    print(f"Confidence Explanation: {incident['confidence_explanation']}")
    print(f"Verification Explanation: {incident['verification_explanation']}")
    print(f"AI Observations JSON: {incident['ai_observations']}")
    print(f"RAG Recommendations JSON: {incident['recommendation']}")

    # Asserts
    assert incident['demo_mode'] is True
    assert incident['severity'] == "CRITICAL"
    assert incident['priority'] == "P1"
    assert incident['verification_status'] == "SUPPORTED"
    assert incident['people_detected'] == 13
    assert abs(incident['confidence'] - 0.91) < 0.01

    print("\n>>> Scenario 1 Validation: PASSED! <<<")

    # 2. Test Scenario 3: Conflicting Report in Demo Mode
    print("\n[TEST SCENARIO 3] Submitting Conflicting Report (100 people) in Demo Mode...")
    conflict_payload = {
        "incident_type": "Fire",
        "description": "100 people trapped in explosion at chemical Block B.",
        "latitude": 51.5074,
        "longitude": -0.1278,
        "demo_mode": True
    }
    
    conflict_incident = make_request(f"{API_BASE}/incidents", method="POST", data=conflict_payload)
    print(f"Registered Incident #{conflict_incident['id']}")
    print(f"Severity: {conflict_incident['severity']} (Score: {conflict_incident['severity_score']})")
    print(f"Priority: {conflict_incident['priority']}")
    print(f"Verification: {conflict_incident['verification_status']}")
    print(f"Confidence: {conflict_incident['confidence'] * 100}%")
    print(f"Confidence Explanation: {conflict_incident['confidence_explanation']}")
    print(f"Verification Explanation: {conflict_incident['verification_explanation']}")
    print(f"AI Observations JSON: {conflict_incident['ai_observations']}")

    # Asserts
    assert conflict_incident['demo_mode'] is True
    assert conflict_incident['verification_status'] == "CONFLICTING"
    assert conflict_incident['people_reported'] == 100
    assert conflict_incident['people_detected'] == 13
    assert abs(conflict_incident['confidence'] - 0.25) < 0.01

    print("\n>>> Scenario 3 Validation: PASSED! <<<")
    print("\nAll Demo Mode Overrides Verified Successfully!")

if __name__ == "__main__":
    test_demo_scenarios()
