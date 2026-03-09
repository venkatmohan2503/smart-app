"""
schemas.py — Request and Response models for the FastAPI endpoints.
Keeps the API contract clean and separate from the graph's internal state.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


# ── Requests ──────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message:    str   = Field(..., min_length=1, max_length=2000, description="User's chat message")
    session_id: Optional[str] = Field(None, description="Existing session ID. Omit to start a new session.")
    zip_code:   Optional[str] = Field(None, description="User's zip code (overrides any zip in message)")

    class Config:
        json_schema_extra = {
            "example": {
                "message":    "I need to buy groceries this week",
                "session_id": None,
                "zip_code":   "44136"
            }
        }


class SubmitRequest(BaseModel):
    session_id:  str  = Field(..., description="Session ID from /chat response")
    form_values: dict = Field(..., description="Key-value pairs of filled form fields")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "abc12345",
                "form_values": {
                    "items":       ["Whole Milk", "Eggs", "Bread"],
                    "zip_code":    "44136",
                    "organic_only": False
                }
            }
        }


# ── Responses ─────────────────────────────────────────────────────────────────

class VendorPrice(BaseModel):
    price:        Optional[float]
    matched_name: str
    in_stock:     bool
    on_sale:      bool = False


class ItemComparison(BaseModel):
    item:   str
    prices: Dict[str, VendorPrice]   # vendor name → price info


class ComparisonResult(BaseModel):
    vendor_totals: Dict[str, float]  # { "Kroger": 21.93, "Walmart": 23.68 }
    winner:        str
    savings:       float
    per_item:      List[ItemComparison]
    missing_items: Dict[str, List[str]]
    item_count:    int


class ChatResponse(BaseModel):
    session_id:        str
    flow_stage:        str           # building | validating | comparing | confirmed | error
    chat_response:     Optional[str]
    form_schema:       Optional[dict]
    schema_version:    int
    domain:            Optional[str]
    comparison:        Optional[ComparisonResult]
    validation_errors: Optional[List[str]]
    is_valid:          bool

    class Config:
        json_schema_extra = {
            "example": {
                "session_id":    "abc12345",
                "flow_stage":    "building",
                "chat_response": "Here's your grocery form! Fill in the items and zip code, then click Compare Prices.",
                "form_schema": {
                    "form_id":      "f1a2b3c4",
                    "domain":       "shopping",
                    "title":        "Grocery Shopping List",
                    "version":      1,
                    "fields":       [],
                    "submit_label": "Compare Prices →",
                    "chat_message": "..."
                },
                "schema_version":    1,
                "domain":            "shopping",
                "comparison":        None,
                "validation_errors": None,
                "is_valid":          False
            }
        }


class SessionInfo(BaseModel):
    session_id:     str
    flow_stage:     str
    domain:         Optional[str]
    schema_version: int
    has_comparison: bool
    message_count:  int


class HealthResponse(BaseModel):
    status:          str
    version:         str
    session_stats:   dict
    kroger_api_configured: bool
