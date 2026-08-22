import urllib.request
import urllib.parse
import json
import os
import mimetypes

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

def upload_file_multipart(url, file_path, source="Civilian Upload"):
    filename = os.path.basename(file_path)
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    
    # Read file content
    with open(file_path, "rb") as f:
        file_content = f.read()
        
    # Build multipart body
    body = []
    
    # Form parameter: source
    body.append(f"--{boundary}".encode("utf-8"))
    body.append(f'Content-Disposition: form-data; name="source"'.encode("utf-8"))
    body.append(''.encode("utf-8"))
    body.append(source.encode("utf-8"))
    
    # File parameter: file
    body.append(f"--{boundary}".encode("utf-8"))
    body.append(f'Content-Disposition: form-data; name="file"; filename="{filename}"'.encode("utf-8"))
    body.append(f'Content-Type: video/mp4'.encode("utf-8"))
    body.append(''.encode("utf-8"))
    body.append(file_content)
    
    body.append(f"--{boundary}--".encode("utf-8"))
    body.append(''.encode("utf-8"))
    
    # Join parts with CRLF
    body_bytes = b"\r\n".join(body)
    
    req = urllib.request.Request(url, method="POST", data=body_bytes)
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Content-Length", str(len(body_bytes)))
    
    try:
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as e:
        print(f"Upload request failed: {e}")
        raise

def run_crowd_gathering_verification():
    print("Starting Crowd Gathering Verification...")
    
    # 1. Create a mock video file if it doesn't exist
    video_path = os.path.abspath("crowd_gathering_video.mp4")
    if not os.path.exists(video_path):
        with open(video_path, "w") as f:
            f.write("mock video content for crowd gathering simulation")
            
    # 2. Create the incident
    print("\n[STEP 1] Creating a Crowd Crush / Stampede incident...")
    payload = {
        "incident_type": "Crowd Crush / Stampede",
        "description": "A large crowd of protesters has gathered outside the building. Pushing is occurring, and there are trapped civilians in the stampede. We need immediate security and medical dispatch.",
        "latitude": 37.7749,
        "longitude": -122.4194,
        "demo_mode": False  # Execute actual pipeline analysis
    }
    
    incident = make_request(f"{API_BASE}/incidents", method="POST", data=payload)
    incident_id = incident["id"]
    print(f"Created Incident #{incident_id} successfully.")
    print(f"Initial Severity: {incident['severity']} (Score: {incident['severity_score']})")
    print(f"Initial Priority: {incident['priority']}")
    
    # 3. Upload the mock video
    print(f"\n[STEP 2] Uploading '{video_path}' to Incident #{incident_id}...")
    upload_res = upload_file_multipart(f"{API_BASE}/incidents/{incident_id}/evidence", video_path)
    print("Upload completed successfully.")
    
    # 4. Fetch the updated incident details
    print("\n[STEP 3] Fetching updated incident details to verify pipeline results...")
    updated_incident = make_request(f"{API_BASE}/incidents/{incident_id}")
    
    print("\n================ PIPELINE OBSERVATIONS ================")
    print(f"Severity Level: {updated_incident['severity']}")
    print(f"Severity Score: {updated_incident['severity_score']}")
    print(f"Dispatch Priority Code: {updated_incident['priority']}")
    print(f"Verification Status: {updated_incident['verification_status']}")
    print(f"Verification Explanation: {updated_incident['verification_explanation']}")
    
    ai_obs = json.loads(updated_incident["ai_observations"])
    print(f"Group Gathering Detected: {ai_obs.get('group_gathering_detected')}")
    print(f"Group Gathering Details: {ai_obs.get('group_gathering_details')}")
    
    # Validate the pipeline execution
    assert ai_obs.get("group_gathering_detected") is True, "Error: Group gathering was not detected!"
    assert updated_incident["priority"] == "P1", "Error: Priority is not P1!"
    assert "Group gathering presence confirmed by visual analysis." in updated_incident["verification_explanation"], "Error: Verification explanation does not mention group gathering confirmation!"
    
    print("\n>>> Crowd Gathering Integration & Verification: PASSED! <<<")

if __name__ == "__main__":
    run_crowd_gathering_verification()
