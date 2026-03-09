/**
 * api.js — All backend calls in one place.
 *
 * USE_MOCK = true  → returns realistic mock data instantly (UI development)
 * USE_MOCK = false → calls the real FastAPI backend at /api/*
 *
 * Switch to false once the backend is running.
 */

const USE_MOCK = false
const API_BASE = '/api'

// ── Mock responses ─────────────────────────────────────────────────────────
const MOCK_FORM = {
  session_id:     'mock-session-001',
  flow_stage:     'building',
  domain:         'shopping',
  schema_version: 1,
  chat_response:  "Here's your grocery form! Select the items you need, enter your zip code, and I'll compare prices across Kroger, Walmart, and Whole Foods to find you the best deal.",
  form_schema: {
    form_id:      'f1a2b3c4',
    domain:       'shopping',
    title:        'Grocery Shopping List',
    version:      1,
    submit_label: 'Compare Prices →',
    chat_message: '',
    fields: [
      {
        id: 'items', label: 'Grocery Items', type: 'multiselect', required: true, order: 1,
        options: ['Whole Milk','Eggs','Bread','Butter','Chicken Breast','Bananas',
                  'Apples','Spinach','Pasta','Rice','Olive Oil','Yogurt','Cheese',
                  'Orange Juice','Tomatoes'],
        help_text: 'Select everything you need'
      },
      { id: 'zip_code',     label: 'Your Zip Code',        type: 'text',   required: true,  order: 2, placeholder: 'e.g. 44136' },
      { id: 'organic_only', label: 'Organic Items Only',   type: 'toggle', required: false, order: 3 },
      { id: 'budget',       label: 'Max Budget ($)',        type: 'number', required: false, order: 4, placeholder: 'e.g. 100' },
      { id: 'notes',        label: 'Special Instructions', type: 'textarea',required: false, order: 5, placeholder: 'Any brands or preferences...' },
    ]
  },
  validation_errors: null,
  is_valid: false,
  comparison: null,
}

const MOCK_COMPARISON = {
  session_id:     'mock-session-001',
  flow_stage:     'confirmed',
  domain:         'shopping',
  schema_version: 1,
  chat_response:  "Kroger is your best bet today at $21.93 — you'll save $1.75 compared to Walmart. The biggest win is on Chicken Breast, which is $1.51 cheaper at Kroger than Walmart.",
  form_schema:    MOCK_FORM.form_schema,
  validation_errors: null,
  is_valid: true,
  comparison: {
    winner:        'Kroger',
    savings:       1.75,
    item_count:    5,
    vendor_totals: { Kroger: 21.93, Walmart: 23.68, 'Whole Foods': 30.94 },
    missing_items: {},
    per_item: [
      {
        item: 'Whole Milk',
        prices: {
          Kroger:       { price: 3.49, matched_name: 'Kroger Whole Milk 1 Gal',          in_stock: true,  on_sale: false },
          Walmart:      { price: 3.78, matched_name: 'Great Value Whole Milk 1 Gal',     in_stock: true,  on_sale: false },
          'Whole Foods':{ price: 4.99, matched_name: 'Organic Valley Whole Milk',         in_stock: true,  on_sale: false },
        }
      },
      {
        item: 'Eggs',
        prices: {
          Kroger:       { price: 4.29, matched_name: 'Kroger Large Eggs 12ct',            in_stock: true,  on_sale: false },
          Walmart:      { price: 3.98, matched_name: 'Great Value Eggs 12ct',             in_stock: true,  on_sale: true  },
          'Whole Foods':{ price: 5.49, matched_name: '365 Organic Eggs 12ct',             in_stock: true,  on_sale: false },
        }
      },
      {
        item: 'Bread',
        prices: {
          Kroger:       { price: 3.99, matched_name: 'Kroger White Bread 20oz',           in_stock: true,  on_sale: false },
          Walmart:      { price: 4.49, matched_name: 'Wonder White Bread 20oz',           in_stock: true,  on_sale: false },
          'Whole Foods':{ price: 5.99, matched_name: 'Acme Sourdough Boule',             in_stock: true,  on_sale: false },
        }
      },
      {
        item: 'Butter',
        prices: {
          Kroger:       { price: 5.29, matched_name: 'Kroger Butter 16oz',                in_stock: true,  on_sale: false },
          Walmart:      { price: 4.97, matched_name: 'Great Value Butter 16oz',           in_stock: true,  on_sale: false },
          'Whole Foods':{ price: 6.99, matched_name: 'Organic Valley Butter 16oz',        in_stock: true,  on_sale: false },
        }
      },
      {
        item: 'Chicken Breast',
        prices: {
          Kroger:       { price: 4.87, matched_name: 'Kroger Chicken Breast 2lb',         in_stock: true,  on_sale: true  },
          Walmart:      { price: 6.46, matched_name: 'Tyson Chicken Breast 2.5lb',        in_stock: true,  on_sale: false },
          'Whole Foods':{ price: 7.48, matched_name: "Mary's Free-Range Chicken 2lb",     in_stock: true,  on_sale: false },
        }
      },
    ]
  }
}

// ── Helpers ────────────────────────────────────────────────────────────────
async function sleep(ms) {
  return new Promise(r => setTimeout(r, ms))
}

async function post(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify(body),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

// ── Public API ─────────────────────────────────────────────────────────────
export async function sendChat(message, sessionId = null, zipCode = null) {
  if (USE_MOCK) {
    await sleep(1200)
    return { ...MOCK_FORM, session_id: sessionId || MOCK_FORM.session_id }
  }
  return post('/chat', { message, session_id: sessionId, zip_code: zipCode })
}

export async function submitForm(sessionId, formValues) {
  if (USE_MOCK) {
    await sleep(2200) // simulate parallel API calls
    return MOCK_COMPARISON
  }
  return post('/submit', { session_id: sessionId, form_values: formValues })
}

export async function getHealth() {
  if (USE_MOCK) return { status: 'ok', kroger_api_configured: false }
  const res = await fetch(`${API_BASE}/health`)
  return res.json()
}
