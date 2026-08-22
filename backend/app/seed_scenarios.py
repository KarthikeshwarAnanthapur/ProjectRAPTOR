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

SCENARIOS = [
    # --- REAL EMERGENCIES ---
    # 1. Industrial Fire (Real Critical)
    {
        "payload": {
            "incident_type": "Industrial Fire",
            "description": "Chemical plant warehouse explosion at Sector 4. Toxic fumes spreading rapidly. 14 workers trapped inside near chemical storage tanks. Active flames observed.",
            "latitude": 17.4120, "longitude": 78.4650, "demo_mode": True
        },
        "evidence": [("fire_industrial.jpg", "image/jpeg"), ("voice_report_01.mp3", "audio/mp3")]
    },
    # 2. Highway Collision (Real High)
    {
        "payload": {
            "incident_type": "Vehicle Accident",
            "description": "Multi-car pileup on Outer Ring Road involving tanker truck and 4 passenger vehicles. 6 injured, 2 trapped in crushed sedan.",
            "latitude": 17.3950, "longitude": 78.5150, "demo_mode": True
        },
        "evidence": [("accident_highway.jpg", "image/jpeg")]
    },
    # 3. Urban Flood (Real High)
    {
        "payload": {
            "incident_type": "Natural Disaster",
            "description": "Flash flooding in residential colony following embankment collapse. Water levels at 4 feet. 18 elderly residents stranded in ground floor apartments.",
            "latitude": 17.3700, "longitude": 78.4900, "demo_mode": True
        },
        "evidence": [("flood_drone_footage.mp4", "video/mp4")]
    },
    # 4. Ammonia Gas Leak (Real Critical)
    {
        "payload": {
            "incident_type": "Hazardous Spill",
            "description": "Ammonia gas leak detected at ice factory near residential area. Strong chemical odor causing severe breathing difficulty. Immediate evacuation initiated.",
            "latitude": 17.4000, "longitude": 78.4800, "demo_mode": True
        },
        "evidence": [("gas_sensor_log.txt", "text/plain")]
    },
    # 5. Commercial Building Collapse (Real High)
    {
        "payload": {
            "incident_type": "Structural Collapse",
            "description": "Partial structural collapse of 3-story under-construction commercial complex. Heavy dust cloud reported. 8 construction workers missing under rubble.",
            "latitude": 17.3800, "longitude": 78.5000, "demo_mode": True
        },
        "evidence": [("collapse_site.jpg", "image/jpeg")]
    },
    # 6. Railway Crash (Real High)
    {
        "payload": {
            "incident_type": "Vehicle Accident",
            "description": "Express train collided with stranded cargo lorry at un-gated railway crossing. Driver injured. Train derailed on track #2.",
            "latitude": 17.4200, "longitude": 78.4500, "demo_mode": True
        },
        "evidence": [("train_crash_cctv.mp4", "video/mp4")]
    },
    # 7. Hospital Electrical Yard Fire (Real Critical)
    {
        "payload": {
            "incident_type": "Fire",
            "description": "Electrical transformer explosion at City General Hospital electrical yard. Power lost to ICU wing. Back-up generators activated. Smoke filling basement.",
            "latitude": 17.3900, "longitude": 78.4750, "demo_mode": True
        },
        "evidence": [("hospital_substation_fire.jpg", "image/jpeg")]
    },
    # 8. Stadium Crowd Stampede (Real High)
    {
        "payload": {
            "incident_type": "Civil Unrest",
            "description": "Crowd surge and crush at stadium gate 4 during sports event. Multiple spectators fallen and injured. Emergency medical access blocked by crowd.",
            "latitude": 17.4050, "longitude": 78.4950, "demo_mode": True
        },
        "evidence": [("stadium_crowd.mp4", "video/mp4")]
    },
    # 9. Kitchen LPG Explosion (Real Critical)
    {
        "payload": {
            "incident_type": "Fire",
            "description": "LPG cylinder explosion in restaurant kitchen. Kitchen staff sustained burns. Active grease fire threatening adjoining hotel premises.",
            "latitude": 17.3750, "longitude": 78.5100, "demo_mode": True
        },
        "evidence": [("restaurant_fire.jpg", "image/jpeg")]
    },
    # 10. Sewer Methane Poisoning (Real High)
    {
        "payload": {
            "incident_type": "Hazardous Spill",
            "description": "Methane toxicity incident inside municipal storm drain manhole. 2 sanitation workers unconscious. Confined space rescue required.",
            "latitude": 17.3880, "longitude": 78.4820, "demo_mode": True
        },
        "evidence": [("sewer_rescue.txt", "text/plain")]
    },
    # 11. Mountain Highway Landslide (Real High)
    {
        "payload": {
            "incident_type": "Natural Disaster",
            "description": "Rockslide and mudflow blocking Ghat road at km 14. 3 tourist buses and several cars stranded between rockfalls.",
            "latitude": 17.4300, "longitude": 78.4400, "demo_mode": True
        },
        "evidence": [("landslide_aerial.jpg", "image/jpeg")]
    },
    # 12. Grid Electrical Arc Flash Fire (Real Critical)
    {
        "payload": {
            "incident_type": "Fire",
            "description": "High-voltage arc flash at electrical distribution grid station. 1 technician injured with severe electrical burns.",
            "latitude": 17.3650, "longitude": 78.5050, "demo_mode": True
        },
        "evidence": [("substation_arc.jpg", "image/jpeg")]
    },
    # 13. Offshore Tanker Engine Room Fire (Real Critical)
    {
        "payload": {
            "incident_type": "Fire",
            "description": "Engine room fire reported on fuel transport vessel 5 miles off coast. Crew attempting containment. Tugboat assistance requested.",
            "latitude": 17.3500, "longitude": 78.5300, "demo_mode": True
        },
        "evidence": [("ship_fire.jpg", "image/jpeg")]
    },
    # 14. School Lab Chlorine Gas Release (Real High)
    {
        "payload": {
            "incident_type": "Hazardous Spill",
            "description": "Accidental chemical reaction in high school science lab released toxic chlorine vapor. 12 students experiencing eye irritation and coughing. Building evacuated.",
            "latitude": 17.4180, "longitude": 78.4720, "demo_mode": True
        },
        "evidence": [("lab_spill.txt", "text/plain")]
    },
    # 15. Residential Apartment Block Electrical Fire (Real High)
    {
        "payload": {
            "incident_type": "Fire",
            "description": "Meter box fire in 5-story apartment complex stairwell. Smoke cutting off upper floor escape route. 6 residents trapped on 4th floor balcony.",
            "latitude": 17.4080, "longitude": 78.4880, "demo_mode": True
        },
        "evidence": [("apartment_smoke.jpg", "image/jpeg")]
    },

    # --- FAKE / EXAGGERATED / HOAX / CONFLICTING REPORTS ---
    # 16. FAKE: Exaggerated Panic Hoax (Conflicting Verification)
    {
        "payload": {
            "incident_type": "Fire",
            "description": "MASSIVE EXPLOSION! 500 people trapped in burning shopping mall! Fire everywhere! Tower collapsing!",
            "latitude": 17.3850, "longitude": 78.4867, "demo_mode": True
        },
        "evidence": [("conflict_cctv.png", "image/png")]
    },
    # 17. FAKE: Prank Call Nuclear Blast (Low Confidence / Contradiction)
    {
        "payload": {
            "incident_type": "Civil Unrest",
            "description": "PRANK WARNING: Nuclear missile just detonated in Central Park! Mushroom cloud visible across city! Emergency evacuation instantly!",
            "latitude": 17.3980, "longitude": 78.4780, "demo_mode": True
        },
        "evidence": [("fake_nuke_claim.png", "image/png")]
    },
    # 18. FAKE: Social Media Myth / Alien Outbreak (Unverified Low Confidence)
    {
        "payload": {
            "incident_type": "Civil Unrest",
            "description": "URGENT RUMOR: Alien spacecraft crashed into central metro line! Monsters attacking commuters in subway tunnel!",
            "latitude": 17.4100, "longitude": 78.4600, "demo_mode": True
        },
        "evidence": [("fake_alien_text.txt", "text/plain")]
    },
    # 19. FAKE: Spilled Tomato Sauce Reported as Blood Ocean (Exaggerated Hoax)
    {
        "payload": {
            "incident_type": "Hazardous Spill",
            "description": "CATASTROPHIC BIOHAZARD! River of human blood flowing down main street! 50 people dead! Smells horrific!",
            "latitude": 17.3780, "longitude": 78.5020, "demo_mode": True
        },
        "evidence": [("tomato_sauce_spill.jpg", "image/jpeg")]
    },
    # 20. FAKE: Godzilla / Monster Myth (Prank Call)
    {
        "payload": {
            "incident_type": "Natural Disaster",
            "description": "GIANT MONSTER ATTACK! 100-foot lizard stomping on suspension bridge! Send tanks and fighter jets immediately!",
            "latitude": 17.4250, "longitude": 78.4450, "demo_mode": True
        },
        "evidence": [("prank_monster_call.mp3", "audio/mp3")]
    },
    # 21. Duplicate Report Scenario (Same location as #1 for Dedup testing)
    {
        "payload": {
            "incident_type": "Fire",
            "description": "Huge chemical fire and smoke near Sector 4 industrial area. Emergency response needed!",
            "latitude": 17.4125, "longitude": 78.4655, "demo_mode": True
        },
        "evidence": [("dup_chemical_smoke.jpg", "image/jpeg")]
    },
    # 22. Minor Non-Emergency Incident (Low severity P3)
    {
        "payload": {
            "incident_type": "Hazardous Spill",
            "description": "Minor oil spill from parked delivery van in residential driveway. No fire, no injuries, no trapped persons.",
            "latitude": 17.3600, "longitude": 78.5200, "demo_mode": True
        },
        "evidence": [("minor_oil_leak.jpg", "image/jpeg")]
    }
]

def seed_scenarios():
    print(f"Initiating RAPTOR V2 {len(SCENARIOS)}-Scenario Seeding (Real + Fake/Conflicting Reports)...")
    for idx, sc in enumerate(SCENARIOS, 1):
        print(f"\n[SCENARIO {idx}/{len(SCENARIOS)}] Seeding {sc['payload']['incident_type']}...")
        try:
            inc = make_request(f"{API_BASE}/incidents", method="POST", data=sc["payload"])
            for fname, ctype in sc["evidence"]:
                upload_evidence_file(inc["id"], fname, ctype)
            print(f"  -> Incident #{inc['id']} created. Severity: {inc.get('severity')}, Priority: {inc.get('priority')}, Status: {inc.get('verification_status')}")
        except Exception as e:
            print(f"  -> Error seeding Scenario {idx}: {e}")

    print(f"\nSeeding complete! Successfully processed {len(SCENARIOS)} demo reports.")

if __name__ == "__main__":
    seed_scenarios()
