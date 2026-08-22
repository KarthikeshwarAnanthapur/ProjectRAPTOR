import urllib.request
import json
import os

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

def upload_mock_file(incident_id, filename, content_type, source="Civilian Report"):
    # Create dummy empty file locally to upload
    temp_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    with open(temp_path, "wb") as f:
        f.write(b"DUMMY BINARY DATA FOR TESTING")

    boundary = "----WebKitFormBoundaryRAPTORTest"
    with open(temp_path, "rb") as f:
        file_content = f.read()

    part_headers = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode("utf-8")

    part_source = (
        f"\r\n--{boundary}\r\n"
        f'Content-Disposition: form-data; name="source"\r\n\r\n'
        f"{source}\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    multipart_data = part_headers + file_content + part_source

    headers = {
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Content-Length": str(len(multipart_data))
    }

    req = urllib.request.Request(
        f"{API_BASE}/incidents/{incident_id}/evidence",
        method="POST",
        data=multipart_data,
        headers=headers
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            res = json.loads(response.read().decode("utf-8"))
            print(f"Uploaded {filename} ({content_type}) for Incident #{incident_id}")
            return res
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

def run_building_b_test():
    print("Running Building B Scenario Verification...")
    
    # Step 1: Create incident with Location "Building B" and description "People might be trapped"
    payload = {
        "incident_type": "Fire",
        "description": "Fire and smoke observed at Building B. People might be trapped on the upper floors.",
        "latitude": 37.7749,
        "longitude": -122.4194,
        "demo_mode": False  # Run actual pipeline
    }
    
    print("\n[STEP 1] Submitting Incident for Building B...")
    incident = make_request(f"{API_BASE}/incidents", method="POST", data=payload)
    incident_id = incident["id"]
    print(f"Registered Incident #{incident_id} successfully.")
    
    # Step 2: Upload Image showing fire and smoke
    print("\n[STEP 2] Uploading fire and smoke image evidence...")
    upload_mock_file(incident_id, "fire_smoke.jpg", "image/jpeg", source="Civilian Upload")
    
    # Step 3: Upload Voice recording: "People might be trapped"
    print("\n[STEP 3] Uploading voice call audio evidence...")
    upload_mock_file(incident_id, "trapped_voice.wav", "audio/wav", source="Emergency Call")
    
    # Step 4: Upload Optional CCTV footage
    print("\n[STEP 4] Uploading CCTV footage video evidence...")
    upload_mock_file(incident_id, "cctv_footage.mp4", "video/mp4", source="CCTV Camera 12")
    
    # Step 5: Verify the integrated pipeline results
    print("\n[STEP 5] Retrieving updated incident and verifying intelligence observations...")
    updated_incident = make_request(f"{API_BASE}/incidents/{incident_id}")
    
    print("\n================ PIPELINE DECISION MAKING ================")
    print(f"Severity Level: {updated_incident['severity']}")
    print(f"Severity Score: {updated_incident['severity_score']}")
    print(f"Dispatch Priority: {updated_incident['priority']}")
    print(f"Verification Status: {updated_incident['verification_status']}")
    print(f"Verification Explanation: {updated_incident['verification_explanation']}")
    
    ai_obs = json.loads(updated_incident["ai_observations"])
    print(f"Fire Detected: {ai_obs.get('fire_detected')}")
    print(f"Smoke Detected: {ai_obs.get('smoke_detected')}")
    print(f"Location Details: {ai_obs.get('location_details')}")
    print(f"Evacuation Observed: {ai_obs.get('evacuation_observed')}")
    
    rag_rec = json.loads(updated_incident["recommendation"])
    print(f"RAG Summary: {rag_rec.get('summary')}")
    print(f"Decisions / Recommendations:")
    for rec in rag_rec.get("recommendations", []):
        print(f" - {rec}")
        
    # Assertions to ensure decisions are correct
    assert updated_incident["priority"] == "P1", "Priority must be P1 due to trapped people."
    assert updated_incident["severity"] == "CRITICAL", "Severity must escalate to CRITICAL with fire and trapped individuals."
    assert updated_incident["verification_status"] == "SUPPORTED", "Verification status should be SUPPORTED by visual evidence."
    assert ai_obs.get("fire_detected") is True or ai_obs.get("smoke_detected") is True, "Fire/Smoke must be detected."

    print("\n>>> Building B Scenario Verification: PASSED! <<<")

if __name__ == "__main__":
    run_building_b_test()
