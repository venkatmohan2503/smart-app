"""
session.py — In-memory session store with TTL.
Stores AppState between /chat requests so the graph remembers conversation context.

Designed to be drop-in swappable with Redis:
  - Replace SessionStore with a Redis-backed implementation
  - Interface stays identical (get / set / delete / cleanup)
"""

import time
import threading
import logging
from typing import Optional
from copy import deepcopy

logger = logging.getLogger(__name__)

SESSION_TTL_SECONDS = 60 * 60  # 1 hour


class SessionStore:
    """
    Thread-safe in-memory session store.
    Each session holds the full AppState dict so the graph is stateful
    across multiple /api/chat calls within the same conversation.
    """

    def __init__(self, ttl: int = SESSION_TTL_SECONDS):
        self._store:    dict = {}       # session_id → {state, last_accessed}
        self._ttl:      int  = ttl
        self._lock:     threading.Lock = threading.Lock()
        self._start_cleanup_thread()

    # ── Public API ────────────────────────────────────────────────────────────

    def get(self, session_id: str) -> Optional[dict]:
        """Return state for session_id, or None if not found / expired."""
        with self._lock:
            entry = self._store.get(session_id)
            if not entry:
                return None
            if self._is_expired(entry):
                del self._store[session_id]
                logger.debug(f"Session {session_id} expired on read")
                return None
            entry["last_accessed"] = time.time()
            return deepcopy(entry["state"])

    def set(self, session_id: str, state: dict) -> None:
        """Save or update state for session_id."""
        with self._lock:
            self._store[session_id] = {
                "state":         deepcopy(state),
                "last_accessed": time.time(),
                "created_at":    self._store.get(session_id, {}).get("created_at", time.time())
            }
            logger.debug(f"Session {session_id} saved | total sessions: {len(self._store)}")

    def delete(self, session_id: str) -> bool:
        """Delete session. Returns True if it existed."""
        with self._lock:
            existed = session_id in self._store
            self._store.pop(session_id, None)
            if existed:
                logger.info(f"Session {session_id} deleted")
            return existed

    def exists(self, session_id: str) -> bool:
        with self._lock:
            entry = self._store.get(session_id)
            if not entry:
                return False
            if self._is_expired(entry):
                del self._store[session_id]
                return False
            return True

    def stats(self) -> dict:
        """Return store stats — useful for /health endpoint."""
        with self._lock:
            now    = time.time()
            active = sum(1 for e in self._store.values() if not self._is_expired(e))
            return {
                "total_sessions":  len(self._store),
                "active_sessions": active,
                "ttl_seconds":     self._ttl,
            }

    # ── Internal ──────────────────────────────────────────────────────────────

    def _is_expired(self, entry: dict) -> bool:
        return (time.time() - entry["last_accessed"]) > self._ttl

    def _cleanup(self) -> int:
        """Remove expired sessions. Returns count removed."""
        with self._lock:
            expired = [sid for sid, e in self._store.items() if self._is_expired(e)]
            for sid in expired:
                del self._store[sid]
            if expired:
                logger.info(f"Cleanup removed {len(expired)} expired sessions")
            return len(expired)

    def _start_cleanup_thread(self):
        """Background thread cleans up expired sessions every 10 minutes."""
        def _loop():
            while True:
                time.sleep(600)
                self._cleanup()
        t = threading.Thread(target=_loop, daemon=True)
        t.start()


# ── Singleton ─────────────────────────────────────────────────────────────────
session_store = SessionStore()
