/**
 * PriceComparisonTable.jsx — Price comparison result display.
 * Rows stagger in with animation. Winner column glows amber.
 */

const GROCERY_VENDORS = ['Kroger', 'Walmart', 'Whole Foods']
const STREAMING_VENDORS = ['Netflix', 'Prime Video', 'Apple TV']
const MUSIC_VENDORS = ['TakeLessons', 'Music & Arts', 'Local Instructors']

const VENDOR_CONFIG = {
  // Grocery stores
  'Kroger':      { emoji: '🟢', color: 'text-emerald-700', bg: 'bg-emerald-50' },
  'Walmart':     { emoji: '🟡', color: 'text-blue-700',    bg: 'bg-blue-50'    },
  'Whole Foods': { emoji: '🔵', color: 'text-purple-700',  bg: 'bg-purple-50'  },
  // Streaming platforms
  'Netflix':      { emoji: '🎬', color: 'text-red-700',     bg: 'bg-red-50'     },
  'Prime Video':  { emoji: '📺', color: 'text-blue-700',    bg: 'bg-blue-50'    },
  'Apple TV':     { emoji: '🍎', color: 'text-gray-700',    bg: 'bg-gray-50'    },
  // Music lesson providers
  'TakeLessons':      { emoji: '🎵', color: 'text-purple-700', bg: 'bg-purple-50' },
  'Music & Arts':     { emoji: '🎹', color: 'text-blue-700',   bg: 'bg-blue-50'   },
  'Local Instructors': { emoji: '🎸', color: 'text-orange-700', bg: 'bg-orange-50' },
}

function WinnerBadge({ vendor }) {
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full
                     bg-amber-100 text-amber-800 text-xs font-semibold animate-pop">
      🏆 {vendor}
    </span>
  )
}

function PriceCell({ price, isWinner, onSale }) {
  if (price == null) {
    return <span className="text-gray-300 text-sm font-mono">N/A</span>
  }
  return (
    <span className={`font-mono text-sm font-medium
      ${isWinner ? 'text-amber-600 font-bold' : 'text-gray-600'}`}>
      ${price.toFixed(2)}
      {onSale && <span className="ml-1 text-xs text-red-500">🔖</span>}
    </span>
  )
}

function SavingsBar({ totals, winner, vendors }) {
  const sorted = [...vendors].sort((a, b) => totals[a] - totals[b])
  const min    = totals[winner] || 0
  const max    = Math.max(...Object.values(totals).filter(Boolean))

  return (
    <div className="space-y-2 mt-4">
      {sorted.map(vendor => {
        const total = totals[vendor] || 0
        const pct   = max > 0 ? (total / max) * 100 : 0
        const cfg   = VENDOR_CONFIG[vendor]
        const isWin = vendor === winner
        return (
          <div key={vendor} className="flex items-center gap-3">
            <span className="text-xs text-gray-500 w-24 text-right">{vendor}</span>
            <div className="flex-1 bg-gray-100 rounded-full h-2 overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-700 ease-out
                  ${isWin ? 'bg-amber-400' : 'bg-gray-300'}`}
                style={{ width: `${pct}%` }}
              />
            </div>
            <span className={`font-mono text-sm w-14 ${isWin ? 'text-amber-600 font-bold' : 'text-gray-500'}`}>
              ${total.toFixed(2)}
            </span>
          </div>
        )
      })}
    </div>
  )
}

export default function PriceComparisonTable({ comparison, domain }) {
  if (!comparison) return null

  const { winner, savings, vendor_totals, per_item, missing_items, item_count } = comparison

  // Select vendors based on domain
  let VENDORS, vendorLabel, domainIcon
  
  if (domain === 'movies' || domain === 'streaming' || domain === 'entertainment') {
    VENDORS = STREAMING_VENDORS
    vendorLabel = 'platforms'
    domainIcon = '🎬'
  } else if (domain === 'music' || domain === 'lessons') {
    VENDORS = MUSIC_VENDORS
    vendorLabel = 'providers'
    domainIcon = '🎵'
  } else {
    VENDORS = GROCERY_VENDORS
    vendorLabel = 'stores'
    domainIcon = '💰'
  }
  
  const isStreamingDomain = domain === 'movies' || domain === 'streaming' || domain === 'entertainment'
  const isMusicDomain = domain === 'music' || domain === 'lessons'

  // Find the second-cheapest store for the savings callout
  const sorted  = VENDORS.slice().sort((a, b) => (vendor_totals[a] || 0) - (vendor_totals[b] || 0))
  const second  = sorted[1]

  return (
    <div className="animate-slide-up opacity-0" style={{ animationFillMode: 'forwards' }}>

      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-sm font-bold text-gray-800 uppercase tracking-wide">
            {isStreamingDomain ? 'Streaming Availability' : 'Price Comparison'}
          </h3>
          <p className="text-xs text-gray-400 mt-0.5">{item_count} {item_count === 1 ? 'item' : 'items'} across {VENDORS.length} {vendorLabel}</p>
        </div>
        <WinnerBadge vendor={winner} />
      </div>

      {/* Savings callout */}
      {savings > 0 && (
        <div className="mb-4 bg-amber-50 border border-amber-200 rounded-xl p-3.5 animate-pop"
             style={{ animationDelay: '100ms', animationFillMode: 'forwards' }}>
          <p className="text-sm font-semibold text-amber-800">
            {isMusicDomain ? '🎵' : isStreamingDomain ? '🎬' : '💰'} {winner} {isStreamingDomain || isMusicDomain ? 'is cheaper by' : 'saves you'} <span className="font-mono">${savings.toFixed(2)}</span> vs {second}
          </p>
        </div>
      )}

      {/* Per-item table */}
      <div className="rounded-xl border border-gray-100 overflow-hidden shadow-card mb-4">

        {/* Table header */}
        <div className="grid bg-gray-50 border-b border-gray-100"
             style={{ gridTemplateColumns: '1fr 110px 110px 120px' }}>
          <div className="px-3 py-2 text-xs font-bold text-gray-400 uppercase tracking-wide">Item</div>
          {VENDORS.map(v => (
            <div key={v} className={`px-2 py-2 text-xs font-bold uppercase tracking-wide text-center
              ${v === winner ? 'text-amber-600' : 'text-gray-400'}`}>
              {VENDOR_CONFIG[v].emoji}
              <span className="ml-1 text-[10px] leading-tight">{v.replace(' ', ' ')}</span>
            </div>
          ))}
        </div>

        {/* Item rows — staggered animation */}
        {(per_item || []).map((row, i) => {
          // Find cheapest price for this item
          const prices  = VENDORS.map(v => row.prices?.[v]?.price).filter(p => p != null)
          const minPrice = prices.length ? Math.min(...prices) : null

          return (
            <div
              key={row.item}
              className={`grid border-b border-gray-50 last:border-0 hover:bg-gray-50/50
                transition-colors animate-row-in opacity-0 row-delay-${Math.min(i, 7)}`}
              style={{ gridTemplateColumns: '1fr 110px 110px 120px', animationFillMode: 'forwards' }}
            >
              <div className="px-3 py-2.5 text-sm font-medium text-gray-700 truncate">
                {row.item}
              </div>
              {VENDORS.map(v => {
                const info    = row.prices?.[v] || {}
                const isWin   = info.price != null && info.price === minPrice
                return (
                  <div key={v}
                    className={`px-2 py-2.5 flex items-center justify-center
                      ${isWin ? 'bg-amber-50/60' : ''}`}
                  >
                    <PriceCell price={info.price} isWinner={isWin} onSale={info.on_sale} />
                  </div>
                )
              })}
            </div>
          )
        })}

        {/* Total row */}
        <div
          className="grid bg-gray-50 border-t-2 border-gray-200"
          style={{ gridTemplateColumns: '1fr 110px 110px 120px' }}
        >
          <div className="px-3 py-3 text-xs font-bold text-gray-500 uppercase tracking-wide">
            {isMusicDomain ? 'Total Monthly' : isStreamingDomain ? 'Total Cost' : 'Total Basket'}
          </div>
          {VENDORS.map(v => {
            const total = vendor_totals[v] || 0
            const isWin = v === winner
            return (
              <div key={v}
                className={`px-2 py-3 flex items-center justify-center rounded-sm
                  ${isWin ? 'bg-amber-100' : ''}`}
              >
                <span className={`font-mono text-sm
                  ${isWin ? 'text-amber-700 font-bold' : 'text-gray-500'}`}>
                  ${total.toFixed(2)}
                  {isWin && <span className="ml-1">🏆</span>}
                </span>
              </div>
            )
          })}
        </div>
      </div>

      {/* Visual savings bars */}
      <SavingsBar totals={vendor_totals} winner={winner} vendors={VENDORS} />

      {/* Missing items warning */}
      {Object.entries(missing_items || {}).filter(([,items]) => items.length > 0).map(([vendor, items]) => (
        <div key={vendor} className="mt-3 text-xs text-amber-700 bg-amber-50 rounded-lg px-3 py-2">
          ⚠ {vendor} didn't have: {items.join(', ')}
        </div>
      ))}

      {/* Order buttons */}
      <div className="mt-4 flex flex-col gap-2">
        <button className="w-full py-3 rounded-xl bg-amber-500 hover:bg-amber-400
                           text-slate-900 font-semibold text-sm shadow-md
                           transition-all duration-150 active:scale-[0.99]">
          {isMusicDomain ? '🎵' : isStreamingDomain ? '🎬' : '🛒'} {isMusicDomain ? 'Book with' : isStreamingDomain ? 'Watch on' : 'Order from'} {winner} — Best Price
        </button>
        {sorted.slice(1).map(v => (
          <button key={v}
            className="w-full py-2.5 rounded-xl border border-gray-200 text-gray-500
                       text-sm hover:border-gray-300 hover:text-gray-700
                       transition-all duration-150">
            {isMusicDomain ? 'Book with' : isStreamingDomain ? 'Watch on' : 'Order from'} {v} — ${(vendor_totals[v] || 0).toFixed(2)}
          </button>
        ))}
      </div>

      {/* Sale key */}
      <p className="text-xs text-gray-400 mt-3 text-center">
        🔖 = on sale &nbsp;·&nbsp; 🏆 = best price &nbsp;·&nbsp; <span className="font-mono text-amber-500">Green</span> = cheapest per item
      </p>
    </div>
  )
}
