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
            if response.status == 204:
                return None
            body = response.read().decode("utf-8")
            if not body:
                return None
            return json.loads(body)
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

    # Clear existing incidents to maintain exactly 31 clean, curated scenarios
    try:
        existing = make_request(f"{API_BASE}/incidents")
        if existing and len(existing) > 0:
            print(f"Cleaning up {len(existing)} previous reports to maintain 31 clean scenarios...")
            for inc in existing:
                try:
                    make_request(f"{API_BASE}/incidents/{inc['id']}", method="DELETE")
                except Exception:
                    pass
            print("Database reset clean!")
    except Exception as e:
        print(f"Cleanup check skipped: {e}")

    scenarios = [
        {
            "id_tag": "BUILDING_FIRE",
            "incident_type": "Fire",
            "description": "Heavy smoke and flames coming from the second floor. People are evacuating.",
            "latitude": 37.7749,
            "longitude": -122.4194,
            "evidence": ("fire_evidence.jpg", "image/jpeg")
        },
        {
            "id_tag": "ROAD_ACCIDENT",
            "incident_type": "Vehicle Accident",
            "description": "Two cars collided near highway intersection. People appear injured.",
            "latitude": 37.7596,
            "longitude": -122.4348,
            "evidence": ("accident_scene.mp4", "video/mp4")
        },
        {
            "id_tag": "CHEMICAL_LEAK",
            "incident_type": "Hazardous Spill",
            "description": "Strong chemical smell and white vapor near industrial storage area.",
            "latitude": 37.7405,
            "longitude": -122.3902,
            "evidence": ("chemical_vapor.png", "image/png")
        },
        {
            "id_tag": "FLASH_FLOOD",
            "incident_type": "Natural Disaster",
            "description": "Road completely flooded. Several vehicles are stranded.",
            "latitude": 37.7618,
            "longitude": -122.4012,
            "evidence": ("flooded_road.jpg", "image/jpeg")
        },
        {
            "id_tag": "BUILDING_COLLAPSE",
            "incident_type": "Natural Disaster",
            "description": "Part of the building has collapsed. Dust everywhere and people may be trapped.",
            "latitude": 37.7820,
            "longitude": -122.4450,
            "evidence": ("collapsed_site.png", "image/png")
        },
        {
            "id_tag": "CROWD_CRUSH",
            "incident_type": "Civil Unrest",
            "description": "Large crowd near entrance. People are falling and unable to move.",
            "latitude": 37.7885,
            "longitude": -122.4074,
            "evidence": ("crowd_monitoring.mp4", "video/mp4")
        },
        {
            "id_tag": "RAILWAY_ACCIDENT",
            "incident_type": "Vehicle Accident",
            "description": "Train collision reported near station. Several people need assistance.",
            "latitude": 37.7660,
            "longitude": -122.3960,
            "evidence": ("rail_collision.jpg", "image/jpeg")
        },
        {
            "id_tag": "ELECTRICAL_FIRE",
            "incident_type": "Fire",
            "description": "Transformer is sparking and smoke is coming from the electrical room.",
            "latitude": 37.7520,
            "longitude": -122.4140,
            "evidence": ("sparking_transformer.jpg", "image/jpeg")
        },
        {
            "id_tag": "TREE_OBSTRUCTION",
            "incident_type": "Natural Disaster",
            "description": "Large tree has fallen across the road after the storm.",
            "latitude": 37.7340,
            "longitude": -122.4490,
            "evidence": ("fallen_tree.jpg", "image/jpeg")
        },
        {
            "id_tag": "INDUSTRIAL_FIRE",
            "incident_type": "Fire",
            "description": "Fire reported inside factory with thick smoke visible from outside.",
            "latitude": 37.7220,
            "longitude": -122.3820,
            "evidence": ("factory_smoke.jpg", "image/jpeg")
        },
        {
            "id_tag": "HOSPITAL_EMERGENCY",
            "incident_type": "Medical Emergency",
            "description": "Power failure in hospital and backup systems are reportedly affected.",
            "latitude": 37.7635,
            "longitude": -122.4465,
            "evidence": ("power_failure_sensor.png", "image/png")
        },
        {
            "id_tag": "SCHOOL_EMERGENCY",
            "incident_type": "Fire",
            "description": "Smoke detected inside a classroom building during school hours.",
            "latitude": 37.7792,
            "longitude": -122.4276,
            "evidence": ("classroom_smoke.jpg", "image/jpeg")
        },
        {
            "id_tag": "FUEL_GAS_LEAK",
            "incident_type": "Hazardous Spill",
            "description": "Strong gas smell near fuel storage area. People are moving away.",
            "latitude": 37.7110,
            "longitude": -122.4010,
            "evidence": ("gas_sensor_reading.png", "image/png")
        },
        {
            "id_tag": "STORM_DAMAGE",
            "incident_type": "Natural Disaster",
            "description": "Strong winds damaged several structures and blocked multiple roads.",
            "latitude": 37.7450,
            "longitude": -122.4720,
            "evidence": ("storm_damage.jpg", "image/jpeg")
        },
        {
            "id_tag": "CONFLICTING_REPORT",
            "incident_type": "Fire",
            "description": "100 people trapped inside building.",
            "latitude": 37.7898,
            "longitude": -122.4018,
            "evidence": ("conflict_cctv.png", "image/png")
        },
        {
            "id_tag": "SAFE_STREET",
            "incident_type": "Safe / No Incident",
            "description": "All clear. Normal traffic flow on Main Street with no hazards or obstructions.",
            "latitude": 37.7850,
            "longitude": -122.4060,
            "evidence": ("clear_street.mp4", "video/mp4")
        },
        {
            "id_tag": "CLEAR_WEATHER",
            "incident_type": "Safe / No Incident",
            "description": "Sunny sky. No storm damage or flooding observed in the area.",
            "latitude": 37.7910,
            "longitude": -122.4020,
            "evidence": ("clear_sky.jpg", "image/jpeg")
        },
        {
            "id_tag": "EMPTY_BUILDING",
            "incident_type": "Safe / No Incident",
            "description": "Routine facility inspection. Substation area is locked and secure with no signs of electrical issues.",
            "latitude": 37.7550,
            "longitude": -122.4180,
            "evidence": ("secure_substation.jpg", "image/jpeg")
        },
        {
            "id_tag": "QUIET_PARK",
            "incident_type": "Safe / No Incident",
            "description": "Public park area is calm. Orderly civilian walk and recreational activities.",
            "latitude": 37.7650,
            "longitude": -122.4300,
            "evidence": ("quiet_park.mp4", "video/mp4")
        },
        {
            "id_tag": "SECURE_WAREHOUSE",
            "incident_type": "Safe / No Incident",
            "description": "Chemical warehouse inspection. All storage drums are intact with no spills or gas leaks.",
            "latitude": 37.7300,
            "longitude": -122.3850,
            "evidence": ("secure_storage.png", "image/png")
        },
        {
            "id_tag": "NORMAL_OFFICE",
            "incident_type": "Safe / No Incident",
            "description": "Normal business operations. Building B lobby is clear and secure.",
            "latitude": 37.7780,
            "longitude": -122.4120,
            "evidence": ("lobby_normal.jpg", "image/jpeg")
        },
        {
            "id_tag": "GAS_STATION_EXPLOSION",
            "incident_type": "Fire",
            "description": "Large fire and heavy smoke rising from gas station pumps after an explosion.",
            "latitude": 37.7250,
            "longitude": -122.4100,
            "evidence": ("gas_station_fire.jpg", "image/jpeg")
        },
        {
            "id_tag": "SUBWAY_FLOOD",
            "incident_type": "Natural Disaster",
            "description": "Heavy rain has caused flooding in subway station corridors. Water levels rising rapidly.",
            "latitude": 37.7830,
            "longitude": -122.4080,
            "evidence": ("subway_flood.mp4", "video/mp4")
        },
        {
            "id_tag": "PROTEST_GATHERING",
            "incident_type": "Civil Unrest",
            "description": "Group gathering of members assembling outside city hall. Large crowd forming.",
            "latitude": 37.7795,
            "longitude": -122.4190,
            "evidence": ("protest_gathering.mp4", "video/mp4")
        },
        {
            "id_tag": "LANDSLIDE_OBSTRUCTION",
            "incident_type": "Natural Disaster",
            "description": "Mud and rocks blocking scenic route after heavy rainstorm.",
            "latitude": 37.7120,
            "longitude": -122.4600,
            "evidence": ("landslide.jpg", "image/jpeg")
        },
        {
            "id_tag": "FACTORY_CHEMICAL_SPILL",
            "incident_type": "Hazardous Spill",
            "description": "Acid leak from storage tank on factory floor. Yellow vapor clouds.",
            "latitude": 37.7190,
            "longitude": -122.3920,
            "evidence": ("acid_spill.png", "image/png")
        },
        {
            "id_tag": "APARTMENT_MEDICAL_CRISIS",
            "incident_type": "Medical Emergency",
            "description": "Multiple tenants reporting severe symptoms of food poisoning. Rapid medical response needed.",
            "latitude": 37.7680,
            "longitude": -122.4200,
            "evidence": ("apartment_medical.jpg", "image/jpeg")
        },
        {
            "id_tag": "MULTI_CAR_CRASH",
            "incident_type": "Vehicle Accident",
            "description": "Five-vehicle pileup on highway. Blocked lanes and multiple occupants calling for help.",
            "latitude": 37.7420,
            "longitude": -122.4400,
            "evidence": ("highway_pileup.mp4", "video/mp4")
        },
        {
            "id_tag": "WILD_FIRE",
            "incident_type": "Fire",
            "description": "Brush fire spreading rapidly in park hills, smoke visible across city lines.",
            "latitude": 37.7320,
            "longitude": -122.4550,
            "evidence": ("wildfire.jpg", "image/jpeg")
        },
        {
            "id_tag": "MALL_EVACUATION",
            "incident_type": "Civil Unrest",
            "description": "Suspicious package found in food court. Mall security evacuating building.",
            "latitude": 37.7845,
            "longitude": -122.4025,
            "evidence": ("mall_evac.jpg", "image/jpeg")
        },
        {
            "id_tag": "COMMUNICATION_TOWER_DOWN",
            "incident_type": "Natural Disaster",
            "description": "High winds caused cell tower collapse onto auxiliary power lines.",
            "latitude": 37.7510,
            "longitude": -122.4350,
            "evidence": ("tower_collapse.jpg", "image/jpeg")
        }
    ]



    for i, sc in enumerate(scenarios, 1):
        print(f"\n[SCENARIO {i}/31] Seeding {sc['id_tag']}...")
        payload = {
            "incident_type": sc["incident_type"],
            "description": sc["description"],
            "latitude": sc["latitude"],
            "longitude": sc["longitude"],
            "demo_mode": True
        }
        incident = make_request(f"{API_BASE}/incidents", method="POST", data=payload)
        
        # Upload evidence
        fname, ctype = sc["evidence"]
        upload_evidence_file(incident["id"], fname, ctype)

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
