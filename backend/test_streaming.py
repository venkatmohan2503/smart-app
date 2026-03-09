"""Test streaming price comparison with new logic"""
import requests
import json

BASE_URL = "http://localhost:8000"

# Test 1: Create a new session and ask for movie comparison
print("=== Test 1: Create session ===")
response = requests.post(f"{BASE_URL}/api/chat", json={
    "session_id": None,
    "message": "I want to compare streaming prices for The Matrix and Inception"
})
print(f"Status code: {response.status_code}")
data = response.json()
print(f"Response keys: {data.keys()}")

if 'session_id' not in data:
    print(f"Error response: {json.dumps(data, indent=2)}")
    exit(1)

session_id = data['session_id']
print(f"Session ID: {session_id}")
print(f"Domain: {data.get('domain')}")
print(f"Flow stage: {data.get('flow_stage')}")
print(f"Chat: {data.get('chat_response', '')[:100]}...")

if data.get('form_schema'):
    print(f"\nForm generated with {len(data['form_schema']['fields'])} fields")
    for field in data['form_schema']['fields']:
        print(f"  - {field['id']}: {field['type']} (value: {field.get('value')})")
print()

# Test 2: Submit the form
print("=== Test 2: Submit form ===")
form_values = {
    "movies": ["The Matrix", "Inception"]
}
response = requests.post(f"{BASE_URL}/api/submit", json={
    "session_id": session_id,
    "form_values": form_values
})
data = response.json()
print(f"Flow stage: {data.get('flow_stage')}")

if data.get('comparison'):
    comp = data['comparison']
    print(f"\nVendor Totals: {comp.get('vendor_totals')}")
    print(f"Winner: {comp.get('winner')}")
    print(f"Savings: ${comp.get('savings')}")
    print(f"Item count: {comp.get('item_count')}")
    
    print("\nPer-item breakdown:")
    for item in comp.get('per_item', []):
        print(f"  {item['item']}:")
        for vendor, details in item['prices'].items():
            price = details.get('price', 'N/A')
            in_stock = details.get('in_stock', False)
            print(f"    {vendor}: ${price} (in_stock: {in_stock})")
    
    print(f"\nChat Response: {data.get('chat_response', '')[:300]}...")
else:
    print("No comparison data!")
    print(f"Chat Response: {data.get('chat_response', '')}")

