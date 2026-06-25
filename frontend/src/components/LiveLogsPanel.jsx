import { Activity } from 'lucide-react'

export default function LiveLogsPanel({ logs }) {
  return (
    <div className="glass-card p-4 h-full flex flex-col">
      <div className="flex items-center gap-2 mb-3">
        <Activity className="w-4 h-4 text-green-400" />
        <h3 className="font-semibold text-sm text-slate-200">Agent Reasoning Logs</h3>
        <span className="ml-auto flex items-center gap-1 text-xs text-green-400">
          <span className="w-2 h-2 bg-green-400 rounded-full animate-pulse" />
          Live
        </span>
      </div>
      <div className="flex-1 overflow-y-auto space-y-2 max-h-96">
        {logs.length === 0 ? (
          <p className="text-slate-500 text-sm text-center py-8">Waiting for agent activity...</p>
        ) : (
          logs.map((log, i) => (
            <div
              key={log.id || i}
              className="flex items-start gap-2 text-sm p-2 rounded-lg bg-slate-800/50 border border-slate-700/50"
            >
              <span className="text-accent-light font-mono text-xs mt-0.5">
                {String(i + 1).padStart(2, '0')}
              </span>
              <div className="flex-1 min-w-0">
                <p className="text-slate-200 truncate">{log.step}</p>
                {log.order_id && (
                  <p className="text-xs text-slate-500">{log.order_id}</p>
                )}
              </div>
              {log.timestamp && (
                <span className="text-xs text-slate-500 whitespace-nowrap">
                  {new Date(log.timestamp).toLocaleTimeString()}
                </span>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  )
}
