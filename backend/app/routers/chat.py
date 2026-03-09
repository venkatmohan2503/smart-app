"""
chat.py — /api/chat and /api/submit endpoints.

POST /api/chat   → user sends a message, gets back a form schema (or clarification)
POST /api/submit → user submits the filled form, gets back price comparison result
"""

import logging
from fastapi import APIRouter, HTTPException

from app.core.schemas   import ChatRequest, SubmitRequest, ChatResponse, ComparisonResult, ItemComparison, VendorPrice
from app.services.graph   import graph, initial_state, AppState
from app.services.session import session_store

router = APIRouter(prefix="/api", tags=["chat"])
logger = logging.getLogger(__name__)


def _state_to_response(state: AppState) -> ChatResponse:
    """Convert internal AppState dict → clean ChatResponse for the API consumer."""
    comparison = None
    if state.get("comparison"):
        c = state["comparison"]
        per_item = [
            ItemComparison(
                item=row["item"],
                prices={
                    vendor: VendorPrice(
                        price=        info.get("price"),
                        matched_name= info.get("matched_name", row["item"]),
                        in_stock=     info.get("in_stock", False),
                        on_sale=      info.get("on_sale", False)
                    )
                    for vendor, info in row["prices"].items()
                }
            )
            for row in c.get("per_item", [])
        ]
        comparison = ComparisonResult(
            vendor_totals= c.get("vendor_totals", {}),
            winner=        c.get("winner", ""),
            savings=       c.get("savings", 0),
            per_item=      per_item,
            missing_items= c.get("missing_items", {}),
            item_count=    c.get("item_count", 0)
        )

    return ChatResponse(
        session_id=        state["session_id"],
        flow_stage=        state.get("flow_stage", "building"),
        chat_response=     state.get("chat_response"),
        form_schema=       state.get("form_schema"),
        schema_version=    state.get("schema_version", 0),
        domain=            state.get("domain"),
        comparison=        comparison,
        validation_errors= state.get("validation_errors"),
        is_valid=          state.get("is_valid", False)
    )


@router.post("/chat", response_model=ChatResponse, summary="Send a chat message")
async def chat(req: ChatRequest):
    """
    Send a user message. The graph will:
    - Classify intent (new form / update / submit / clarify)
    - Generate or update the form schema
    - Return a chat response + updated form schema

    Pass `session_id` from a previous response to continue a conversation.
    Omit `session_id` (or pass null) to start a fresh session.
    """
    try:
        # Load or create session state
        if req.session_id and session_store.exists(req.session_id):
            state = session_store.get(req.session_id)
            state["current_message"] = req.message
            state["vendor_results"]  = []   # reset for this turn
            logger.info(f"Continuing session {req.session_id}")
        else:
            state = initial_state(req.message)
            logger.info(f"New session {state['session_id']}")

        # Override zip code if provided in request
        if req.zip_code:
            if not state.get("form_values"):
                state["form_values"] = {}
            state["form_values"]["zip_code"] = req.zip_code

        # Run the graph
        result = graph.invoke(state)

        # Persist updated state
        session_store.set(result["session_id"], result)

        return _state_to_response(result)

    except Exception as e:
        logger.exception(f"Error in /api/chat: {e}")
        # Handle Anthropic API overload errors
        if "OverloadedError" in str(type(e).__name__) or "529" in str(e):
            raise HTTPException(status_code=503, detail="AI service is temporarily busy. Please try again in a moment.")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/submit", response_model=ChatResponse, summary="Submit a filled form")
async def submit(req: SubmitRequest):
    """
    Submit a filled form. The graph will:
    - Validate all required fields
    - If grocery domain → fan out to Kroger, Walmart, Whole Foods (parallel)
    - Return price comparison result with winner and per-item breakdown
    - If other domain → return confirmation message

    Requires a valid `session_id` from a previous /chat call.
    """
    if not session_store.exists(req.session_id):
        raise HTTPException(
            status_code=404,
            detail=f"Session '{req.session_id}' not found or expired. Start a new session with /api/chat."
        )

    try:
        state = session_store.get(req.session_id)

        # Inject form values and force submit intent
        state["form_values"]    = req.form_values
        state["current_message"]= "submit"
        state["intent"]         = "submit"
        state["confidence"]     = 0.99
        state["vendor_results"] = []    # reset parallel results

        logger.info(f"Submit for session {req.session_id} | domain={state.get('domain')} | items={req.form_values.get('items', [])}")

        result = graph.invoke(state)
        session_store.set(result["session_id"], result)

        return _state_to_response(result)

    except Exception as e:
        logger.exception(f"Error in /api/submit: {e}")
        # Handle Anthropic API overload errors
        if "OverloadedError" in str(type(e).__name__) or "529" in str(e):
            raise HTTPException(status_code=503, detail="AI service is temporarily busy. Please try again in a moment.")
        raise HTTPException(status_code=500, detail=str(e))
