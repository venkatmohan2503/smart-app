/**
 * ChatPanel.jsx — Left sidebar.
 * Dark slate background, message bubbles, typing indicator.
 */

import { useRef, useEffect } from 'react'

const BotIcon = () => (
  <div className="w-7 h-7 rounded-full bg-amber-500 flex items-center justify-center flex-shrink-0 text-slate-900 text-xs font-bold shadow-md">
    AI
  </div>
)

const UserIcon = () => (
  <div className="w-7 h-7 rounded-full bg-slate-600 flex items-center justify-center flex-shrink-0 text-slate-200 text-xs font-medium">
    U
  </div>
)

const TypingDots = () => (
  <div className="flex items-center gap-1 px-1 py-1">
    {[0, 1, 2].map(i => (
      <div
        key={i}
        className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse-soft"
        style={{ animationDelay: `${i * 200}ms` }}
      />
    ))}
  </div>
)

function Message({ msg, index }) {
  const isAI   = msg.role === 'ai'
  const isNote = msg.role === 'note'

  if (isNote) {
    return (
      <div className="flex justify-center py-1 animate-fade-in">
        <span className="text-xs text-slate-500 italic">{msg.content}</span>
      </div>
    )
  }

  return (
    <div
      className={`flex gap-2.5 animate-slide-up opacity-0 ${isAI ? 'items-start' : 'items-start flex-row-reverse'}`}
      style={{ animationDelay: `${Math.min(index * 20, 100)}ms`, animationFillMode: 'forwards' }}
    >
      {isAI ? <BotIcon /> : <UserIcon />}
      <div
        className={`max-w-[78%] rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed
          ${isAI
            ? 'bg-slate-800 text-slate-100 rounded-tl-sm'
            : 'bg-amber-500 text-slate-900 font-medium rounded-tr-sm'
          }`}
      >
        {msg.content}
      </div>
    </div>
  )
}

export default function ChatPanel({
  messages, inputValue, isLoading, flowStage,
  onSend, onInputChange, messagesEndRef
}) {
  const inputRef = useRef(null)

  useEffect(() => {
    if (!isLoading) inputRef.current?.focus()
  }, [isLoading])

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      onSend(inputValue)
    }
  }

  const statusLabel = {
    idle:      null,
    loading:   'Thinking...',
    comparing: 'Comparing prices across stores...',
    error:     'Something went wrong',
  }[flowStage]

  return (
    <div className="flex flex-col h-full bg-slate-950 border-r border-slate-800">

      {/* Header */}
      <div className="px-5 py-4 border-b border-slate-800 flex-shrink-0">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-amber-500 flex items-center justify-center">
            <span className="text-slate-900 text-base">🛒</span>
          </div>
          <div>
            <h1 className="text-sm font-semibold text-slate-100 tracking-tight">Smart Shopper</h1>
            <p className="text-xs text-slate-500">AI-powered price comparison</p>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto scrollbar-chat px-4 py-4 space-y-3 min-h-0">
        {messages.map((msg, i) => (
          <Message key={msg.id || i} msg={msg} index={i} />
        ))}

        {/* Typing indicator */}
        {isLoading && (
          <div className="flex items-start gap-2.5 animate-fade-in">
            <BotIcon />
            <div className="bg-slate-800 rounded-2xl rounded-tl-sm px-3.5 py-2.5">
              <TypingDots />
            </div>
          </div>
        )}

        {/* Status bar */}
        {statusLabel && !isLoading && (
          <div className="flex justify-center animate-fade-in">
            <span className="text-xs text-slate-500 bg-slate-900 px-3 py-1 rounded-full border border-slate-800">
              {statusLabel}
            </span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="flex-shrink-0 p-4 border-t border-slate-800">
        <div className="flex gap-2 items-end">
          <div className="flex-1 bg-slate-900 border border-slate-700 rounded-xl overflow-hidden
                          focus-within:border-amber-500 focus-within:ring-1 focus-within:ring-amber-500/30
                          transition-all duration-200">
            <textarea
              ref={inputRef}
              rows={1}
              value={inputValue}
              onChange={e => onInputChange(e.target.value)}
              onKeyDown={handleKey}
              disabled={isLoading}
              placeholder="Tell me what you need..."
              className="w-full bg-transparent text-slate-100 text-sm px-3.5 py-3
                         placeholder:text-slate-600 resize-none outline-none
                         disabled:opacity-50 disabled:cursor-not-allowed
                         max-h-32 leading-relaxed"
              style={{ height: 'auto', minHeight: '44px' }}
              onInput={e => {
                e.target.style.height = 'auto'
                e.target.style.height = Math.min(e.target.scrollHeight, 128) + 'px'
              }}
            />
          </div>
          <button
            onClick={() => onSend(inputValue)}
            disabled={isLoading || !inputValue.trim()}
            className="w-10 h-10 rounded-xl bg-amber-500 hover:bg-amber-400
                       disabled:opacity-40 disabled:cursor-not-allowed
                       flex items-center justify-center flex-shrink-0
                       transition-all duration-150 active:scale-95 shadow-md"
          >
            <svg className="w-4 h-4 text-slate-900" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
            </svg>
          </button>
        </div>
        <p className="text-xs text-slate-600 mt-2 text-center">
          Press Enter to send · Shift+Enter for new line
        </p>
      </div>
    </div>
  )
}
