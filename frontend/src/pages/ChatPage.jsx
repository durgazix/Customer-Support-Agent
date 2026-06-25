import { useState, useRef, useEffect } from 'react'
import { Send, Upload, Package, Volume2 } from 'lucide-react'
import ChatBubble, { TypingIndicator } from '../components/ChatBubble'
import LiveLogsPanel from '../components/LiveLogsPanel'
import { chatAPI, customerAPI, uploadAPI } from '../services/api'
import { useWebSocketLogs } from '../hooks/useWebSocketLogs'

function playAudioBase64(b64) {
  if (!b64) return
  const audio = new Audio(`data:audio/mpeg;base64,${b64}`)
  audio.play()
}

export default function ChatPage() {
  const [orderId, setOrderId] = useState('')
  const [orderSet, setOrderSet] = useState(false)
  const [customer, setCustomer] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sessionId, setSessionId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [voiceEnabled, setVoiceEnabled] = useState(false)
  const chatEndRef = useRef(null)
  const fileRef = useRef(null)
  const { logs, addLogs } = useWebSocketLogs()

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const handleSetOrder = async () => {
    if (!orderId.trim()) return
    try {
      const { data } = await customerAPI.get(orderId.trim())
      setCustomer(data)
      setOrderSet(true)
      setSessionId(null)
      setMessages([
        {
          role: 'agent',
          content: `Hi ${data.name}! I'm your refund support agent for order ${data.order_id} (${data.product}). When you're ready, tell me what's wrong and I'll help you step by step.`,
          timestamp: new Date().toISOString(),
        },
      ])
    } catch {
      alert('Order not found. Try ORD1001 - ORD1015')
    }
  }

  const handleSend = async () => {
    if (!input.trim() || loading) return
    const userMsg = input.trim()
    setInput('')
    setMessages((prev) => [...prev, { role: 'user', content: userMsg, timestamp: new Date().toISOString() }])
    setLoading(true)
    try {
      const { data } = await chatAPI.sendMessage(orderId, userMsg, sessionId, voiceEnabled)
      setSessionId(data.session_id)
      setMessages((prev) => [
        ...prev,
        { role: 'agent', content: data.response, timestamp: new Date().toISOString(), decision: data.decision },
      ])
      if (data.reasoning_logs?.length) addLogs(data.reasoning_logs, orderId, data.session_id)
      if (data.audio_base64) playAudioBase64(data.audio_base64)
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: 'agent', content: 'Sorry, something went wrong. Please try again.', timestamp: new Date().toISOString() },
      ])
    } finally {
      setLoading(false)
    }
  }

  const handleUpload = async (e) => {
    const files = Array.from(e.target.files || [])
    if (!files.length) return
    setUploading(true)
    try {
      await uploadAPI.evidence(orderId, files, sessionId)
      const followUp = "I've uploaded the evidence photos."
      setMessages((prev) => [...prev, { role: 'user', content: followUp, timestamp: new Date().toISOString() }])
      setLoading(true)
      const { data } = await chatAPI.sendMessage(orderId, followUp, sessionId, voiceEnabled)
      setSessionId(data.session_id)
      setMessages((prev) => [
        ...prev,
        { role: 'agent', content: data.response, timestamp: new Date().toISOString(), decision: data.decision },
      ])
      if (data.reasoning_logs?.length) addLogs(data.reasoning_logs, orderId, data.session_id)
      if (data.audio_base64) playAudioBase64(data.audio_base64)
    } catch {
      alert('Upload failed')
    } finally {
      setUploading(false)
      setLoading(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  if (!orderSet) {
    return (
      <div className="max-w-lg mx-auto mt-20">
        <div className="glass-card p-8 text-center">
          <Package className="w-12 h-12 text-accent-light mx-auto mb-4" />
          <h2 className="text-xl font-bold mb-2">Enter Your Order ID</h2>
          <p className="text-slate-400 text-sm mb-6">Chat with our AI agent — we'll guide you step by step.</p>
          <div className="flex gap-2">
            <input
              value={orderId}
              onChange={(e) => setOrderId(e.target.value.toUpperCase())}
              placeholder="ORD1001"
              className="input-field flex-1"
              onKeyDown={(e) => e.key === 'Enter' && handleSetOrder()}
            />
            <button onClick={handleSetOrder} className="btn-primary">Continue</button>
          </div>
          <p className="text-xs text-slate-500 mt-4">Demo orders: ORD1001 through ORD1015</p>
        </div>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[calc(100vh-8rem)]">
      <div className="lg:col-span-2 glass-card flex flex-col overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-700/50 flex items-center justify-between">
          <div>
            <h2 className="font-semibold">{customer?.name}</h2>
            <p className="text-xs text-slate-400">{orderId} · {customer?.product}</p>
          </div>
          <button
            onClick={() => setVoiceEnabled((v) => !v)}
            className={`flex items-center gap-1.5 text-xs px-2 py-1 rounded transition-colors ${
              voiceEnabled ? 'bg-accent/20 text-accent-light' : 'bg-slate-700 text-slate-400'
            }`}
            title="Toggle voice replies (TTS)"
          >
            <Volume2 className="w-3.5 h-3.5" />
            Voice {voiceEnabled ? 'On' : 'Off'}
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.map((msg, i) => (
            <ChatBubble key={i} message={msg.content} isAgent={msg.role === 'agent'} timestamp={msg.timestamp} />
          ))}
          {loading && <TypingIndicator />}
          <div ref={chatEndRef} />
        </div>

        <div className="p-4 border-t border-slate-700/50">
          <div className="flex gap-2">
            <input
              ref={fileRef}
              type="file"
              multiple
              accept="image/*,video/*,.pdf"
              className="hidden"
              onChange={handleUpload}
            />
            <button
              onClick={() => fileRef.current?.click()}
              disabled={uploading}
              className="btn-secondary p-2.5"
              title="Upload evidence"
            >
              <Upload className="w-5 h-5" />
            </button>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
              placeholder="Describe your issue — start the conversation when ready..."
              className="input-field flex-1"
              disabled={loading}
            />
            <button onClick={handleSend} disabled={loading || !input.trim()} className="btn-primary p-2.5">
              <Send className="w-5 h-5" />
            </button>
          </div>
        </div>
      </div>

      <LiveLogsPanel logs={logs} />
    </div>
  )
}
