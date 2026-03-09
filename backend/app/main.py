"""
main.py — FastAPI application entry point.
"""

import logging
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from app.routers.chat     import router as chat_router
from app.routers.sessions import router as sessions_router

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Dynamic Form Builder + Price Comparison API",
    description="""
AI-powered backend that combines a dynamic form builder (Phase 1) with a
grocery price comparison engine (Phase 2).

**Key endpoints:**
- `POST /api/chat`   — send a user message, get back a dynamic form schema
- `POST /api/submit` — submit a filled form, trigger price comparison
- `GET  /api/health` — health check with session stats

**Flow:**
1. Call `/api/chat` with user message → receive `session_id` + `form_schema`
2. User fills the form in the React UI
3. Call `/api/submit` with `session_id` + `form_values` → receive `comparison` result
4. Optionally call `/api/chat` again with the same `session_id` to update the form
    """,
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# ── CORS — allow React dev server ─────────────────────────────────────────────
allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=     allowed_origins,
    allow_credentials= True,
    allow_methods=     ["*"],
    allow_headers=     ["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(chat_router)
app.include_router(sessions_router)

# ── Root ──────────────────────────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
async def root():
    return {
        "name":    "Dynamic Form Builder API",
        "version": "2.0.0",
        "docs":    "/docs",
        "health":  "/api/health"
    }

logger.info("FastAPI app initialized — visit /docs for interactive API explorer")
