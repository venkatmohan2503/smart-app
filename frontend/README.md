# Smart Grocery Shopper — React Frontend (Phase 3)

Vite + React + Tailwind CSS. Split-panel UI: chat on the left, dynamic form + price comparison on the right.

## Quickstart

```bash
# Install
npm install

# Run in mock mode (no backend needed)
npm run dev
```

Open **http://localhost:5173**

## Mock vs Real Backend

`src/lib/api.js` has a toggle at the top:

```js
const USE_MOCK = true   // ← instant mock data, no backend needed
const USE_MOCK = false  // ← calls FastAPI at localhost:8000
```

Start with `USE_MOCK = true` to develop the UI. Switch to `false` once the backend is running.

When `USE_MOCK = false`, Vite proxies `/api/*` to `http://localhost:8000` automatically (configured in `vite.config.js`).

## Project Structure

```
src/
├── components/
│   ├── ChatPanel.jsx           ← Left sidebar: messages + input
│   ├── FormPanel.jsx           ← Right panel: empty state / form / comparison
│   ├── DynamicField.jsx        ← Renders any field type from JSON schema
│   └── PriceComparisonTable.jsx← Animated price comparison result
├── hooks/
│   └── useApp.js               ← All state and API calls
├── lib/
│   └── api.js                  ← Backend client + mock data
├── App.jsx                     ← Root layout
├── main.jsx                    ← Entry point
└── index.css                   ← Tailwind + custom animations
```

## Supported Field Types

| Type          | Renders as                        |
|---------------|-----------------------------------|
| `text`        | Text input                        |
| `email`       | Email input with validation       |
| `number`      | Number input                      |
| `textarea`    | Multi-line text                   |
| `date`        | Date picker                       |
| `select`      | Dropdown                          |
| `multiselect` | Pill toggle buttons               |
| `toggle`      | On/Off switch                     |
| `file`        | File upload button                |

## Connecting to the Backend

1. Start the FastAPI backend: `uvicorn app.main:app --reload --port 8000`
2. Set `USE_MOCK = false` in `src/lib/api.js`
3. Restart Vite: `npm run dev`

The Vite dev server automatically proxies `/api/*` to `localhost:8000` so there are no CORS issues during development.
