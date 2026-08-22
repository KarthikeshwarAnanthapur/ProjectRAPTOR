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
        print(f"Request failed to {url}: {e}")
        raise

def upload_evidence_file(incident_id, filename, content_type):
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
        f"Civilian Report\r\n"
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
            print(f"Successfully uploaded {filename} for Incident #{incident_id}")
            return res
    except Exception as e:
        print(f"Failed to upload {filename}: {e}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

def seed_scenarios():
    print("Initiating RAPTOR Incident Seeding...")

    # 1. Building Fire
    print("\n[SCENARIO 1] Seeding Building Fire...")
    fire_payload = {
        "incident_type": "Fire",
        "description": "Large fire breakout at Block B. Heavy black smoke. Several people are running out, but 12 people are still inside.",
        "latitude": 37.7749,
        "longitude": -122.4194,
        "demo_mode": True
    }
    fire_incident = make_request(f"{API_BASE}/incidents", method="POST", data=fire_payload)
    # Upload fire evidence
    upload_evidence_file(fire_incident["id"], "fire_evidence.jpg", "image/jpeg")

    # 2. Road Accident
    print("\n[SCENARIO 2] Seeding Road Accident...")
    accident_payload = {
        "incident_type": "Vehicle Accident",
        "description": "Two vehicle crash near main highway intersection. No fire, but minor structural barrier damage. 3 people affected.",
        "latitude": 40.7128,
        "longitude": -74.0060,
        "demo_mode": True
    }
    accident_incident = make_request(f"{API_BASE}/incidents", method="POST", data=accident_payload)
    upload_evidence_file(accident_incident["id"], "accident_scene.mp4", "video/mp4")

    # 3. Conflicting Report
    print("\n[SCENARIO 3] Seeding Conflicting Report...")
    conflict_payload = {
        "incident_type": "Fire",
        "description": "Urgent! 100 people trapped in major chemical explosion and fire at Block B.",
        "latitude": 51.5074,
        "longitude": -0.1278,
        "demo_mode": True
    }
    conflict_incident = make_request(f"{API_BASE}/incidents", method="POST", data=conflict_payload)
    # Upload conflicting evidence (image showing no fire and only 2 people)
    upload_evidence_file(conflict_incident["id"], "conflict_cctv.png", "image/png")

    print("\nSeeding complete! Verification run:")
    incidents = make_request(f"{API_BASE}/incidents")
    for inc in incidents:
        print(
            f"Incident #{inc['id']} ({inc['incident_type']}) - "
            f"Severity: {inc['severity']}, Priority: {inc['priority']}, "
            f"Verification: {inc['verification_status']}, Confidence: {int(inc['confidence']*100)}%"
        )

if __name__ == "__main__":
    seed_scenarios()
