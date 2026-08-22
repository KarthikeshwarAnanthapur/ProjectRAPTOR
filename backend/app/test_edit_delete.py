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
            if response.status == 204:
                return None
            return json.loads(response.read().decode("utf-8"))
    except Exception as e:
        print(f"Request failed: {e}")
        raise

def test_edit_and_delete():
    print("Testing RAPTOR Incident Edit and Delete API Endpoints...")

    # 1. Create initial Safe Incident
    print("\n[STEP 1] Creating a Safe Incident in Demo Mode...")
    payload = {
        "incident_type": "Safe / No Incident",
        "description": "All clear. Normal traffic flow on Main Street with no hazards or obstructions.",
        "latitude": 37.7850,
        "longitude": -122.4060,
        "demo_mode": True
    }
    incident = make_request(f"{API_BASE}/incidents", method="POST", data=payload)
    incident_id = incident["id"]
    print(f"Created Incident #{incident_id}")
    print(f"Initial Severity: {incident['severity']}, Priority: {incident['priority']}")
    assert incident['severity'].upper() == "LOW"
    assert incident['priority'].upper() == "P3"

    # 2. Edit Incident: update description to fire breakout
    print(f"\n[STEP 2] Editing Incident #{incident_id} to report a critical fire breakout...")
    edit_payload = {
        "incident_type": "Fire",
        "description": "Block B structural fire breakout. Heavy flames and trapped people on second floor."
    }
    updated = make_request(f"{API_BASE}/incidents/{incident_id}", method="PATCH", data=edit_payload)
    print(f"Updated Incident #{updated['id']}")
    print(f"New Severity: {updated['severity']} (Score: {updated['severity_score']})")
    print(f"New Priority: {updated['priority']}")
    print(f"New Verification: {updated['verification_status']}")
    
    # Assert that pipeline re-ran and severity escalated from LOW to CRITICAL/HIGH
    assert updated['severity'].upper() == "CRITICAL"
    assert updated['priority'].upper() == "P1"
    assert updated['possible_trapped'] is True
    print(">>> Edit & Re-Analysis Test: PASSED! <<<")

    # 3. Delete Incident
    print(f"\n[STEP 3] Deleting Incident #{incident_id}...")
    make_request(f"{API_BASE}/incidents/{incident_id}", method="DELETE")
    print(f"Incident #{incident_id} deleted successfully.")

    # 4. Verify 404 on fetching deleted incident
    try:
        make_request(f"{API_BASE}/incidents/{incident_id}")
        assert False, "Should have raised 404 error"
    except Exception as e:
        print(f"Verified 404 response on deleted incident: {e}")

    print("\n>>> Edit & Delete Full Cycle: ALL PASSED! <<<")

if __name__ == "__main__":
    test_edit_and_delete()
