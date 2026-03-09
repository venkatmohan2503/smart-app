# Dynamic Form Builder — FastAPI Backend

Phase 2 backend. Wraps the unified LangGraph in a REST API.

## Project Structure

```
backend/
├── app/
│   ├── main.py                  # FastAPI app, CORS, router registration
│   ├── routers/
│   │   ├── chat.py              # POST /api/chat, POST /api/submit
│   │   └── sessions.py          # GET/DELETE /api/session/{id}, GET /api/health
│   ├── core/
│   │   └── schemas.py           # Pydantic request/response models
│   └── services/
│       ├── graph.py             # Unified LangGraph (Phase 1 + Price Comparison)
│       └── session.py           # In-memory session store with TTL
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── test_api.py                  # Integration tests
```

## Quickstart

### 1. Set up environment variables

```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
# Optionally add KROGER_CLIENT_ID and KROGER_CLIENT_SECRET for real prices
```

### 2. Build and run with Docker

```bash
docker-compose up --build
```

Server starts at **http://localhost:8000**

### 3. Explore the API

Open **http://localhost:8000/docs** — interactive Swagger UI with all endpoints.

### 4. Run integration tests (server must be running)

```bash
python test_api.py
```

---

## API Endpoints

### `POST /api/chat`
Send a user message. Returns a form schema + chat response.

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "I need to buy groceries this week"}'
```

Response:
```json
{
  "session_id":    "abc12345",
  "flow_stage":    "building",
  "chat_response": "Here's your grocery form!",
  "form_schema":   { "title": "Grocery Shopping List", "fields": [...] },
  "domain":        "shopping"
}
```

### `POST /api/submit`
Submit a filled form. Triggers price comparison for grocery domain.

```bash
curl -X POST http://localhost:8000/api/submit \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "abc12345",
    "form_values": {
      "items": ["Whole Milk", "Eggs", "Bread"],
      "zip_code": "44136"
    }
  }'
```

Response:
```json
{
  "session_id":    "abc12345",
  "flow_stage":    "confirmed",
  "chat_response": "Kroger wins at $11.77, saving you $1.48 vs Walmart!",
  "comparison": {
    "winner":        "Kroger",
    "savings":       1.48,
    "vendor_totals": { "Kroger": 11.77, "Walmart": 13.25, "Whole Foods": 16.47 },
    "per_item":      [...]
  }
}
```

### `GET /api/session/{session_id}`
Inspect current session state.

### `DELETE /api/session/{session_id}`
Clear a session and start over.

### `GET /api/health`
Health check with session store stats.

---

## flow_stage Values

| Value        | Meaning                                        |
|--------------|------------------------------------------------|
| `building`   | Form schema generated, waiting for user to fill |
| `validating` | Form submitted, validation ran (may have errors)|
| `comparing`  | Price comparison in progress                   |
| `confirmed`  | Flow complete (comparison or confirmation done) |
| `error`      | Something went wrong                           |

React reads `flow_stage` to decide what to render:
- `building`   → show dynamic form panel
- `validating` → highlight error fields in red
- `confirmed`  → show price comparison table + order buttons

---

## Adding Real Vendor APIs

### Kroger (real prices available now)
1. Register free at https://developer.kroger.com
2. Create app → get `Client ID` + `Client Secret`
3. Add to `.env`: `KROGER_CLIENT_ID=...` and `KROGER_CLIENT_SECRET=...`
4. Restart: `docker-compose up`

### Walmart (Phase 4)
- Sign up at https://serpapi.com or https://searchapi.io
- Replace body of `walmart_node()` in `app/services/graph.py`
- No graph topology changes needed

### Whole Foods / more stores (Phase 4)
- Apply for Instacart IDP Partner API
- Add a new node + one `Send()` in `fan_out_to_vendors`
- Graph scales horizontally — each new store = one new node

---

## Development (without Docker)

```bash
pip install -r requirements.txt
cp .env.example .env   # add your keys
uvicorn app.main:app --reload --port 8000
```

Hot-reload is enabled — save any file in `app/` and the server restarts automatically.
