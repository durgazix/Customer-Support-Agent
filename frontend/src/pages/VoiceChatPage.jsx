import { useState, useRef, useEffect, useCallback } from 'react'
import { Volume2, Upload, Image as ImageIcon } from 'lucide-react'
import VoiceRecorder from '../components/VoiceRecorder'
import ChatBubble from '../components/ChatBubble'
import LiveLogsPanel from '../components/LiveLogsPanel'
import { voiceAPI, customerAPI, uploadAPI } from '../services/api'
import { useWebSocketLogs } from '../hooks/useWebSocketLogs'

function getRecorderMimeType() {
  const types = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus']
  return types.find((t) => MediaRecorder.isTypeSupported(t)) || ''
}

export default function VoiceChatPage() {
  const [orderId, setOrderId] = useState('')
  const [orderSet, setOrderSet] = useState(false)
  const [customer, setCustomer] = useState(null)
  const [messages, setMessages] = useState([])
  const [sessionId, setSessionId] = useState(null)
  const [isRecording, setIsRecording] = useState(false)
  const [processing, setProcessing] = useState(false)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [initializing, setInitializing] = useState(false)
  const [uploadedFiles, setUploadedFiles] = useState([])
  const mediaRecorderRef = useRef(null)
  const chunksRef = useRef([])
  const audioRef = useRef(null)
  const fileRef = useRef(null)
  const { logs, addLogs } = useWebSocketLogs()

  const playAudio = useCallback((b64) => {
    return new Promise((resolve) => {
      if (!b64) {
        resolve(false)
        return
      }
      if (audioRef.current) {
        audioRef.current.pause()
        audioRef.current = null
      }
      const audio = new Audio(`data:audio/mpeg;base64,${b64}`)
      audioRef.current = audio
      setIsSpeaking(true)
      audio.onended = () => {
        setIsSpeaking(false)
        resolve(true)
      }
      audio.onerror = () => {
        setIsSpeaking(false)
        resolve(false)
      }
      audio.play().catch(() => {
        setIsSpeaking(false)
        resolve(false)
      })
    })
  }, [])

  const appendAgentTurn = (data, userContent, isVoiceInput = true) => {
    setSessionId(data.session_id)
    setMessages((prev) => {
      const next = [...prev]
      if (userContent) {
        next.push({
          role: 'user',
          content: userContent,
          timestamp: new Date().toISOString(),
          isVoice: isVoiceInput,
        })
      }
      next.push({
        role: 'agent',
        content: data.response,
        timestamp: new Date().toISOString(),
        decision: data.decision,
        audioBase64: data.audio_base64,
        isVoice: true,
      })
      return next
    })
    if (data.reasoning_logs?.length) addLogs(data.reasoning_logs, orderId, data.session_id)
  }

  const handleSetOrder = async () => {
    if (!orderId.trim()) return
    setInitializing(true)
    try {
      const { data: cust } = await customerAPI.get(orderId.trim())
      setCustomer(cust)
      setOrderSet(true)
      setSessionId(null)
      setUploadedFiles([])
      setMessages([
        {
          role: 'agent',
          content: `Hi ${cust.name}! I'm your voice refund assistant for order ${cust.order_id} (${cust.product}). Tap the microphone when you're ready and tell me what's going on.`,
          timestamp: new Date().toISOString(),
        },
      ])
    } catch {
      alert('Order not found. Try ORD1001 - ORD1015')
    } finally {
      setInitializing(false)
    }
  }

  const startRecording = async () => {
    if (processing || isSpeaking) return
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mimeType = getRecorderMimeType()
      const options = mimeType ? { mimeType } : undefined
      const recorder = new MediaRecorder(stream, options)
      chunksRef.current = []

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data)
      }

      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop())
        const blob = new Blob(chunksRef.current, { type: mimeType || 'audio/webm' })
        await processVoice(blob)
      }

      mediaRecorderRef.current = recorder
      recorder.start()
      setIsRecording(true)
    } catch {
      alert('Microphone access denied. Please allow microphone access for voice chat.')
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current?.state === 'recording') {
      mediaRecorderRef.current.stop()
    }
    setIsRecording(false)
  }

  const processVoice = async (blob) => {
    setProcessing(true)
    try {
      const { data } = await voiceAPI.sendVoice(orderId, blob, sessionId)
      appendAgentTurn(data, data.transcript || '(voice message)')
      const played = await playAudio(data.audio_base64)
      if (!played && data.response) {
        setMessages((prev) => [
          ...prev,
          {
            role: 'system',
            content: 'Voice reply unavailable — read the agent message above.',
            timestamp: new Date().toISOString(),
          },
        ])
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'agent',
          content: 'Voice processing failed. Please try speaking again.',
          timestamp: new Date().toISOString(),
        },
      ])
    } finally {
      setProcessing(false)
    }
  }

  const handleUpload = async (e) => {
    const files = Array.from(e.target.files || [])
    if (!files.length) return
    setUploading(true)
    try {
      await uploadAPI.evidence(orderId, files, sessionId)
      setUploadedFiles((prev) => [...prev, ...files.map((f) => f.name)])

      const followUp = "I've uploaded the evidence photos for my claim."
      setProcessing(true)
      const { data } = await voiceAPI.speak(orderId, followUp, sessionId)
      appendAgentTurn(data, followUp, false)
      await playAudio(data.audio_base64)
    } catch {
      alert('Evidence upload failed. Please try again.')
    } finally {
      setUploading(false)
      setProcessing(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  const replayAgentAudio = async (b64) => {
    if (b64 && !isSpeaking) await playAudio(b64)
  }

  useEffect(() => {
    return () => {
      if (audioRef.current) audioRef.current.pause()
    }
  }, [])

  if (!orderSet) {
    return (
      <div className="max-w-lg mx-auto mt-20">
        <div className="glass-card p-8 text-center">
          <Volume2 className="w-12 h-12 text-accent-light mx-auto mb-4" />
          <h2 className="text-xl font-bold mb-2">Voice Refund Assistant</h2>
          <p className="text-slate-400 text-sm mb-6">
            Speak with the agent — every reply is spoken back via TTS.
          </p>
          <div className="flex gap-2">
            <input
              value={orderId}
              onChange={(e) => setOrderId(e.target.value.toUpperCase())}
              placeholder="ORD1001"
              className="input-field flex-1"
              onKeyDown={(e) => e.key === 'Enter' && handleSetOrder()}
            />
            <button onClick={handleSetOrder} disabled={initializing} className="btn-primary">
              {initializing ? 'Starting...' : 'Continue'}
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2 space-y-6">
        <div className="glass-card p-8 flex flex-col items-center">
          <p className="text-sm text-slate-400 mb-1">{customer?.name} · {orderId}</p>
          <p className="text-xs text-slate-500 mb-6">Tap the mic when you're ready — you speak first, then the agent replies by voice.</p>

          <VoiceRecorder
            isRecording={isRecording}
            isSpeaking={isSpeaking}
            isProcessing={processing || uploading}
            disabled={initializing}
            onStart={startRecording}
            onStop={stopRecording}
          />

          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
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
              disabled={uploading || processing || isSpeaking}
              className="btn-secondary flex items-center gap-2 text-sm"
            >
              <Upload className="w-4 h-4" />
              {uploading ? 'Uploading...' : 'Upload Evidence'}
            </button>
            {uploadedFiles.length > 0 && (
              <span className="text-xs text-green-400 flex items-center gap-1">
                <ImageIcon className="w-3.5 h-3.5" />
                {uploadedFiles.length} file(s) uploaded
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 mt-3 text-center max-w-sm">
            Upload photos or video of damage — the agent will verify and reply by voice.
          </p>
        </div>

        <div className="glass-card p-4 space-y-4 max-h-96 overflow-y-auto">
          <h3 className="font-semibold text-sm text-slate-300">Voice Conversation</h3>
          {messages.map((msg, i) =>
            msg.role === 'system' ? (
              <p key={i} className="text-xs text-slate-500 text-center italic">{msg.content}</p>
            ) : (
              <div key={i} className="group">
                <ChatBubble
                  message={msg.content}
                  isAgent={msg.role === 'agent'}
                  timestamp={msg.timestamp}
                />
                {msg.role === 'agent' && msg.audioBase64 && (
                  <button
                    onClick={() => replayAgentAudio(msg.audioBase64)}
                    className="ml-11 mt-1 text-xs text-accent-light hover:underline flex items-center gap-1 opacity-70 group-hover:opacity-100"
                  >
                    <Volume2 className="w-3 h-3" /> Replay voice
                  </button>
                )}
              </div>
            ),
          )}
        </div>
      </div>

      <LiveLogsPanel logs={logs} />
    </div>
  )
}
