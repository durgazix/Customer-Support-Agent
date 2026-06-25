import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Search, ExternalLink } from 'lucide-react'
import { refundAPI } from '../services/api'

export default function RefundHistoryPage() {
  const [statusFilter, setStatusFilter] = useState('')
  const [search, setSearch] = useState('')

  const { data: refunds = [], isLoading } = useQuery({
    queryKey: ['refunds-history', statusFilter, search],
    queryFn: () => refundAPI.list({ status: statusFilter || undefined, search: search || undefined }).then((r) => r.data),
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Refund History</h1>
        <p className="text-slate-400 text-sm">All refund requests and their outcomes</p>
      </div>

      <div className="glass-card p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by order ID or customer..."
            className="input-field pl-9"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="input-field w-auto"
        >
          <option value="">All Status</option>
          <option value="approved">Approved</option>
          <option value="denied">Denied</option>
          <option value="pending">Pending</option>
        </select>
      </div>

      <div className="grid gap-4">
        {isLoading ? (
          <div className="text-center py-12 text-slate-400">Loading...</div>
        ) : refunds.length === 0 ? (
          <div className="glass-card p-12 text-center text-slate-500">No refund records found</div>
        ) : (
          refunds.map((r) => (
            <div key={r.id || r.order_id} className="glass-card p-5">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-semibold">{r.order_id}</h3>
                    <StatusBadge status={r.status} />
                  </div>
                  <p className="text-sm text-slate-400 mt-1">{r.customer_name} · {r.reason}</p>
                  {r.decision_explanation && (
                    <p className="text-sm text-slate-300 mt-3 leading-relaxed">{r.decision_explanation}</p>
                  )}
                </div>
                <Link
                  to={`/customer/${r.order_id}`}
                  className="btn-secondary text-sm flex items-center gap-1 py-1.5"
                >
                  Details <ExternalLink className="w-3 h-3" />
                </Link>
              </div>

              {r.reasoning_logs?.length > 0 && (
                <div className="mt-4 pt-4 border-t border-slate-700/50">
                  <p className="text-xs text-slate-500 mb-2">Agent Reasoning</p>
                  <div className="flex flex-wrap gap-1.5">
                    {r.reasoning_logs.map((log, i) => (
                      <span key={i} className="text-xs bg-slate-800 px-2 py-1 rounded text-slate-300">
                        {log}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  )
}

function StatusBadge({ status }) {
  const styles = {
    approved: 'bg-green-400/10 text-green-400',
    denied: 'bg-red-400/10 text-red-400',
    pending: 'bg-yellow-400/10 text-yellow-400',
  }
  return (
    <span className={`text-xs px-2 py-0.5 rounded capitalize ${styles[status] || styles.pending}`}>
      {status}
    </span>
  )
}
