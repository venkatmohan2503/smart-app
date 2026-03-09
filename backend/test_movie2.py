"""Quick test for movie aggregation - debug version"""
import requests
import json

BASE = "http://localhost:8000"

# Test: Chat and submit movie form
print("=== Testing Movie Flow ===")
r1 = requests.post(f"{BASE}/api/chat", json={
    "message": "Compare streaming prices for The Matrix"
})
data1 = r1.json()
print(f"Domain: {data1.get('domain')}")
session_id = data1.get('session_id')

if data1.get('form_schema'):
    # Submit the form
    r2 = requests.post(f"{BASE}/api/submit", json={
        "session_id": session_id,
        "form_values": {
            "movies": ["The Matrix"],
            "format": "Any"
        }
    })
    data2 = r2.json()
    print(f"\nFlow stage: {data2.get('flow_stage')}")
    print(f"Comparison: {json.dumps(data2.get('comparison'), indent=2)}")
