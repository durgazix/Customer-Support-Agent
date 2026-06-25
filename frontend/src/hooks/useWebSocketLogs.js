import { useEffect, useState, useCallback } from 'react'

function getWsUrl() {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  if (window.location.port === '5173') {
    return `${protocol}//${window.location.hostname}:8000/ws/logs`
  }
  return `${protocol}//${window.location.host}/ws/logs`
}

export function useWebSocketLogs() {
  const [logs, setLogs] = useState([])

  useEffect(() => {
    let ws
    let reconnectTimer

    const connect = () => {
      ws = new WebSocket(getWsUrl())

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data)
          if (msg.type === 'agent_log') {
            setLogs((prev) => [msg.data, ...prev].slice(0, 100))
          }
        } catch {
          /* ignore */
        }
      }

      ws.onclose = () => {
        reconnectTimer = setTimeout(connect, 3000)
      }
    }

    connect()

    return () => {
      clearTimeout(reconnectTimer)
      ws?.close()
    }
  }, [])

  const addLogs = useCallback((steps, orderId, sessionId) => {
    const entries = steps.map((step, i) => ({
      id: `${sessionId}-${i}`,
      step,
      order_id: orderId,
      session_id: sessionId,
      timestamp: new Date().toISOString(),
    }))
    setLogs((prev) => [...entries.reverse(), ...prev].slice(0, 100))
  }, [])

  return { logs, addLogs, setLogs }
}
