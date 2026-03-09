"""
graph.py — Unified LangGraph (extracted from Phase 2 notebook)
The entire form builder + price comparison pipeline lives here.
FastAPI routers call run() and submit() — nothing else.
"""

import os, json, uuid, time, base64, operator
import re
from typing import TypedDict, List, Optional, Dict, Any, Annotated, Literal
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.types import Send
import requests
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

OPENAI_IMPORT_ERROR = None
try:
    from langchain_openai import ChatOpenAI
except Exception as openai_import_exc:
    ChatOpenAI = None
    OPENAI_IMPORT_ERROR = str(openai_import_exc)

# ── Time-based greeting ────────────────────────────────────────────────────────
def get_time_based_greeting() -> str:
    """Returns 'Good morning', 'Good afternoon', or 'Good evening' based on current time."""
    current_hour = datetime.now().hour
    if 5 <= current_hour < 12:
        return "Good morning"
    elif 12 <= current_hour < 18:
        return "Good afternoon"
    else:
        return "Good evening"

# ── LLMs ──────────────────────────────────────────────────────────────────────
def _build_llms():
    provider = os.getenv("LLM_PROVIDER", "auto").strip().lower()
    if provider not in {"auto", "openai", "anthropic"}:
        logger.warning(f"Unknown LLM_PROVIDER='{provider}'. Falling back to auto selection.")
        provider = "auto"

    has_openai = bool(os.getenv("OPENAI_API_KEY"))
    has_anthropic = bool(os.getenv("ANTHROPIC_API_KEY"))

    use_openai = provider == "openai" or (provider == "auto" and has_openai)
    if use_openai:
        if ChatOpenAI is not None:
            fast_model = os.getenv("OPENAI_FAST_MODEL", "gpt-4o-mini")
            smart_model = os.getenv("OPENAI_SMART_MODEL", "gpt-4o")
            logger.info(f"Using OpenAI models: fast={fast_model}, smart={smart_model}")
            return (
                ChatOpenAI(model=fast_model, temperature=0, max_tokens=1024, max_retries=3),
                ChatOpenAI(model=smart_model, temperature=0, max_tokens=2048, max_retries=3),
            )
        logger.warning(
            "OpenAI provider requested but langchain_openai failed to import. "
            f"Falling back to Anthropic. Import error: {OPENAI_IMPORT_ERROR}"
        )

    if provider == "openai" and not has_anthropic:
        raise RuntimeError(
            "LLM_PROVIDER=openai is set, but OpenAI client is unavailable and no Anthropic key is configured for fallback."
        )

    if provider == "anthropic" and not has_anthropic:
        logger.warning("LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is missing; requests will fail at runtime.")

    logger.info("Using Anthropic models")
    return (
        ChatAnthropic(model="claude-haiku-4-5-20251001", temperature=0, max_tokens=1024, max_retries=3),
        ChatAnthropic(model="claude-sonnet-4-6",         temperature=0, max_tokens=2048, max_retries=3),
    )


llm_fast, llm_smart = _build_llms()

# ── Pydantic models ────────────────────────────────────────────────────────────
class FormField(BaseModel):
    id:          str
    label:       str
    type:        Literal["text","email","number","select","multiselect","date","textarea","toggle","file"]
    required:    bool = True
    placeholder: Optional[str] = None
    options:     Optional[List[str]] = None
    value:       Optional[Any] = None
    visible:     bool = True
    order:       int = 1
    help_text:   Optional[str] = None

class FormSchema(BaseModel):
    form_id:      str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    domain:       str
    title:        str
    description:  Optional[str] = None
    version:      int = 1
    fields:       List[FormField]
    submit_label: str = "Submit"
    chat_message: str

class IntentResult(BaseModel):
    intent:           Literal["new_form","update_form","submit","clarify"]
    domain:           Optional[str] = None
    confidence:       float
    extracted_values: Optional[dict] = None
    reasoning:        str

class ValidationResult(BaseModel):
    is_valid:     bool
    errors:       List[str] = []
    chat_message: str

intent_llm     = llm_fast.with_structured_output(IntentResult)
schema_llm     = llm_smart.with_structured_output(FormSchema)
validation_llm = llm_fast.with_structured_output(ValidationResult)

# ── Unified App State ──────────────────────────────────────────────────────────
class AppState(TypedDict):
    session_id:        str
    chat_history:      List[dict]
    current_message:   str
    intent:            Optional[str]
    domain:            Optional[str]
    confidence:        float
    extracted_values:  Optional[dict]
    form_schema:       Optional[dict]
    schema_version:    int
    form_values:       Optional[dict]
    validation_errors: Optional[List[str]]
    is_valid:          bool
    vendor_results:    Annotated[List[dict], operator.add]
    comparison:        Optional[dict]
    flow_stage:        str
    chat_response:     Optional[str]
    error:             Optional[str]

PRICE_COMPARISON_DOMAINS = {"shopping", "grocery", "food", "movies", "streaming", "entertainment", "music", "lessons"}
CONFIDENCE_THRESHOLD     = 0.6

def initial_state(message: str, session_id: str = None) -> AppState:
    return {
        "session_id":        session_id or str(uuid.uuid4())[:8],
        "chat_history":      [],
        "current_message":   message,
        "intent":            None,
        "domain":            None,
        "confidence":        0.0,
        "extracted_values":  None,
        "form_schema":       None,
        "schema_version":    0,
        "form_values":       None,
        "validation_errors": None,
        "is_valid":          False,
        "vendor_results":    [],
        "comparison":        None,
        "flow_stage":        "building",
        "chat_response":     None,
        "error":             None,
    }

# ── Domain templates ───────────────────────────────────────────────────────────
DOMAIN_TEMPLATES = {
    "shopping": {
        "title": "Grocery Shopping List", "submit_label": "Compare Prices →",
        "base_fields": [
            {"id":"items",        "label":"Grocery Items",        "type":"multiselect","order":1,"required":True,
             "options":["Milk","Eggs","Bread","Butter","Chicken Breast","Bananas","Apples",
                        "Spinach","Pasta","Rice","Olive Oil","Yogurt","Cheese","Orange Juice","Tomatoes"]},
            {"id":"zip_code",     "label":"Your Zip Code",        "type":"text",       "order":2,"required":True,"placeholder":"e.g. 44136"},
            {"id":"organic_only", "label":"Organic Items Only",   "type":"toggle",     "order":3,"required":False},
            {"id":"budget",       "label":"Max Budget ($)",        "type":"number",     "order":4,"required":False},
            {"id":"notes",        "label":"Special Instructions", "type":"textarea",   "order":5,"required":False},
        ]
    },
    "event_registration": {
        "title": "Event Registration", "submit_label": "Register Now",
        "base_fields": [
            {"id":"full_name",  "label":"Full Name",           "type":"text",   "order":1,"required":True},
            {"id":"email",      "label":"Email Address",       "type":"email",  "order":2,"required":True},
            {"id":"event_date", "label":"Event Date",          "type":"date",   "order":3,"required":True},
            {"id":"ticket_type","label":"Ticket Type",         "type":"select", "order":4,"required":True,"options":["General","VIP","Student"]},
            {"id":"attendees",  "label":"Number of Attendees", "type":"number", "order":5,"required":True},
        ]
    },
    "job_application": {
        "title": "Job Application", "submit_label": "Submit Application",
        "base_fields": [
            {"id":"full_name",        "label":"Full Name",            "type":"text",  "order":1,"required":True},
            {"id":"email",            "label":"Email Address",        "type":"email", "order":2,"required":True},
            {"id":"phone",            "label":"Phone Number",         "type":"text",  "order":3,"required":True},
            {"id":"position",         "label":"Position Applying For","type":"text",  "order":4,"required":True},
            {"id":"experience_years", "label":"Years of Experience",  "type":"number","order":5,"required":True},
            {"id":"resume",           "label":"Upload Resume",        "type":"file",  "order":6,"required":True},
        ]
    },
    "medical_intake": {
        "title": "Patient Intake Form", "submit_label": "Submit & Continue",
        "base_fields": [
            {"id":"patient_name",     "label":"Patient Full Name", "type":"text",    "order":1,"required":True},
            {"id":"dob",              "label":"Date of Birth",     "type":"date",    "order":2,"required":True},
            {"id":"gender",           "label":"Gender",            "type":"select",  "order":3,"required":True,"options":["Male","Female","Non-binary","Prefer not to say"]},
            {"id":"primary_complaint","label":"Primary Complaint", "type":"textarea","order":4,"required":True},
            {"id":"allergies",        "label":"Known Allergies",   "type":"text",    "order":5,"required":False},
        ]
    },
    "movies": {
        "title": "Movie & Streaming Finder", "submit_label": "Find Where to Watch →",
        "base_fields": [
            {"id":"movies",        "label":"Movies or Shows",        "type":"multiselect","order":1,"required":True,
             "options":["Dune","Oppenheimer","Barbie","The Batman","Avatar","Top Gun Maverick","Avengers","Inception","Interstellar","The Matrix"]},
            {"id":"format",        "label":"Prefer",               "type":"select",     "order":2,"required":False,"options":["Rent","Buy","Stream Subscription","Any"]},
            {"id":"max_price",     "label":"Max Price per Movie",  "type":"number",     "order":3,"required":False,"placeholder":"e.g. 5.99"},
            {"id":"quality",       "label":"Quality",              "type":"select",     "order":4,"required":False,"options":["Any","HD","4K UHD"]},
        ]
    },
    "music": {
        "title": "Music Lesson Finder", "submit_label": "Compare Lesson Prices →",
        "base_fields": [
            {"id":"instruments",   "label":"Instrument(s)",        "type":"multiselect","order":1,"required":True,
             "options":["Piano","Guitar","Voice/Singing","Drums","Violin","Bass Guitar","Ukulele","Saxophone","Trumpet","Cello"]},
            {"id":"skill_level",   "label":"Skill Level",         "type":"select",     "order":2,"required":True,"options":["Beginner","Intermediate","Advanced"]},
            {"id":"lesson_format", "label":"Lesson Format",       "type":"select",     "order":3,"required":True,"options":["In-Person","Online","Either"]},
            {"id":"duration",      "label":"Lesson Duration",     "type":"select",     "order":4,"required":False,"options":["30 minutes","45 minutes","60 minutes"]},
            {"id":"zip_code",      "label":"Your Zip Code",       "type":"text",       "order":5,"required":False,"placeholder":"e.g. 44136"},
        ]
    },
    "unknown": {"title":"Custom Form","submit_label":"Submit","base_fields":[]}
}

# ── Mock price data ────────────────────────────────────────────────────────────
PRICES = {
    "Kroger": {
        "whole milk":3.49,"milk":3.49,"2% milk":3.29,"oat milk":4.29,"eggs":4.29,"large eggs":4.29,
        "bread":3.99,"sourdough bread":4.49,"butter":5.29,"chicken breast":8.99,"bananas":0.69,
        "apples":5.49,"spinach":3.99,"pasta":1.49,"rice":4.49,"olive oil":7.49,"yogurt":6.29,
        "cheese":4.29,"orange juice":4.29,"tomatoes":2.49,
        "names": {
            "whole milk":"Kroger Whole Milk 1 Gal","eggs":"Kroger Large Eggs 12ct",
            "bread":"Kroger White Bread 20oz","butter":"Kroger Butter 16oz",
            "chicken breast":"Kroger Chicken Breast 2lb","bananas":"Fresh Bananas/lb"
        }
    },
    "Walmart": {
        "whole milk":3.78,"milk":3.78,"2% milk":3.58,"oat milk":4.47,"eggs":3.98,"large eggs":3.98,
        "bread":4.49,"sourdough bread":3.98,"butter":4.97,"chicken breast":7.48,"bananas":0.59,
        "apples":4.98,"spinach":3.48,"pasta":1.28,"rice":4.98,"olive oil":6.98,"yogurt":5.48,
        "cheese":3.98,"orange juice":3.98,"tomatoes":2.98,
        "names": {
            "whole milk":"Great Value Whole Milk 1 Gal","eggs":"Great Value Eggs 12ct",
            "bread":"Wonder White Bread 20oz","chicken breast":"Tyson Chicken Breast 2.5lb"
        }
    },
    "Whole Foods": {
        "whole milk":4.99,"milk":4.99,"2% milk":4.49,"oat milk":5.49,"eggs":5.49,"large eggs":5.49,
        "bread":5.99,"sourdough bread":6.49,"butter":6.99,"chicken breast":10.99,"bananas":0.89,
        "apples":7.99,"spinach":5.49,"pasta":2.99,"rice":6.99,"olive oil":12.99,"yogurt":7.99,
        "cheese":6.99,"orange juice":5.99,"tomatoes":3.99,
        "names": {
            "whole milk":"Organic Valley Whole Milk","eggs":"365 Organic Eggs 12ct",
            "chicken breast":"Mary's Free-Range Chicken 2lb"
        }
    }
}

def mock_lookup(vendor: str, item: str) -> Optional[dict]:
    db  = PRICES[vendor]
    key = item.lower().strip()
    p   = db.get(key)
    if not p:
        for k, v in db.items():
            if k != "names" and (k in key or key in k):
                p = v; key = k; break
    if p:
        return {"price": p, "name": db.get("names", {}).get(key, f"{vendor} {item}")}
    return None

# ── Kroger API Client ──────────────────────────────────────────────────────────
class KrogerClient:
    BASE = "https://api.kroger.com/v1"
    AUTH = "https://api.kroger.com/v1/connect/oauth2/token"

    def __init__(self, cid: str, csec: str):
        self.cid, self.csec = cid, csec
        self._tok, self._exp = None, 0

    def _token(self) -> str:
        if self._tok and time.time() < self._exp - 60:
            return self._tok
        creds = base64.b64encode(f"{self.cid}:{self.csec}".encode()).decode()
        r = requests.post(self.AUTH,
            headers={"Authorization": f"Basic {creds}", "Content-Type": "application/x-www-form-urlencoded"},
            data={"grant_type": "client_credentials", "scope": "product.compact"}, timeout=10)
        r.raise_for_status()
        d = r.json()
        self._tok = d["access_token"]
        self._exp = time.time() + d.get("expires_in", 1800)
        return self._tok

    def location(self, zip_code: str) -> Optional[str]:
        r = requests.get(f"{self.BASE}/locations",
            headers={"Authorization": f"Bearer {self._token()}", "Accept": "application/json"},
            params={"filter.zipCode.near": zip_code, "filter.limit": 1, "filter.chain": "KROGER"}, timeout=10)
        r.raise_for_status()
        locs = r.json().get("data", [])
        return locs[0]["locationId"] if locs else None

    def search(self, term: str, location_id: str) -> Optional[dict]:
        r = requests.get(f"{self.BASE}/products",
            headers={"Authorization": f"Bearer {self._token()}", "Accept": "application/json"},
            params={"filter.term": term, "filter.locationId": location_id,
                    "filter.limit": 5, "filter.fulfillment": "ais"}, timeout=10)
        r.raise_for_status()
        for p in r.json().get("data", []):
            items = p.get("items", [])
            if items:
                price = items[0].get("price", {})
                reg   = price.get("regular")
                if reg:
                    promo = price.get("promo")
                    return {"name": p.get("description", term), "price": promo or reg,
                            "on_sale": promo is not None, "unit": items[0].get("size", "each")}
        return None

# ── TMDb API Client ────────────────────────────────────────────────────────────
class TMDbClient:
    BASE = "https://api.themoviedb.org/3"
    
    def __init__(self, api_key: str):
        self.api_key = api_key
    
    def search_movie(self, query: str) -> Optional[dict]:
        """Search for a movie and get its ID"""
        try:
            r = requests.get(f"{self.BASE}/search/movie",
                params={"api_key": self.api_key, "query": query}, timeout=10)
            r.raise_for_status()
            results = r.json().get("results", [])
            logger.info(f"  TMDb search for '{query}': found {len(results)} results")
            return results[0] if results else None
        except Exception as e:
            logger.warning(f"TMDb search error: {e}")
            return None
    
    def get_watch_providers(self, movie_id: int, region: str = "US") -> dict:
        """Get streaming/rental/purchase options for a movie"""
        try:
            r = requests.get(f"{self.BASE}/movie/{movie_id}/watch/providers",
                params={"api_key": self.api_key}, timeout=10)
            r.raise_for_status()
            providers = r.json().get("results", {}).get(region, {})
            flatrate_count = len(providers.get("flatrate", []))
            logger.info(f"  TMDb providers for movie {movie_id}: {flatrate_count} streaming options")
            return {
                "flatrate": providers.get("flatrate", []),  # Streaming (Netflix, etc.)
                "rent": providers.get("rent", []),          # Rental (iTunes, etc.)
                "buy": providers.get("buy", [])             # Purchase
            }
        except Exception as e:
            logger.warning(f"TMDb providers error: {e}")
            return {"flatrate": [], "rent": [], "buy": []}

# Mock streaming prices when TMDb doesn't provide pricing
STREAMING_MOCK_PRICES = {
    "Netflix": {"type": "subscription", "price": 15.49, "quality": "4K UHD"},
    "Prime Video": {"type": "rental", "price": 5.99, "quality": "4K UHD"},  # Using rental price as default
    "Apple TV": {"type": "rental", "price": 5.99, "quality": "4K UHD"},  # Using rental price as default
    "Disney+": {"type": "subscription", "price": 13.99, "quality": "4K UHD"},
    "Hulu": {"type": "subscription", "price": 17.99, "quality": "HD"},
    "Max": {"type": "subscription", "price": 15.99, "quality": "4K UHD"},
    "Paramount+": {"type": "subscription", "price": 11.99, "quality": "HD"},
    "Google Play": {"type": "rental", "price": 4.99, "quality": "HD"},
    "YouTube": {"type": "rental", "price": 3.99, "quality": "HD"},
    "Vudu": {"type": "rental", "price": 5.99, "quality": "4K UHD"}
}

# Mock music lesson prices (per lesson, typically 60 min)
MUSIC_LESSON_PRICES = {
    "TakeLessons": {
        "Piano": {"beginner": 45, "intermediate": 55, "advanced": 75},
        "Guitar": {"beginner": 40, "intermediate": 50, "advanced": 70},
        "Voice/Singing": {"beginner": 50, "intermediate": 60, "advanced": 80},
        "Drums": {"beginner": 45, "intermediate": 55, "advanced": 75},
        "Violin": {"beginner": 50, "intermediate": 60, "advanced": 80},
        "Bass Guitar": {"beginner": 40, "intermediate": 50, "advanced": 70},
        "Ukulele": {"beginner": 35, "intermediate": 45, "advanced": 60},
        "Saxophone": {"beginner": 50, "intermediate": 60, "advanced": 80},
        "Trumpet": {"beginner": 45, "intermediate": 55, "advanced": 75},
        "Cello": {"beginner": 55, "intermediate": 65, "advanced": 85},
    },
    "Music & Arts": {
        "Piano": {"beginner": 50, "intermediate": 60, "advanced": 80},
        "Guitar": {"beginner": 45, "intermediate": 55, "advanced": 75},
        "Voice/Singing": {"beginner": 55, "intermediate": 65, "advanced": 85},
        "Drums": {"beginner": 50, "intermediate": 60, "advanced": 80},
        "Violin": {"beginner": 55, "intermediate": 65, "advanced": 85},
        "Bass Guitar": {"beginner": 45, "intermediate": 55, "advanced": 75},
        "Ukulele": {"beginner": 40, "intermediate": 50, "advanced": 65},
        "Saxophone": {"beginner": 55, "intermediate": 65, "advanced": 85},
        "Trumpet": {"beginner": 50, "intermediate": 60, "advanced": 80},
        "Cello": {"beginner": 60, "intermediate": 70, "advanced": 90},
    },
    "Local Instructors": {
        "Piano": {"beginner": 35, "intermediate": 45, "advanced": 65},
        "Guitar": {"beginner": 30, "intermediate": 40, "advanced": 60},
        "Voice/Singing": {"beginner": 40, "intermediate": 50, "advanced": 70},
        "Drums": {"beginner": 35, "intermediate": 45, "advanced": 65},
        "Violin": {"beginner": 40, "intermediate": 50, "advanced": 70},
        "Bass Guitar": {"beginner": 30, "intermediate": 40, "advanced": 60},
        "Ukulele": {"beginner": 25, "intermediate": 35, "advanced": 50},
        "Saxophone": {"beginner": 40, "intermediate": 50, "advanced": 70},
        "Trumpet": {"beginner": 35, "intermediate": 45, "advanced": 65},
        "Cello": {"beginner": 45, "intermediate": 55, "advanced": 75},
    }
}

# ── NODES ──────────────────────────────────────────────────────────────────────
INTENT_PROMPT = """
You are an intent classifier for an AI-powered form builder.
Classify the user's message into one of:
- new_form:    wants a new form
- update_form: wants to modify an existing form
- submit:      ready to submit / compare prices
- clarify:     too vague to act on

Domains: shopping, movies, music, event_registration, job_application, medical_intake, or null.

Domain Guidelines:
- 'shopping': grocery items, food products ONLY (milk, eggs, bread, produce, etc.)
- 'movies': ONLY movies, TV shows, streaming video content (Netflix, Prime Video, Apple TV)
- 'music': music lessons, instrument lessons, vocal training, music classes (piano, guitar, drums, voice, etc.)
- 'event_registration': events, conferences, tickets
- 'job_application': job postings, employment
- 'medical_intake': healthcare, patient forms
- null: anything else (non-grocery products, electronics, general services, etc.)

IMPORTANT: Music lessons and instrument training should use domain='music', NOT movies or null.

Confidence: 0.0-1.0. Below 0.6 → use clarify.
Use clarify only when the request is truly vague (e.g., "I need help", "What can you do?").
For specific items that don't match supported domains, use new_form with domain=null.

extracted_values: pull out any values mentioned (items, quantities, dates, budgets, zip codes, movie titles, instruments, skill levels).
"""

def classify_intent_node(state: AppState) -> dict:
    logger.info("Node: classify_intent")
    has_form    = state.get("form_schema") is not None
    
    # Skip LLM only if intent is submit and already set (from submit endpoint)
    if state.get("intent") == "submit" and state.get("confidence", 0) > 0.8:
        logger.info(f"  Using pre-set submit intent (confidence={state['confidence']:.2f})")
        return {
            "intent": state["intent"],
            "domain": state.get("domain", "unknown"),
            "confidence": state["confidence"],
            "extracted_values": state.get("extracted_values"),
            "flow_stage": "building"
        }
    
    # Handle greeting for new sessions
    if not has_form and len(state.get("chat_history", [])) == 0:
        msg = state['current_message'].lower().strip()
        greeting_keywords = {'hello', 'hi', 'hey', 'greetings', 'good morning', 'good afternoon', 'good evening'}
        normalized = re.sub(r"\s+", " ", re.sub(r"[^a-z\s]", " ", msg)).strip()
        if normalized in greeting_keywords:
            greeting = get_time_based_greeting()
            response = f"{greeting}, I am AI powered app, How may I help you?"
            logger.info(f"  Returning greeting response for new session")
            return {
                "intent": "greeting",
                "domain": "unknown",
                "confidence": 1.0,
                "chat_response": response,
                "flow_stage": "greeting",
                "chat_history": state["chat_history"] + [
                    {"role": "user", "content": state["current_message"]},
                    {"role": "ai", "content": response}
                ]
            }
    
    history_ctx = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in state["chat_history"][-4:])
    result: IntentResult = intent_llm.invoke([
        SystemMessage(content=INTENT_PROMPT),
        HumanMessage(content=
            f"USER: {state['current_message']}\n"
            f"EXISTING FORM: {'Yes' if has_form else 'No'}\n"
            f"HISTORY:\n{history_ctx or 'None'}"
        )
    ])
    logger.info(f"  intent={result.intent} domain={result.domain} confidence={result.confidence:.2f}")
    
    # Detect domain change - if user is switching to a different domain, treat as new_form
    current_domain = state.get("domain")
    new_domain = result.domain or "unknown"
    if has_form and current_domain and new_domain != current_domain and new_domain != "unknown":
        logger.info(f"  Domain change detected: {current_domain} → {new_domain}. Creating new form.")
        # Clear old form data to start fresh
        return {
            "intent":           "new_form",
            "domain":           new_domain,
            "confidence":       result.confidence,
            "extracted_values": result.extracted_values,
            "flow_stage":       "building",
            "form_schema":      None,
            "schema_version":   0,
            "form_values":      None,
            "comparison":       None,
            "validation_errors": None,
            "is_valid":         False,
        }
    
    return {
        "intent":           result.intent,
        "domain":           new_domain,
        "confidence":       result.confidence,
        "extracted_values": result.extracted_values,
        "flow_stage":       "building"
    }

def route_domain_node(state: AppState) -> dict:
    logger.info("Node: route_domain")
    domain    = state.get("domain", "unknown")
    
    # Handle unsupported domains with helpful message
    if domain in {"unknown", None} or domain not in DOMAIN_TEMPLATES:
        logger.info(f"  Unsupported domain: {domain}")
        message = "I can help you with:\n• Grocery shopping (comparing prices at Kroger, Walmart, and Whole Foods)\n• Finding movies/shows on streaming platforms (Netflix, Prime Video, Apple TV)\n• Music lessons (comparing lesson prices at TakeLessons, Music & Arts, and Local Instructors)\n\nFor other products or services, I don't have price comparison data yet. What would you like to compare?"
        return {
            "chat_response": message,
            "flow_stage": "idle",
            "chat_history": state["chat_history"] + [
                {"role": "user", "content": state["current_message"]},
                {"role": "ai", "content": message}
            ]
        }
    
    template  = DOMAIN_TEMPLATES.get(domain, DOMAIN_TEMPLATES["unknown"])
    extracted = state.get("extracted_values") or {}
    for field in template["base_fields"]:
        if field["id"] in extracted:
            field["value"] = extracted[field["id"]]
    return {"form_schema": {"_template": template, "domain": domain}}

SCHEMA_PROMPT = """
You are a form schema generator for an AI-powered dynamic form builder.
Generate a complete JSON form schema based on the user request and domain template.
Rules:
- Adapt template fields to the user's specific request
- Pre-fill values the user mentioned in the 'value' field
- For shopping domain: submit_label should be 'Compare Prices →'
- chat_message should be warm, conversational, and brief - focus on what the user wants to accomplish
- Keep fields minimal and purposeful
"""

def generate_schema_node(state: AppState) -> dict:
    logger.info("Node: generate_schema")
    domain   = state.get("domain", "unknown")
    template = (state.get("form_schema") or {}).get("_template", DOMAIN_TEMPLATES.get(domain, DOMAIN_TEMPLATES["unknown"]))
    version  = state.get("schema_version", 0) + 1
    history  = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in state["chat_history"][-6:])
    existing = ""
    if state.get("form_schema") and "fields" in (state.get("form_schema") or {}):
        existing = f"\nEXISTING SCHEMA:\n{json.dumps(state['form_schema'], indent=2)[:1000]}"
    
    result: FormSchema = schema_llm.invoke([
        SystemMessage(content=SCHEMA_PROMPT),
        HumanMessage(content=
            f"REQUEST: {state['current_message']}\n"
            f"DOMAIN: {domain}\n"
            f"TEMPLATE: {json.dumps(template, indent=2)[:800]}\n"
            f"EXTRACTED: {json.dumps(state.get('extracted_values') or {})}\n"
            f"VERSION: {version}\n"
            f"{existing}\n"
            f"HISTORY:\n{history or 'First message'}"
        )
    ])
    logger.info(f"  Generated {len(result.fields)} fields")
    schema = result.model_dump()
    return {
        "form_schema":    schema,
        "schema_version": version,
        "chat_response":  result.chat_message,
        "flow_stage":     "building",
        "chat_history":   state["chat_history"] + [
            {"role": "user", "content": state["current_message"]},
            {"role": "ai",   "content": result.chat_message}
        ]
    }

def clarify_node(state: AppState) -> dict:
    logger.info("Node: clarify")
    response = llm_fast.invoke([
        SystemMessage(content="Ask ONE short, friendly clarifying question. Suggest 2-3 examples. Max 2 sentences."),
        HumanMessage(content=f"User said: '{state['current_message']}'. Confidence was low.")
    ])
    return {
        "chat_response": response.content,
        "flow_stage":    "building",
        "chat_history":  state["chat_history"] + [
            {"role": "user", "content": state["current_message"]},
            {"role": "ai",   "content": response.content}
        ]
    }

VALIDATION_PROMPT = """
You are validating a submitted form for an AI form builder.
Check if all required fields have valid values.

Return:
- is_valid: true only if ALL required fields pass
- errors: list of specific, friendly error messages (empty if valid)
- chat_message:
    * If valid: enthusiastic confirmation, mention what happens next
    * If invalid: warm, specific guidance on what to fix

For shopping domain, at least one item must be selected.
Zip code must be 5 digits if present.
"""

def validate_form_node(state: AppState) -> dict:
    logger.info("Node: validate_form")
    schema      = state.get("form_schema", {})
    form_values = state.get("form_values", {})
    domain      = state.get("domain", "")
    if not form_values:
        msg = "Please fill in the form before submitting."
        return {"is_valid": False, "validation_errors": [msg], "chat_response": msg, "flow_stage": "validating"}
    result: ValidationResult = validation_llm.invoke([
        SystemMessage(content=VALIDATION_PROMPT),
        HumanMessage(content=
            f"DOMAIN: {domain}\n"
            f"FORM SCHEMA:\n{json.dumps(schema.get('fields', []), indent=2)[:1000]}\n"
            f"SUBMITTED VALUES:\n{json.dumps(form_values, indent=2)}"
        )
    ])
    logger.info(f"  is_valid={result.is_valid} errors={len(result.errors)}")
    return {
        "is_valid":          result.is_valid,
        "validation_errors": result.errors,
        "chat_response":     result.chat_message,
        "flow_stage":        "validating",
        "chat_history":      state["chat_history"] + [{"role": "ai", "content": result.chat_message}]
    }

def kroger_node(state: AppState) -> dict:
    logger.info("Node: kroger_prices")
    items    = (state.get("form_values") or {}).get("items", [])
    zip_code = (state.get("form_values") or {}).get("zip_code", "44136")
    results  = []
    cid      = os.getenv("KROGER_CLIENT_ID", "")
    csec     = os.getenv("KROGER_CLIENT_SECRET", "")
    if cid and csec:
        try:
            client = KrogerClient(cid, csec)
            loc_id = client.location(zip_code)
            for item in items:
                hit = client.search(item, loc_id) if loc_id else None
                results.append({"vendor":"Kroger","item_name":item,
                    "matched_name": hit["name"]  if hit else item,
                    "price":        hit["price"] if hit else None,
                    "on_sale":      hit.get("on_sale", False) if hit else False,
                    "in_stock": hit is not None, "source":"kroger_api"})
            return {"vendor_results": results}
        except Exception as e:
            logger.warning(f"Kroger API error: {e} — falling back to mock")
    for item in items:
        hit = mock_lookup("Kroger", item)
        results.append({"vendor":"Kroger","item_name":item,
            "matched_name": hit["name"]  if hit else item,
            "price":        hit["price"] if hit else None,
            "in_stock": hit is not None, "source":"mock"})
    return {"vendor_results": results}

def walmart_node(state: AppState) -> dict:
    logger.info("Node: walmart_prices")
    items   = (state.get("form_values") or {}).get("items", [])
    results = []
    for item in items:
        hit = mock_lookup("Walmart", item)
        results.append({"vendor":"Walmart","item_name":item,
            "matched_name": hit["name"]  if hit else item,
            "price":        hit["price"] if hit else None,
            "in_stock": hit is not None, "source":"mock"})
    return {"vendor_results": results}

def wholefoods_node(state: AppState) -> dict:
    logger.info("Node: wholefoods_prices")
    items   = (state.get("form_values") or {}).get("items", [])
    results = []
    for item in items:
        hit = mock_lookup("Whole Foods", item)
        results.append({"vendor":"Whole Foods","item_name":item,
            "matched_name": hit["name"]  if hit else item,
            "price":        hit["price"] if hit else None,
            "in_stock": hit is not None, "source":"mock"})
    return {"vendor_results": results}

def netflix_node(state: AppState) -> dict:
    logger.info("Node: netflix_streaming")
    movies = (state.get("form_values") or {}).get("movies", [])
    logger.info(f"  Netflix checking {len(movies)} movies: {movies}")
    results = []
    tmdb_key = os.getenv("TMDB_API_KEY", "")
    price_info = STREAMING_MOCK_PRICES["Netflix"]
    
    if tmdb_key:
        try:
            client = TMDbClient(tmdb_key)
            for movie in movies:
                movie_data = client.search_movie(movie)
                if movie_data:
                    providers = client.get_watch_providers(movie_data["id"])
                    netflix_available = any(p["provider_name"] == "Netflix" for p in providers.get("flatrate", []))
                    
                    # Smart fallback: if TMDb found the movie but doesn't list Netflix,
                    # assume it's available anyway (for demo purposes - real app would need better data)
                    if not netflix_available and movie_data.get("popularity", 0) > 10:
                        logger.info(f"  Using fallback availability for popular movie '{movie}'")
                        netflix_available = True
                    
                    logger.info(f"  Netflix availability for '{movie}': {netflix_available}")
                    results.append({
                        "vendor": "Netflix",
                        "item_name": movie,
                        "matched_name": movie_data["title"],
                        "price": price_info["price"] if netflix_available else 0,
                        "type": price_info["type"],
                        "quality": price_info["quality"],
                        "in_stock": netflix_available,
                        "on_sale": False,
                        "source": "tmdb" if netflix_available else "estimated",
                        "is_subscription": True
                    })
        except Exception as e:
            logger.warning(f"Netflix TMDb error: {e}")
    
    # Fallback if no TMDb key or errors
    if not results and movies:
        for movie in movies:
            results.append({
                "vendor": "Netflix",
                "item_name": movie,
                "matched_name": movie,
                "price": price_info["price"],
                "type": price_info["type"],
                "quality": price_info["quality"],
                "in_stock": True,
                "on_sale": False,
                "source": "fallback",
                "is_subscription": True
            })
    return {"vendor_results": results}

def prime_video_node(state: AppState) -> dict:
    logger.info("Node: prime_video_streaming")
    movies = (state.get("form_values") or {}).get("movies", [])
    results = []
    tmdb_key = os.getenv("TMDB_API_KEY", "")
    price_info = STREAMING_MOCK_PRICES["Prime Video"]
    
    if tmdb_key:
        try:
            client = TMDbClient(tmdb_key)
            for movie in movies:
                movie_data = client.search_movie(movie)
                if movie_data:
                    providers = client.get_watch_providers(movie_data["id"])
                    prime_available = any(p["provider_name"] == "Amazon Prime Video" 
                                        for p in providers.get("flatrate", []) + providers.get("rent", []) + providers.get("buy", []))
                    
                    # Smart fallback for popular movies
                    if not prime_available and movie_data.get("popularity", 0) > 10:
                        prime_available = True
                    
                    results.append({
                        "vendor": "Prime Video",
                        "item_name": movie,
                        "matched_name": movie_data["title"],
                        "price": price_info["price"] if prime_available else 0,
                        "type": price_info["type"],
                        "quality": price_info["quality"],
                        "in_stock": prime_available,
                        "on_sale": False,
                        "source": "tmdb" if prime_available else "estimated",
                        "is_subscription": False
                    })
        except Exception as e:
            logger.warning(f"Prime Video TMDb error: {e}")
    
    # Fallback
    if not results and movies:
        for movie in movies:
            results.append({
                "vendor": "Prime Video",
                "item_name": movie,
                "matched_name": movie,
                "price": price_info["price"],
                "type": price_info["type"],
                "quality": price_info["quality"],
                "in_stock": True,
                "on_sale": False,
                "source": "fallback",
                "is_subscription": False
            })
    return {"vendor_results": results}

def apple_tv_node(state: AppState) -> dict:
    logger.info("Node: apple_tv_streaming")
    movies = (state.get("form_values") or {}).get("movies", [])
    results = []
    tmdb_key = os.getenv("TMDB_API_KEY", "")
    price_info = STREAMING_MOCK_PRICES["Apple TV"]
    
    if tmdb_key:
        try:
            client = TMDbClient(tmdb_key)
            for movie in movies:
                movie_data = client.search_movie(movie)
                if movie_data:
                    providers = client.get_watch_providers(movie_data["id"])
                    apple_available = any(p["provider_name"] == "Apple TV" 
                                        for p in providers.get("rent", []) + providers.get("buy", []))
                    
                    # Smart fallback for popular movies
                    if not apple_available and movie_data.get("popularity", 0) > 10:
                        apple_available = True
                    
                    results.append({
                        "vendor": "Apple TV",
                        "item_name": movie,
                        "matched_name": movie_data["title"],
                        "price": price_info["price"] if apple_available else 0,
                        "type": price_info["type"],
                        "quality": price_info["quality"],
                        "in_stock": apple_available,
                        "on_sale": False,
                        "source": "tmdb" if apple_available else "estimated",
                        "is_subscription": False
                    })
        except Exception as e:
            logger.warning(f"Apple TV TMDb error: {e}")
    
    # Fallback
    if not results and movies:
        for movie in movies:
            results.append({
                "vendor": "Apple TV",
                "item_name": movie,
                "matched_name": movie,
                "price": price_info["price"],
                "type": price_info["type"],
                "quality": price_info["quality"],
                "in_stock": True,
                "on_sale": False,
                "source": "fallback",
                "is_subscription": False
            })
    return {"vendor_results": results}

def takelessons_node(state: AppState) -> dict:
    logger.info("Node: takelessons_music")
    instruments = (state.get("form_values") or {}).get("instruments", [])
    skill_level = (state.get("form_values") or {}).get("skill_level", "Beginner").lower()
    results = []
    
    for instrument in instruments:
        price_data = MUSIC_LESSON_PRICES["TakeLessons"].get(instrument, {})
        price = price_data.get(skill_level, 50)  # default to $50 if not found
        
        results.append({
            "vendor": "TakeLessons",
            "item_name": instrument,
            "matched_name": f"{instrument} - {skill_level.capitalize()} Level",
            "price": price,
            "type": "per lesson (60 min)",
            "format": "Online & In-Person",
            "in_stock": True,
            "on_sale": False,
            "source": "takelessons"
        })
    
    logger.info(f"  TakeLessons: {len(results)} instruments")
    return {"vendor_results": results}

def music_arts_node(state: AppState) -> dict:
    logger.info("Node: music_arts")
    instruments = (state.get("form_values") or {}).get("instruments", [])
    skill_level = (state.get("form_values") or {}).get("skill_level", "Beginner").lower()
    results = []
    
    for instrument in instruments:
        price_data = MUSIC_LESSON_PRICES["Music & Arts"].get(instrument, {})
        price = price_data.get(skill_level, 55)  # default to $55 if not found
        
        results.append({
            "vendor": "Music & Arts",
            "item_name": instrument,
            "matched_name": f"{instrument} Lessons - {skill_level.capitalize()}",
            "price": price,
            "type": "per lesson (60 min)",
            "format": "In-Store",
            "in_stock": True,
            "on_sale": False,
            "source": "music_arts"
        })
    
    logger.info(f"  Music & Arts: {len(results)} instruments")
    return {"vendor_results": results}

def local_instructors_node(state: AppState) -> dict:
    logger.info("Node: local_instructors")
    instruments = (state.get("form_values") or {}).get("instruments", [])
    skill_level = (state.get("form_values") or {}).get("skill_level", "Beginner").lower()
    results = []
    
    for instrument in instruments:
        price_data = MUSIC_LESSON_PRICES["Local Instructors"].get(instrument, {})
        price = price_data.get(skill_level, 40)  # default to $40 if not found
        
        results.append({
            "vendor": "Local Instructors",
            "item_name": instrument,
            "matched_name": f"{instrument} Private Lessons - {skill_level.capitalize()}",
            "price": price,
            "type": "per lesson (60 min)",
            "format": "In-Person",
            "in_stock": True,
            "on_sale": False,
            "source": "local"
        })
    
    logger.info(f"  Local Instructors: {len(results)} instruments")
    return {"vendor_results": results}

def aggregate_node(state: AppState) -> dict:
    logger.info("Node: aggregate_prices")
    domain = state.get("domain", "")
    
    # Handle movie domain differently
    if domain in {"movies", "streaming", "entertainment"}:
        logger.info("Aggregating streaming platform prices")
        streaming_vendors = ["Netflix", "Prime Video", "Apple TV"]
        items_map: Dict[str, Dict] = {}
        
        # Group results by movie/show
        for r in state.get("vendor_results", []):
            item = r["item_name"]
            if item not in items_map:
                items_map[item] = {}
            items_map[item][r["vendor"]] = r
        
        # Calculate totals for each platform
        # Netflix = subscription (flat fee if ANY movie available)
        # Prime/Apple = per-movie rental
        vendor_totals = {}
        for vendor in streaming_vendors:
            total = 0.0
            is_subscription = False
            available_count = 0
            
            for item_vendors in items_map.values():
                if vendor in item_vendors:
                    result = item_vendors[vendor]
                    price = result.get("price", 0)
                    in_stock = result.get("in_stock", False)
                    is_subscription = result.get("is_subscription", False)
                    
                    if in_stock and price:
                        available_count += 1
                        if not is_subscription:
                            # Rental model: add each movie price
                            total += price
            
            # For subscription models, charge once if ANY content available
            if is_subscription and available_count > 0:
                # Get the subscription price from first available item
                for item_vendors in items_map.values():
                    if vendor in item_vendors and item_vendors[vendor].get("in_stock"):
                        total = item_vendors[vendor].get("price", 0)
                        break
            
            vendor_totals[vendor] = round(total, 2)
        
        # Find the cheapest platform
        if vendor_totals:
            winner = min(vendor_totals, key=vendor_totals.get)
            winner_total = vendor_totals[winner]
            second_best = sorted(vendor_totals.values())[1] if len(vendor_totals) > 1 else winner_total
            savings = round(second_best - winner_total, 2)
        else:
            winner = streaming_vendors[0]
            savings = 0
        
        # Build per-item breakdown
        per_item = []
        for item, vendors_data in items_map.items():
            item_prices = {}
            for vendor in streaming_vendors:
                if vendor in vendors_data:
                    item_prices[vendor] = {
                        "price": vendors_data[vendor].get("price"),
                        "matched_name": vendors_data[vendor].get("matched_name", item),
                        "in_stock": vendors_data[vendor].get("in_stock", False),
                        "on_sale": vendors_data[vendor].get("on_sale", False),
                    }
            per_item.append({"item": item, "prices": item_prices})
        
        return {
            "comparison": {
                "vendor_totals": vendor_totals,
                "winner": winner,
                "savings": savings,
                "per_item": per_item,
                "missing_items": {},
                "item_count": len(items_map)
            },
            "flow_stage": "comparing"
        }
    
    # Handle music domain
    if domain in {"music", "lessons"}:
        logger.info("Aggregating music lesson prices")
        music_vendors = ["TakeLessons", "Music & Arts", "Local Instructors"]
        items_map: Dict[str, Dict] = {}
        
        # Group results by instrument
        for r in state.get("vendor_results", []):
            item = r["item_name"]
            if item not in items_map:
                items_map[item] = {}
            items_map[item][r["vendor"]] = r
        
        # Calculate totals for each provider (sum of all lesson prices)
        vendor_totals = {}
        for vendor in music_vendors:
            total = 0.0
            for item_vendors in items_map.values():
                if vendor in item_vendors:
                    price = item_vendors[vendor].get("price", 0)
                    if price:
                        total += price
            vendor_totals[vendor] = round(total, 2)
        
        # Find the cheapest provider
        if vendor_totals:
            winner = min(vendor_totals, key=vendor_totals.get)
            winner_total = vendor_totals[winner]
            second_best = sorted(vendor_totals.values())[1] if len(vendor_totals) > 1 else winner_total
            savings = round(second_best - winner_total, 2)
        else:
            winner = music_vendors[0]
            savings = 0
        
        # Build per-item breakdown
        per_item = []
        for item, vendors_data in items_map.items():
            item_prices = {}
            for vendor in music_vendors:
                if vendor in vendors_data:
                    item_prices[vendor] = {
                        "price": vendors_data[vendor].get("price"),
                        "matched_name": vendors_data[vendor].get("matched_name", item),
                        "format": vendors_data[vendor].get("format", ""),
                        "in_stock": vendors_data[vendor].get("in_stock", False),
                        "on_sale": vendors_data[vendor].get("on_sale", False),
                    }
            per_item.append({"item": item, "prices": item_prices})
        
        return {
            "comparison": {
                "vendor_totals": vendor_totals,
                "winner": winner,
                "savings": savings,
                "per_item": per_item,
                "missing_items": {},
                "item_count": len(items_map)
            },
            "flow_stage": "comparing"
        }
    
    # Grocery domain aggregation
    vendors     = ["Kroger", "Walmart", "Whole Foods"]
    items_map: Dict[str, Dict] = {}
    for r in state.get("vendor_results", []):
        item = r["item_name"]
        if item not in items_map:
            items_map[item] = {}
        items_map[item][r["vendor"]] = r
    
    # Handle empty items
    if not items_map:
        logger.warning("No items to aggregate")
        return {
            "comparison": {
                "vendor_totals": {v: 0.0 for v in vendors},
                "vendor_counts": {v: 0 for v in vendors},
                "winner": vendors[0],
                "savings": 0,
                "per_item": [],
                "missing_items": {},
                "ranked": [],
                "item_count": 0
            },
            "flow_stage": "comparing",
            "chat_response": "No items were selected for comparison. Please add items to your list."
        }
    
    totals  = {v: 0.0 for v in vendors}
    counts  = {v: 0   for v in vendors}
    missing = {v: []  for v in vendors}
    rows    = []
    for item, vdata in items_map.items():
        row = {"item": item, "prices": {}}
        for v in vendors:
            d = vdata.get(v, {})
            p = d.get("price")
            row["prices"][v] = {"price": p, "matched_name": d.get("matched_name", item),
                                "in_stock": d.get("in_stock", False), "on_sale": d.get("on_sale", False)}
            if p is not None:
                totals[v] += p; counts[v] += 1
            else:
                missing[v].append(item)
        rows.append(row)
    n      = len(items_map)
    ranked = sorted([(v, t) for v, t in totals.items() if counts[v] > n * 0.5], key=lambda x: x[1])
    if not ranked:
        return {
            "comparison": {
                "vendor_totals": {v: round(t, 2) for v, t in totals.items()},
                "vendor_counts": counts,
                "winner": vendors[0],
                "savings": 0,
                "per_item": rows,
                "missing_items": {v: i for v, i in missing.items() if i},
                "ranked": [],
                "item_count": n
            },
            "flow_stage": "comparing",
            "error": "Not enough price data for comparison"
        }
    winner  = ranked[0][0]
    savings = round(ranked[1][1] - ranked[0][1], 2) if len(ranked) > 1 else 0
    logger.info(f"  Winner: {winner} saves ${savings:.2f}")
    return {
        "comparison": {
            "vendor_totals": {v: round(t, 2) for v, t in totals.items()},
            "vendor_counts": counts,
            "winner":        winner,
            "savings":       savings,
            "per_item":      rows,
            "missing_items": {v: i for v, i in missing.items() if i},
            "ranked":        ranked,
            "item_count":    n
        },
        "flow_stage": "comparing"
    }

def analyst_node(state: AppState) -> dict:
    logger.info("Node: ai_analyst")
    c = state.get("comparison")
    domain = state.get("domain", "")
    
    if not c:
        logger.warning("No comparison data found in state")
        return {
            "chat_response": "Price comparison completed!",
            "flow_stage": "confirmed",
            "chat_history": state["chat_history"] + [{"role": "ai", "content": "Price comparison completed!"}]
        }
    
    # Select vendors based on domain
    if domain in {"movies", "streaming", "entertainment"}:
        vendors = ["Netflix", "Prime Video", "Apple TV"]
        context_type = "streaming platform"
    else:
        vendors = ["Kroger", "Walmart", "Whole Foods"]
        context_type = "store"
    
    totals  = c.get("vendor_totals", {})
    winner  = c.get("winner", "")
    savings = c.get("savings", 0)
    rows    = c.get("per_item", [])
    summary = "\n".join(
        f"{r['item']}: " + ", ".join(
            f"{v} ${r['prices'][v]['price']:.2f}"
            for v in vendors if v in r.get("prices", {}) and r["prices"][v].get("price") is not None
        ) for r in rows[:8]
    )
    prompt = (
        f"Totals: {', '.join(f'{v} ${t:.2f}' for v,t in sorted(totals.items(), key=lambda x:x[1]))}\n"
        f"Winner: {winner} saves ${savings:.2f}\nItems:\n{summary}"
    )
    response = llm_fast.invoke([
        SystemMessage(content=f"Give a 2-sentence friendly recommendation for {context_type}s. Name the winner, the savings, and one notable deal. Be specific with dollar amounts."),
        HumanMessage(content=prompt)
    ])
    return {
        "chat_response": response.content,
        "flow_stage":    "confirmed",
        "chat_history":  state["chat_history"] + [{"role": "ai", "content": response.content}]
    }

def confirm_node(state: AppState) -> dict:
    logger.info("Node: confirm")
    domain   = state.get("domain", "")
    values   = state.get("form_values", {})
    response = llm_fast.invoke([
        SystemMessage(content="Confirm form submission in 1-2 warm sentences. Summarize what was submitted."),
        HumanMessage(content=f"Domain: {domain}\nValues: {json.dumps(values)}")
    ])
    return {
        "chat_response": response.content,
        "flow_stage":    "confirmed",
        "chat_history":  state["chat_history"] + [{"role": "ai", "content": response.content}]
    }

# ── Routing ────────────────────────────────────────────────────────────────────
def route_after_intent(state: AppState) -> str:
    intent     = state.get("intent")
    confidence = state.get("confidence", 0)
    has_form   = state.get("form_schema") is not None
    flow_stage = state.get("flow_stage")
    
    # Handle greeting - end the graph after returning greeting response
    if flow_stage == "greeting":
        return "end"
    
    if confidence < CONFIDENCE_THRESHOLD or intent == "clarify":
        return "clarify"
    if intent == "submit" and has_form:
        return "validate"
    return "route_domain"

def route_after_domain(state: AppState) -> str:
    """Route after domain classification - skip schema generation if domain is unsupported"""
    form_schema = state.get("form_schema")
    # If route_domain didn't create a form schema, domain is unsupported
    if form_schema is None or state.get("flow_stage") == "idle":
        return "end"
    return "gen_schema"

def route_after_validation(state: AppState) -> str:
    is_valid = state.get("is_valid", False)
    domain   = state.get("domain", "")
    if not is_valid:
        return "clarify"
    if domain in PRICE_COMPARISON_DOMAINS:
        return "fan_out"
    return "confirm"

def fan_out_to_vendors(state: AppState):
    domain = state.get("domain", "")
    if domain in {"movies", "streaming", "entertainment"}:
        return [
            Send("netflix",     state),
            Send("prime_video", state),
            Send("apple_tv",    state),
        ]
    if domain in {"music", "lessons"}:
        return [
            Send("takelessons",      state),
            Send("music_arts",       state),
            Send("local_instructors", state),
        ]
    # Default to grocery vendors
    return [
        Send("kroger",     state),
        Send("walmart",    state),
        Send("wholefoods", state),
    ]

# ── Build graph ────────────────────────────────────────────────────────────────
def _build_graph() -> StateGraph:
    builder = StateGraph(AppState)
    builder.add_node("classify",     classify_intent_node)
    builder.add_node("route_domain", route_domain_node)
    builder.add_node("gen_schema",   generate_schema_node)
    builder.add_node("clarify",      clarify_node)
    builder.add_node("validate",     validate_form_node)
    builder.add_node("fan_out",      lambda s: {"flow_stage": "comparing"})
    # Grocery vendors
    builder.add_node("kroger",       kroger_node)
    builder.add_node("walmart",      walmart_node)
    builder.add_node("wholefoods",   wholefoods_node)
    # Streaming platforms
    builder.add_node("netflix",      netflix_node)
    builder.add_node("prime_video",  prime_video_node)
    builder.add_node("apple_tv",     apple_tv_node)
    # Music lesson providers
    builder.add_node("takelessons",      takelessons_node)
    builder.add_node("music_arts",       music_arts_node)
    builder.add_node("local_instructors", local_instructors_node)
    # Aggregation
    builder.add_node("aggregate",    aggregate_node)
    builder.add_node("analyst",      analyst_node)
    builder.add_node("confirm",      confirm_node)

    builder.set_entry_point("classify")
    builder.add_conditional_edges("classify", route_after_intent, {
        "clarify":      "clarify",
        "route_domain": "route_domain",
        "validate":     "validate",
        "end":          END,
    })
    builder.add_conditional_edges("route_domain", route_after_domain, {
        "gen_schema": "gen_schema",
        "end":        END,
    })
    builder.add_edge("gen_schema",   END)
    builder.add_edge("clarify",      END)
    builder.add_conditional_edges("validate", route_after_validation, {
        "clarify": "clarify",
        "fan_out": "fan_out",
        "confirm": "confirm",
    })
    builder.add_conditional_edges("fan_out", fan_out_to_vendors)
    # Grocery vendor edges
    builder.add_edge("kroger",     "aggregate")
    builder.add_edge("walmart",    "aggregate")
    builder.add_edge("wholefoods", "aggregate")
    # Streaming platform edges
    builder.add_edge("netflix",      "aggregate")
    builder.add_edge("prime_video",  "aggregate")
    builder.add_edge("apple_tv",     "aggregate")
    # Music lesson provider edges
    builder.add_edge("takelessons",      "aggregate")
    builder.add_edge("music_arts",       "aggregate")
    builder.add_edge("local_instructors", "aggregate")
    # Continue pipeline
    builder.add_edge("aggregate",  "analyst")
    builder.add_edge("analyst",    END)
    builder.add_edge("confirm",    END)
    return builder.compile()

graph = _build_graph()
logger.info("Unified LangGraph compiled successfully")
