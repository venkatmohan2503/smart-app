"""Test movie flow with popular Netflix content"""
import requests

BASE = "http://localhost:8000"

# Test with different movies
test_movies = ["Stranger Things", "Wednesday", "The Crown", "Avatar The Last Airbender"]

for movie in test_movies:
    print(f"\n=== Testing: {movie} ===")
    r1 = requests.post(f"{BASE}/api/chat", json={"message": f"Compare streaming prices for {movie}"})
    if r1.status_code == 200:
        data1 = r1.json()
        session_id = data1.get('session_id')
        domain = data1.get('domain')
        print(f"Domain: {domain}")
        
        if data1.get('form_schema'):
            r2 = requests.post(f"{BASE}/api/submit", json={
                "session_id": session_id,
                "form_values": {"movies": [movie]}
            })
            if r2.status_code == 200:
                data2 = r2.json()
                comp = data2.get('comparison')
                if comp:
                    print(f"Totals: {comp.get('vendor_totals')}")
                    print(f"Winner: {comp.get('winner')}")
                    items = comp.get('per_item', [])
                    if items:
                        print(f"Platforms for '{items[0]['item']}':")
                        for platform, info in items[0].get('prices', {}).items():
                            status = "Available" if info.get('in_stock') else "Not Available"
                            price = f"${info.get('price'):.2f}" if info.get('price') else "N/A"
                            print(f"  {platform}: {status} - {price}")
                    break  # Exit on first successful test
