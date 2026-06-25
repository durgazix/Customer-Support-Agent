import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || '/api'

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config) => {
  const auth = localStorage.getItem('auth')
  if (auth) {
    const { access_token } = JSON.parse(auth)
    if (access_token) {
      config.headers.Authorization = `Bearer ${access_token}`
    }
  }
  return config
})

export const authAPI = {
  login: (email, password) => api.post('/auth/login', { email, password }),
}

export const chatAPI = {
  sendMessage: (orderId, message, sessionId, withTts = false) =>
    api.post('/chat', {
      order_id: orderId,
      message,
      session_id: sessionId,
      with_tts: withTts,
    }),
}

export const voiceAPI = {
  /** STT → agent → TTS (microphone input) */
  sendVoice: (orderId, audioBlob, sessionId) => {
    const form = new FormData()
    form.append('order_id', orderId)
    form.append('audio', audioBlob, 'recording.webm')
    if (sessionId) form.append('session_id', sessionId)
    return api.post('/voice-chat', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  /** Agent → TTS only (greeting, after evidence upload) */
  speak: (orderId, message, sessionId) => {
    const form = new FormData()
    form.append('order_id', orderId)
    form.append('message', message)
    if (sessionId) form.append('session_id', sessionId)
    return api.post('/voice-speak', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

export const refundAPI = {
  create: (orderId, reason, description) =>
    api.post('/refund-request', { order_id: orderId, reason, description }),
  list: (params) => api.get('/refunds', { params }),
}

export const customerAPI = {
  get: (orderId) => api.get(`/customer/${orderId}`),
}

export const uploadAPI = {
  evidence: (orderId, files, sessionId) => {
    const form = new FormData()
    form.append('order_id', orderId)
    if (sessionId) form.append('session_id', sessionId)
    files.forEach((f) => form.append('files', f))
    return api.post('/upload-evidence', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

export const dashboardAPI = {
  stats: () => api.get('/dashboard/stats'),
  logs: (params) => api.get('/logs', { params }),
}

export default api
