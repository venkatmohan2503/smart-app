"""
sessions.py — Session management and health endpoints.

GET    /api/session/{id}  → inspect current session state
DELETE /api/session/{id}  → clear session (start over)
GET    /api/health        → server health + session stats
"""

import os
import logging
from fastapi import APIRouter, HTTPException

from app.core.schemas   import SessionInfo, HealthResponse
from app.services.session import session_store

router = APIRouter(tags=["sessions"])
logger = logging.getLogger(__name__)

APP_VERSION = "2.0.0"


@router.get("/api/session/{session_id}", response_model=SessionInfo, summary="Get session info")
async def get_session(session_id: str):
    """
    Inspect current session state — useful for debugging and frontend state sync.
    Returns a lightweight summary (not the full AppState).
    """
    state = session_store.get(session_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found or expired.")
    return SessionInfo(
        session_id=     session_id,
        flow_stage=     state.get("flow_stage", "building"),
        domain=         state.get("domain"),
        schema_version= state.get("schema_version", 0),
        has_comparison= state.get("comparison") is not None,
        message_count=  len(state.get("chat_history", []))
    )


@router.delete("/api/session/{session_id}", summary="Delete a session")
async def delete_session(session_id: str):
    """Clear a session. The user will start fresh on their next /api/chat call."""
    existed = session_store.delete(session_id)
    if not existed:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return {"message": f"Session '{session_id}' cleared.", "session_id": session_id}


@router.get("/api/health", response_model=HealthResponse, summary="Health check")
async def health():
    """
    Health check endpoint. Returns:
    - Server status
    - Session store stats (active sessions, TTL)
    - Whether Kroger API credentials are configured
    """
    return HealthResponse(
        status=        "ok",
        version=       APP_VERSION,
        session_stats= session_store.stats(),
        kroger_api_configured= bool(
            os.getenv("KROGER_CLIENT_ID") and os.getenv("KROGER_CLIENT_SECRET")
        )
    )
