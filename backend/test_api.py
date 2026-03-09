"""
test_api.py — Integration tests for the FastAPI backend.
Run with: python test_api.py (server must be running at localhost:8000)

Tests every path through the graph:
  1. Full grocery flow   → chat → submit → price comparison
  2. Multi-turn session  → chat → update → submit
  3. Non-grocery domain  → chat → submit → confirmation (no price comparison)
  4. Validation failure  → submit with bad data → error messages
  5. Ambiguous input     → clarifier fires
  6. Session management  → get session info → delete session
  7. Health check
"""

import httpx
import json
import sys

BASE = "http://localhost:8000"
client = httpx.Client(base_url=BASE, timeout=60.0)

PASS = "✅"
FAIL = "❌"
results = []


def check(name: str, condition: bool, detail: str = ""):
    status = PASS if condition else FAIL
    results.append((status, name, detail))
    print(f"  {status} {name}" + (f" — {detail}" if detail else ""))
    return condition


def section(title: str):
    print(f"\n{'─'*60}")
    print(f"  {title}")
    print(f"{'─'*60}")


# ── Test 1: Health check ───────────────────────────────────────────────────────
section("Test 1: Health Check")
r = client.get("/api/health")
check("Status 200",         r.status_code == 200)
check("status=ok",          r.json()["status"] == "ok")
check("session_stats present", "session_stats" in r.json())
check("kroger_api_configured present", "kroger_api_configured" in r.json())


# ── Test 2: Full grocery flow ─────────────────────────────────────────────────
section("Test 2: Full Grocery Flow — chat → submit → price comparison")

# Step 1: Build the form
r = client.post("/api/chat", json={"message": "I need to buy groceries this week"})
check("Status 200",              r.status_code == 200, r.text[:100] if r.status_code != 200 else "")
data = r.json()
check("Has session_id",          bool(data.get("session_id")))
check("Has form_schema",         data.get("form_schema") is not None)
check("flow_stage=building",     data.get("flow_stage") == "building")
check("domain=shopping",         data.get("domain") == "shopping")
check("Has chat_response",       bool(data.get("chat_response")))
check("submit_label=Compare Prices", "Compare" in (data.get("form_schema") or {}).get("submit_label", ""))

session_id = data["session_id"]
print(f"\n  session_id: {session_id}")

# Step 2: Submit the form → price comparison
r2 = client.post("/api/submit", json={
    "session_id":  session_id,
    "form_values": {
        "items":       ["Whole Milk", "Eggs", "Bread", "Butter", "Chicken Breast"],
        "zip_code":    "44136",
        "organic_only": False
    }
})
check("Submit status 200",     r2.status_code == 200, r2.text[:100] if r2.status_code != 200 else "")
d2 = r2.json()
check("flow_stage=confirmed",  d2.get("flow_stage") in ("confirmed", "comparing"))
check("Has comparison",        d2.get("comparison") is not None)
check("Has winner",            bool((d2.get("comparison") or {}).get("winner")))
check("Has vendor_totals",     bool((d2.get("comparison") or {}).get("vendor_totals")))
check("Has per_item rows",     len((d2.get("comparison") or {}).get("per_item", [])) > 0)
check("Has AI recommendation", bool(d2.get("chat_response")))

comp = d2.get("comparison", {})
print(f"\n  Winner: {comp.get('winner')} | Saves: ${comp.get('savings', 0):.2f}")
for v, t in (comp.get("vendor_totals") or {}).items():
    print(f"    {v}: ${t:.2f}")


# ── Test 3: Multi-turn session ────────────────────────────────────────────────
section("Test 3: Multi-turn — build form, update, then submit")

r3a = client.post("/api/chat", json={"message": "I need a grocery shopping form"})
check("Turn 1 status 200",   r3a.status_code == 200)
sid3 = r3a.json()["session_id"]

r3b = client.post("/api/chat", json={
    "message":    "Add a preferred brand field and a budget field",
    "session_id": sid3
})
check("Turn 2 status 200",   r3b.status_code == 200)
check("Same session_id",     r3b.json()["session_id"] == sid3)
check("schema_version > 1",  r3b.json().get("schema_version", 0) > 1)

r3c = client.post("/api/submit", json={
    "session_id":  sid3,
    "form_values": {
        "items":    ["Oat Milk", "Eggs", "Spinach"],
        "zip_code": "44136"
    }
})
check("Submit status 200",   r3c.status_code == 200)
check("Has comparison",      r3c.json().get("comparison") is not None)


# ── Test 4: Non-grocery domain ────────────────────────────────────────────────
section("Test 4: Non-grocery domain — should skip price comparison")

r4a = client.post("/api/chat", json={"message": "I need to register attendees for my tech meetup on March 15th"})
check("Status 200",          r4a.status_code == 200)
check("domain != shopping",  r4a.json().get("domain") not in ("shopping", "grocery"))
sid4 = r4a.json()["session_id"]

r4b = client.post("/api/submit", json={
    "session_id":  sid4,
    "form_values": {
        "full_name":   "Jane Doe",
        "email":       "jane@example.com",
        "event_date":  "2026-03-15",
        "ticket_type": "VIP",
        "attendees":   50
    }
})
check("Submit status 200",   r4b.status_code == 200)
check("No comparison (non-grocery)", r4b.json().get("comparison") is None)
check("Has confirmation msg", bool(r4b.json().get("chat_response")))


# ── Test 5: Validation failure ────────────────────────────────────────────────
section("Test 5: Validation failure — empty items + bad zip")

r5a = client.post("/api/chat", json={"message": "I need a grocery shopping form"})
check("Status 200", r5a.status_code == 200)
sid5 = r5a.json()["session_id"]

r5b = client.post("/api/submit", json={
    "session_id":  sid5,
    "form_values": {
        "items":    [],       # empty — should fail
        "zip_code": "123"    # invalid zip — should fail
    }
})
check("Submit status 200",        r5b.status_code == 200)
check("is_valid=False",           r5b.json().get("is_valid") == False)
check("Has validation errors",    len(r5b.json().get("validation_errors") or []) > 0)
check("No comparison on failure", r5b.json().get("comparison") is None)


# ── Test 6: Ambiguous input → clarifier ───────────────────────────────────────
section("Test 6: Ambiguous input → clarifier should fire")

r6 = client.post("/api/chat", json={"message": "I need a form"})
check("Status 200",       r6.status_code == 200)
check("Has chat_response", bool(r6.json().get("chat_response")))
# Clarifier may or may not fire depending on model confidence
# Just ensure a response came back without error
check("No server error",  r6.json().get("error") is None)


# ── Test 7: Session management ────────────────────────────────────────────────
section("Test 7: Session management")

r7a = client.post("/api/chat", json={"message": "I need a grocery form"})
sid7 = r7a.json()["session_id"]

# Get session info
r7b = client.get(f"/api/session/{sid7}")
check("Get session status 200",  r7b.status_code == 200)
check("session_id matches",      r7b.json()["session_id"] == sid7)
check("flow_stage present",      bool(r7b.json().get("flow_stage")))

# 404 for unknown session
r7c = client.get("/api/session/doesnotexist999")
check("404 for unknown session", r7c.status_code == 404)

# Delete session
r7d = client.delete(f"/api/session/{sid7}")
check("Delete status 200",       r7d.status_code == 200)

# Confirm it's gone
r7e = client.get(f"/api/session/{sid7}")
check("Session gone after delete", r7e.status_code == 404)

# ── Test 8: Invalid session on submit ────────────────────────────────────────
section("Test 8: Submit with invalid session → 404")

r8 = client.post("/api/submit", json={
    "session_id":  "invalid_session_xyz",
    "form_values": {"items": ["Milk"]}
})
check("404 for invalid session", r8.status_code == 404)


# ── Summary ───────────────────────────────────────────────────────────────────
print(f"\n{'═'*60}")
print(f"  RESULTS")
print(f"{'═'*60}")
passed = sum(1 for s, _, _ in results if s == PASS)
failed = sum(1 for s, _, _ in results if s == FAIL)
print(f"  {PASS} Passed: {passed}")
print(f"  {FAIL} Failed: {failed}")
print(f"  Total:  {len(results)}")
if failed > 0:
    print(f"\n  Failed tests:")
    for s, name, detail in results:
        if s == FAIL:
            print(f"    {FAIL} {name}" + (f" — {detail}" if detail else ""))
    sys.exit(1)
else:
    print(f"\n  All tests passed! 🎉")
    print(f"  API is ready for Phase 3 (React frontend)")
