"""Quick test for movie/streaming comparison flow"""
import requests
import json

BASE = "http://localhost:8000"

# Test 1: Chat request for movie
print("\n=== Test 1: Chat request for streaming comparison ===")
r1 = requests.post(f"{BASE}/api/chat", json={
    "message": "Compare streaming prices for The Matrix"
})
print(f"Status: {r1.status_code}")
data1 = r1.json()
print(f"Domain: {data1.get('domain')}")
print(f"Session ID: {data1.get('session_id')}")
if data1.get('form_schema'):
    print(f"Form ID: {data1['form_schema']['form_id']}")
    print(f"Form Title: {data1['form_schema']['title']}")
    print(f"Fields: {[f['id'] for f in data1['form_schema']['fields']]}")
else:
    print("No form generated")
    print(f"Chat response: {data1.get('chat_response')}")

# Test 2: If form generated, submit it
if data1.get('form_schema'):
    session_id = data1['session_id']
    print(f"\n=== Test 2: Submitting movie form ===")
    r2 = requests.post(f"{BASE}/api/submit", json={
        "session_id": session_id,
        "form_values": {
            "movie_title": "The Matrix",
            "region": "US"
        }
    })
    print(f"Status: {r2.status_code}")
    data2 = r2.json()
    print(f"Flow stage: {data2.get('flow_stage')}")
    if data2.get('comparison'):
        comp = data2['comparison']
        print(f"Winner: {comp.get('winner')}")
        print(f"Vendor totals: {comp.get('vendor_totals')}")
        print(f"Per-item details: {len(comp.get('per_item', []))} items")
        print(f"Savings: ${comp.get('savings')}")
    else:
        print("No comparison data")
        print(f"Full response keys: {list(data2.keys())}")
