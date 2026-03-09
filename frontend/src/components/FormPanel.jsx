/**
 * FormPanel.jsx — Right panel.
 * Shows empty state → dynamic form → price comparison table.
 */

import DynamicField          from './DynamicField'
import PriceComparisonTable  from './PriceComparisonTable'

// ── Empty state ────────────────────────────────────────────────────────────
function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center h-full text-center px-8 animate-fade-in">
      <div className="w-20 h-20 rounded-2xl bg-amber-50 border-2 border-amber-100
                      flex items-center justify-center mb-5 shadow-sm">
        <span className="text-4xl">🛒</span>
      </div>
      <h2 className="text-lg font-semibold text-gray-700 mb-2">
        Start a conversation
      </h2>
      <p className="text-sm text-gray-400 max-w-xs leading-relaxed">
        Tell the AI what you need in the chat panel. Your form will appear here automatically.
      </p>
      <div className="mt-6 space-y-2 text-left w-full max-w-xs">
        {[
          '"I need to buy groceries this week"',
          '"Register attendees for my event"',
          '"Help me apply for a job"',
        ].map(hint => (
          <div key={hint} className="bg-gray-50 rounded-lg px-3.5 py-2.5 text-xs text-gray-500 border border-gray-100">
            {hint}
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Loading skeleton ───────────────────────────────────────────────────────
function LoadingSkeleton() {
  return (
    <div className="space-y-3 animate-pulse-soft">
      <div className="h-4 bg-gray-200 rounded w-1/3" />
      {[1, 2, 3].map(i => (
        <div key={i} className="rounded-xl border border-gray-100 p-3.5 space-y-2">
          <div className="h-3 bg-gray-200 rounded w-1/4" />
          <div className="h-9 bg-gray-100 rounded-lg" />
        </div>
      ))}
    </div>
  )
}

// ── Comparing overlay ──────────────────────────────────────────────────────
function ComparingOverlay() {
  return (
    <div className="absolute inset-0 bg-white/90 backdrop-blur-sm flex flex-col
                    items-center justify-center z-10 rounded-2xl animate-fade-in">
      <div className="flex gap-2 mb-4">
        {['🟢', '🟡', '🔵'].map((e, i) => (
          <div key={i}
            className="w-10 h-10 rounded-full bg-gray-100 flex items-center justify-center
                       text-xl animate-pulse-soft"
            style={{ animationDelay: `${i * 200}ms` }}>
            {e}
          </div>
        ))}
      </div>
      <p className="text-sm font-semibold text-gray-700">Comparing prices...</p>
      <p className="text-xs text-gray-400 mt-1">Checking Kroger, Walmart & Whole Foods</p>
    </div>
  )
}

// ── Form header ────────────────────────────────────────────────────────────
function FormHeader({ schema, version, domain }) {
  const domainColors = {
    shopping:           'bg-amber-100 text-amber-700',
    event_registration: 'bg-blue-100 text-blue-700',
    job_application:    'bg-purple-100 text-purple-700',
    medical_intake:     'bg-green-100 text-green-700',
  }
  const colorClass = domainColors[domain] || 'bg-gray-100 text-gray-700'

  return (
    <div className="flex items-start justify-between mb-4 animate-fade-in">
      <div>
        <h2 className="text-base font-bold text-gray-800 tracking-tight">
          {schema.title}
        </h2>
        <p className="text-xs text-gray-400 mt-0.5">
          {schema.fields?.length} fields · version {version}
        </p>
      </div>
      <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${colorClass}`}>
        {domain?.replace('_', ' ') || 'form'}
      </span>
    </div>
  )
}

// ── Validation errors banner ───────────────────────────────────────────────
function ValidationBanner({ errors }) {
  if (!errors || errors.length === 0) return null
  return (
    <div className="mb-4 bg-red-50 border border-red-200 rounded-xl p-3.5 animate-slide-up"
         style={{ animationFillMode: 'forwards' }}>
      <p className="text-xs font-semibold text-red-700 mb-1">Please fix the following:</p>
      {errors.map((e, i) => (
        <p key={i} className="text-xs text-red-600">• {e}</p>
      ))}
    </div>
  )
}

// ── Main FormPanel ─────────────────────────────────────────────────────────
export default function FormPanel({
  formSchema, formValues, schemaVersion,
  validationErrors, comparison,
  flowStage, isLoading, domain,
  onFieldChange, onSubmit
}) {
  const showEmpty      = !formSchema && flowStage !== 'loading'
  const showSkeleton   = isLoading && !formSchema
  const showComparing  = flowStage === 'comparing'
  const showComparison = comparison && flowStage === 'confirmed'
  const showForm       = formSchema && !showComparison

  const sortedFields = [...(formSchema?.fields || [])]
    .filter(f => f.visible !== false)
    .sort((a, b) => (a.order || 99) - (b.order || 99))

  // Map validation errors to field IDs
  const fieldErrors = {}
  ;(validationErrors || []).forEach(err => {
    const field = sortedFields.find(f =>
      err.toLowerCase().includes(f.label.toLowerCase()) ||
      err.toLowerCase().includes(f.id.toLowerCase())
    )
    if (field) fieldErrors[field.id] = err
  })

  return (
    <div className="flex flex-col h-full bg-canvas">

      {/* Header bar */}
      <div className="flex-shrink-0 px-6 py-4 bg-white border-b border-gray-100 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-amber-400" />
          <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">
            {showComparison ? 'Price Comparison' : 'Form Builder'}
          </span>
        </div>
        {flowStage !== 'idle' && (
          <div className={`px-2.5 py-1 rounded-full text-xs font-medium
            ${flowStage === 'confirmed' ? 'bg-emerald-100 text-emerald-700' :
              flowStage === 'error'     ? 'bg-red-100 text-red-700' :
              flowStage === 'comparing' ? 'bg-amber-100 text-amber-700' :
              'bg-gray-100 text-gray-500'}`}>
            {flowStage}
          </div>
        )}
      </div>

      {/* Content area */}
      <div className="flex-1 overflow-y-auto scrollbar-form min-h-0 relative">
        <div className="px-6 py-5">

          {/* Empty state */}
          {showEmpty && !showSkeleton && (
            <div className="absolute inset-0 flex">
              <EmptyState />
            </div>
          )}

          {/* Loading skeleton */}
          {showSkeleton && <LoadingSkeleton />}

          {/* Dynamic form */}
          {showForm && (
            <div className="relative">
              {showComparing && <ComparingOverlay />}

              <FormHeader schema={formSchema} version={schemaVersion} domain={domain} />
              <ValidationBanner errors={validationErrors} />

              <div className="space-y-3">
                {sortedFields.map((field, i) => (
                  <DynamicField
                    key={`${field.id}-${schemaVersion}`}  // re-animate on schema update
                    field={field}
                    value={formValues[field.id]}
                    onChange={onFieldChange}
                    index={i}
                    hasError={fieldErrors[field.id]}
                  />
                ))}
              </div>

              {/* Submit button */}
              <div className="mt-5 animate-slide-up opacity-0"
                   style={{ animationDelay: `${sortedFields.length * 60 + 60}ms`, animationFillMode: 'forwards' }}>
                <button
                  onClick={onSubmit}
                  disabled={isLoading}
                  className="w-full py-3.5 rounded-xl bg-slate-900 hover:bg-slate-800
                             text-white font-semibold text-sm shadow-card
                             disabled:opacity-50 disabled:cursor-not-allowed
                             transition-all duration-150 active:scale-[0.99]
                             flex items-center justify-center gap-2"
                >
                  {isLoading
                    ? <><span className="animate-spin">⏳</span> Working...</>
                    : <>{formSchema.submit_label || 'Submit'} →</>
                  }
                </button>
                {domain === 'shopping' && (
                  <p className="text-xs text-gray-400 text-center mt-2">
                    Will compare prices across Kroger, Walmart & Whole Foods
                  </p>
                )}
              </div>
            </div>
          )}

          {/* Price comparison result */}
          {showComparison && (
            <PriceComparisonTable comparison={comparison} domain={domain} />
          )}

        </div>
      </div>
    </div>
  )
}
