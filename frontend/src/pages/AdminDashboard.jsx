import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Search, Filter } from 'lucide-react'
import StatCard from '../components/StatCard'
import LiveLogsPanel from '../components/LiveLogsPanel'
import { dashboardAPI, refundAPI } from '../services/api'
import { useWebSocketLogs } from '../hooks/useWebSocketLogs'
import { Link } from 'react-router-dom'

export default function AdminDashboard() {
  const [statusFilter, setStatusFilter] = useState('')
  const [search, setSearch] = useState('')
  const { logs } = useWebSocketLogs()

  const { data: stats } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: () => dashboardAPI.stats().then((r) => r.data),
    refetchInterval: 10000,
  })

  const { data: refunds = [] } = useQuery({
    queryKey: ['refunds', statusFilter, search],
    queryFn: () => refundAPI.list({ status: statusFilter || undefined, search: search || undefined }).then((r) => r.data),
    refetchInterval: 10000,
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Admin Dashboard</h1>
        <p className="text-slate-400 text-sm">Monitor refund requests and agent activity in real time</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatCard title="Total Requests" value={stats?.total_requests ?? 0} type="total" />
        <StatCard title="Approved" value={stats?.approved ?? 0} type="approved" />
        <StatCard title="Denied" value={stats?.denied ?? 0} type="denied" />
        <StatCard title="Pending" value={stats?.pending ?? 0} type="pending" />
        <StatCard title="Approval Rate" value={stats?.approval_rate ?? 0} type="rate" suffix="%" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 glass-card overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-700/50 flex flex-wrap gap-3 items-center">
            <h3 className="font-semibold flex-1">Recent Refund Requests</h3>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search..."
                className="input-field pl-9 py-1.5 text-sm w-40"
              />
            </div>
            <div className="relative">
              <Filter className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="input-field pl-9 py-1.5 text-sm appearance-none pr-8"
              >
                <option value="">All Status</option>
                <option value="approved">Approved</option>
                <option value="denied">Denied</option>
                <option value="pending">Pending</option>
              </select>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-slate-400 border-b border-slate-700/50">
                  <th className="text-left px-4 py-3 font-medium">Order</th>
                  <th className="text-left px-4 py-3 font-medium">Customer</th>
                  <th className="text-left px-4 py-3 font-medium">Reason</th>
                  <th className="text-left px-4 py-3 font-medium">Status</th>
                  <th className="text-left px-4 py-3 font-medium">Date</th>
                </tr>
              </thead>
              <tbody>
                {refunds.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="text-center py-8 text-slate-500">
                      No refund requests yet. Process a chat to generate decisions.
                    </td>
                  </tr>
                ) : (
                  refunds.slice(0, 10).map((r) => (
                    <tr key={r.id || r.order_id} className="border-b border-slate-800/50 hover:bg-slate-800/30">
                      <td className="px-4 py-3">
                        <Link to={`/customer/${r.order_id}`} className="text-accent-light hover:underline">
                          {r.order_id}
                        </Link>
                      </td>
                      <td className="px-4 py-3">{r.customer_name}</td>
                      <td className="px-4 py-3 text-slate-400">{r.reason}</td>
                      <td className="px-4 py-3">
                        <StatusBadge status={r.status} />
                      </td>
                      <td className="px-4 py-3 text-slate-500">
                        {r.created_at ? new Date(r.created_at).toLocaleDateString() : '-'}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        <LiveLogsPanel logs={logs} />
      </div>
    </div>
  )
}

function StatusBadge({ status }) {
  const styles = {
    approved: 'bg-green-400/10 text-green-400 border-green-400/20',
    denied: 'bg-red-400/10 text-red-400 border-red-400/20',
    pending: 'bg-yellow-400/10 text-yellow-400 border-yellow-400/20',
  }
  return (
    <span className={`text-xs px-2 py-0.5 rounded border capitalize ${styles[status] || styles.pending}`}>
      {status}
    </span>
  )
}
