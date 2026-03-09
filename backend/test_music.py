"""Test music lesson price comparison"""
import requests
import json

BASE_URL = "http://localhost:8000"

# Test 1: Create a new session and ask for music lesson comparison
print("=== Test 1: Create session for music lessons ===")
response = requests.post(f"{BASE_URL}/api/chat", json={
    "session_id": None,
    "message": "I want to compare prices for piano and guitar lessons"
})
print(f"Status: {response.status_code}")
data = response.json()
print(f"Domain: {data.get('domain')}")
print(f"Flow stage: {data.get('flow_stage')}")
print(f"Chat: {data.get('chat_response', '')[:150]}...")

if data.get('form_schema'):
    print(f"\n✅ Form generated!")
    print(f"Form title: {data['form_schema'].get('title')}")
    print(f"Fields:")
    for field in data['form_schema']['fields']:
        print(f"  - {field['id']}: {field['type']} (value: {field.get('value')})")
    session_id = data['session_id']
else:
    print(f"\n❌ ERROR: No form generated!")
    exit(1)

print()

# Test 2: Submit the form with lessons
print("=== Test 2: Submit form to compare lesson prices ===")
form_values = {
    "instruments": ["Piano", "Guitar"],
    "skill_level": "Beginner",
    "lesson_format": "Either",
    "duration": "60 minutes"
}
response = requests.post(f"{BASE_URL}/api/submit", json={
    "session_id": session_id,
    "form_values": form_values
})
data = response.json()
print(f"Flow stage: {data.get('flow_stage')}")

if data.get('comparison'):
    comp = data['comparison']
    print(f"\n✅ Comparison successful!")
    print(f"\nVendor Totals: {comp.get('vendor_totals')}")
    print(f"Winner: {comp.get('winner')}")
    print(f"Savings: ${comp.get('savings')}")
    print(f"Item count: {comp.get('item_count')}")
    
    print("\nPer-item breakdown:")
    for item in comp.get('per_item', []):
        print(f"\n  {item['item']}:")
        for vendor, details in item['prices'].items():
            price = details.get('price', 'N/A')
            matched_name = details.get('matched_name', '')
            lesson_format = details.get('format', '')
            print(f"    {vendor}: ${price} - {matched_name} ({lesson_format})")
    
    print(f"\n\nAI Recommendation:")
    print(f"{data.get('chat_response', '')[:400]}...")
else:
    print("❌ No comparison data!")
    print(f"Chat Response: {data.get('chat_response', '')}")
