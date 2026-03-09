/**
 * useApp.js — Central state and logic hook.
 * Components stay pure and presentational.
 * All API calls, state transitions, and side effects live here.
 */

import { useState, useRef, useCallback, useEffect } from 'react'
import { sendChat, submitForm } from '../lib/api'

export function useApp() {
  // ── Session & flow ─────────────────────────────────────────────────────
  const [sessionId,    setSessionId]    = useState(null)
  const [flowStage,    setFlowStage]    = useState('idle')   // idle | building | loading | comparing | confirmed | error
  const [domain,       setDomain]       = useState(null)

  // ── Chat ───────────────────────────────────────────────────────────────
  const [messages,     setMessages]     = useState([])
  const [inputValue,   setInputValue]   = useState('')
  const [isLoading,    setIsLoading]    = useState(false)

  // ── Form ───────────────────────────────────────────────────────────────
  const [formSchema,   setFormSchema]   = useState(null)
  const [formValues,   setFormValues]   = useState({})
  const [schemaVersion,setSchemaVersion]= useState(0)
  const [validationErrors, setValidationErrors] = useState(null)

  // ── Comparison ─────────────────────────────────────────────────────────
  const [comparison,   setComparison]   = useState(null)

  const messagesEndRef = useRef(null)
  const greetingLoadedRef = useRef(false)

  // ── Helpers ────────────────────────────────────────────────────────────
  const addMessage = useCallback((role, content) => {
    setMessages(prev => [...prev, { role, content, id: Date.now() }])
    // Scroll to bottom after render
    setTimeout(() => messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' }), 50)
  }, [])

  const applyResponse = useCallback((data) => {
    setSessionId(data.session_id)
    setFlowStage(data.flow_stage)
    setDomain(data.domain)

    if (data.chat_response) addMessage('ai', data.chat_response)
    if (data.form_schema)   {
      setFormSchema(data.form_schema)
      setSchemaVersion(data.schema_version || 0)
      // Pre-fill any values the AI extracted
      const prefilled = {}
      ;(data.form_schema.fields || []).forEach(f => {
        if (f.value != null) prefilled[f.id] = f.value
      })
      if (Object.keys(prefilled).length) {
        setFormValues(prev => ({ ...prev, ...prefilled }))
      }
    }
    if (data.comparison)        setComparison(data.comparison)
    if (data.validation_errors) setValidationErrors(data.validation_errors)
    else                        setValidationErrors(null)
  }, [addMessage])

  // ── Actions ────────────────────────────────────────────────────────────
  const sendMessage = useCallback(async (text) => {
    if (!text.trim() || isLoading) return
    const msg = text.trim()
    setInputValue('')
    addMessage('user', msg)
    setIsLoading(true)
    setFlowStage('loading')
    try {
      const data = await sendChat(msg, sessionId)
      applyResponse(data)
    } catch (err) {
      addMessage('ai', `Sorry, something went wrong: ${err.message}`)
      setFlowStage('error')
    } finally {
      setIsLoading(false)
    }
  }, [isLoading, sessionId, addMessage, applyResponse])

  const handleSubmit = useCallback(async () => {
    if (!sessionId || isLoading) return
    setIsLoading(true)
    setFlowStage('comparing')
    addMessage('user', '[ Form submitted — comparing prices... ]')
    try {
      const data = await submitForm(sessionId, formValues)
      applyResponse(data)
    } catch (err) {
      addMessage('ai', `Error comparing prices: ${err.message}`)
      setFlowStage('error')
    } finally {
      setIsLoading(false)
    }
  }, [sessionId, isLoading, formValues, addMessage, applyResponse])

  const updateField = useCallback((fieldId, value) => {
    setFormValues(prev => ({ ...prev, [fieldId]: value }))
  }, [])

  const resetSession = useCallback(() => {
    setSessionId(null)
    setFlowStage('idle')
    setDomain(null)
    setMessages([])
    setInputValue('')
    setFormSchema(null)
    setFormValues({})
    setSchemaVersion(0)
    setValidationErrors(null)
    setComparison(null)
    greetingLoadedRef.current = false
  }, [])

  // ── Initial greeting on mount ──────────────────────────────────────────
  useEffect(() => {
    if (greetingLoadedRef.current) return
    
    greetingLoadedRef.current = true
    
    const loadInitialGreeting = async () => {
      try {
        const data = await sendChat("hello", null)
        applyResponse(data)
      } catch (err) {
        // Fallback to generic message if API fails
        addMessage('ai', "Good afternoon, I am AI powered app, How may I help you?")
      }
    }
    
    loadInitialGreeting()
  }, [])

  return {
    // State
    sessionId, flowStage, domain,
    messages, inputValue, isLoading,
    formSchema, formValues, schemaVersion, validationErrors,
    comparison,
    messagesEndRef,
    // Actions
    sendMessage, handleSubmit, updateField,
    setInputValue, resetSession,
  }
}
