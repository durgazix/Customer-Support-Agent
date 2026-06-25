import { TrendingUp, CheckCircle, XCircle, Clock, BarChart3 } from 'lucide-react'

const icons = {
  total: BarChart3,
  approved: CheckCircle,
  denied: XCircle,
  pending: Clock,
  rate: TrendingUp,
}

const colors = {
  total: 'text-blue-400 bg-blue-400/10 border-blue-400/20',
  approved: 'text-green-400 bg-green-400/10 border-green-400/20',
  denied: 'text-red-400 bg-red-400/10 border-red-400/20',
  pending: 'text-yellow-400 bg-yellow-400/10 border-yellow-400/20',
  rate: 'text-purple-400 bg-purple-400/10 border-purple-400/20',
}

export default function StatCard({ title, value, type = 'total', suffix = '' }) {
  const Icon = icons[type] || BarChart3
  const colorClass = colors[type] || colors.total

  return (
    <div className={`glass-card p-5 border ${colorClass.split(' ').slice(1).join(' ')}`}>
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm text-slate-400">{title}</span>
        <div className={`p-2 rounded-lg ${colorClass.split(' ').slice(1).join(' ')}`}>
          <Icon className={`w-5 h-5 ${colorClass.split(' ')[0]}`} />
        </div>
      </div>
      <p className={`text-3xl font-bold ${colorClass.split(' ')[0]}`}>
        {value}{suffix}
      </p>
    </div>
  )
}
