"""Test that musical lessons are properly rejected"""
import requests
import json

BASE_URL = "http://localhost:8000"

print("=== Test: Musical Lessons Request ===")
response = requests.post(f"{BASE_URL}/api/chat", json={
    "session_id": None,
    "message": "I want to compare prices for musical lessons"
})
data = response.json()

print(f"Status: {response.status_code}")
print(f"Domain: {data.get('domain')}")
print(f"Flow stage: {data.get('flow_stage')}")
print(f"\nChat Response:\n{data.get('chat_response', '')}")

if data.get('form_schema'):
    print(f"\n❌ ERROR: Form was generated when it shouldn't have been!")
    print(f"Form title: {data['form_schema'].get('title')}")
else:
    print(f"\n✅ SUCCESS: No form generated for unsupported domain")
