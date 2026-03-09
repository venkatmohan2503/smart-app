/**
 * DynamicField.jsx — Renders any field type from the form schema.
 * Animates in with a staggered delay based on its order.
 */

const baseInput = `
  w-full bg-white border border-gray-200 rounded-lg px-3 py-2.5 text-sm text-gray-800
  placeholder:text-gray-400 outline-none
  focus:border-amber-400 focus:ring-2 focus:ring-amber-400/20
  transition-all duration-150
  shadow-form-field
`

const baseLabel = `block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1.5`

function TextField({ field, value, onChange }) {
  return (
    <input
      type="text"
      value={value || ''}
      onChange={e => onChange(field.id, e.target.value)}
      placeholder={field.placeholder || ''}
      required={field.required}
      className={baseInput}
    />
  )
}

function EmailField({ field, value, onChange }) {
  return (
    <input
      type="email"
      value={value || ''}
      onChange={e => onChange(field.id, e.target.value)}
      placeholder={field.placeholder || 'email@example.com'}
      required={field.required}
      className={baseInput}
    />
  )
}

function NumberField({ field, value, onChange }) {
  return (
    <input
      type="number"
      value={value || ''}
      onChange={e => onChange(field.id, e.target.value === '' ? '' : Number(e.target.value))}
      placeholder={field.placeholder || ''}
      required={field.required}
      className={baseInput}
    />
  )
}

function TextareaField({ field, value, onChange }) {
  return (
    <textarea
      rows={3}
      value={value || ''}
      onChange={e => onChange(field.id, e.target.value)}
      placeholder={field.placeholder || ''}
      required={field.required}
      className={`${baseInput} resize-none`}
    />
  )
}

function DateField({ field, value, onChange }) {
  return (
    <input
      type="date"
      value={value || ''}
      onChange={e => onChange(field.id, e.target.value)}
      required={field.required}
      className={baseInput}
    />
  )
}

function SelectField({ field, value, onChange }) {
  return (
    <select
      value={value || ''}
      onChange={e => onChange(field.id, e.target.value)}
      required={field.required}
      className={`${baseInput} cursor-pointer`}
    >
      <option value="">Select...</option>
      {(field.options || []).map(opt => (
        <option key={opt} value={opt}>{opt}</option>
      ))}
    </select>
  )
}

function MultiSelectField({ field, value, onChange }) {
  const selected = Array.isArray(value) ? value : []

  const toggle = (opt) => {
    const next = selected.includes(opt)
      ? selected.filter(s => s !== opt)
      : [...selected, opt]
    onChange(field.id, next)
  }

  return (
    <div className="flex flex-wrap gap-2">
      {(field.options || []).map(opt => {
        const active = selected.includes(opt)
        return (
          <button
            key={opt}
            type="button"
            onClick={() => toggle(opt)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-all duration-150
              ${active
                ? 'bg-amber-500 border-amber-500 text-slate-900 shadow-md'
                : 'bg-white border-gray-200 text-gray-600 hover:border-amber-300 hover:text-amber-700'
              }`}
          >
            {active && <span className="mr-1">✓</span>}
            {opt}
          </button>
        )
      })}
      {selected.length > 0 && (
        <span className="self-center text-xs text-gray-400 ml-1">
          {selected.length} selected
        </span>
      )}
    </div>
  )
}

function ToggleField({ field, value, onChange }) {
  const on = Boolean(value)
  return (
    <div className="flex items-center justify-between">
      <span className="text-sm text-gray-600">{on ? 'On' : 'Off'}</span>
      <button
        type="button"
        onClick={() => onChange(field.id, !on)}
        className={`relative w-11 h-6 rounded-full transition-colors duration-200 focus:outline-none
          ${on ? 'bg-amber-500' : 'bg-gray-200'}`}
      >
        <span
          className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow-sm
            transition-transform duration-200 ${on ? 'translate-x-5' : 'translate-x-0'}`}
        />
      </button>
    </div>
  )
}

function FileField({ field, onChange }) {
  return (
    <label className="flex items-center gap-3 cursor-pointer group">
      <div className={`${baseInput} flex items-center gap-2 cursor-pointer group-hover:border-amber-400`}>
        <svg className="w-4 h-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13" />
        </svg>
        <span className="text-gray-400">Click to upload file</span>
      </div>
      <input type="file" className="hidden" onChange={e => onChange(field.id, e.target.files[0])} />
    </label>
  )
}

// ── Field type map ─────────────────────────────────────────────────────────
const FIELD_COMPONENTS = {
  text:        TextField,
  email:       EmailField,
  number:      NumberField,
  textarea:    TextareaField,
  date:        DateField,
  select:      SelectField,
  multiselect: MultiSelectField,
  toggle:      ToggleField,
  file:        FileField,
}

export default function DynamicField({ field, value, onChange, index = 0, hasError }) {
  if (!field.visible) return null

  const FieldComponent = FIELD_COMPONENTS[field.type] || TextField
  const delayClass     = `field-delay-${Math.min(index, 5)}`

  return (
    <div
      className={`animate-slide-up opacity-0 ${delayClass}`}
      style={{ animationFillMode: 'forwards' }}
    >
      <div className={`
        rounded-xl p-3.5 bg-white border transition-all duration-200
        ${hasError ? 'border-red-300 bg-red-50/30' : 'border-gray-100 hover:border-gray-200'}
        shadow-form-field
      `}>
        {/* Label */}
        <div className="flex items-center justify-between mb-1.5">
          <label className={baseLabel}>
            {field.label}
            {field.required && <span className="text-amber-500 ml-0.5">*</span>}
          </label>
          {field.help_text && (
            <span className="text-xs text-gray-400 italic">{field.help_text}</span>
          )}
        </div>

        {/* Field input */}
        <FieldComponent field={field} value={value} onChange={onChange} />

        {/* Validation error */}
        {hasError && (
          <p className="text-xs text-red-500 mt-1.5 animate-fade-in">⚠ {hasError}</p>
        )}
      </div>
    </div>
  )
}
