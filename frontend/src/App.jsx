/**
 * App.jsx — Root component. Splits screen into ChatPanel + FormPanel.
 */

import { useApp }    from './hooks/useApp'
import ChatPanel     from './components/ChatPanel'
import FormPanel     from './components/FormPanel'

export default function App() {
  const app = useApp()

  return (
    <div className="h-screen flex flex-col bg-slate-950 font-sans overflow-hidden">

      {/* Top bar */}
      <header className="flex-shrink-0 h-10 bg-slate-900 border-b border-slate-800
                         flex items-center justify-between px-4">
        <div className="flex items-center gap-3">
          <div className="flex gap-1.5">
            <div className="w-3 h-3 rounded-full bg-red-500/70"  />
            <div className="w-3 h-3 rounded-full bg-amber-500/70"/>
            <div className="w-3 h-3 rounded-full bg-green-500/70"/>
          </div>
          <span className="text-xs text-slate-500 font-mono">
            smart-shopper
          </span>
        </div>
        <div className="flex items-center gap-3">
          {app.sessionId && (
            <span className="text-xs text-slate-600 font-mono hidden sm:block">
              session: {app.sessionId}
            </span>
          )}
          <button
            onClick={app.resetSession}
            className="text-xs text-slate-500 hover:text-slate-300
                       border border-slate-700 hover:border-slate-500
                       px-2.5 py-1 rounded-md transition-colors duration-150"
          >
            New Chat
          </button>
        </div>
      </header>

      {/* Main split layout */}
      <div className="flex-1 flex overflow-hidden min-h-0">

        {/* Left — Chat panel (40%) */}
        <div className="w-[40%] min-w-[300px] max-w-[480px] flex-shrink-0 flex flex-col overflow-hidden">
          <ChatPanel
            messages={app.messages}
            inputValue={app.inputValue}
            isLoading={app.isLoading}
            flowStage={app.flowStage}
            onSend={app.sendMessage}
            onInputChange={app.setInputValue}
            messagesEndRef={app.messagesEndRef}
          />
        </div>

        {/* Divider */}
        <div className="w-px bg-slate-800 flex-shrink-0" />

        {/* Right — Form panel (60%) */}
        <div className="flex-1 flex flex-col overflow-hidden">
          <FormPanel
            formSchema={app.formSchema}
            formValues={app.formValues}
            schemaVersion={app.schemaVersion}
            validationErrors={app.validationErrors}
            comparison={app.comparison}
            flowStage={app.flowStage}
            isLoading={app.isLoading}
            domain={app.domain}
            onFieldChange={app.updateField}
            onSubmit={app.handleSubmit}
          />
        </div>

      </div>
    </div>
  )
}
