import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, User, Package, Calendar, CreditCard, Shield } from 'lucide-react'
import { customerAPI, refundAPI } from '../services/api'

export default function CustomerDetailsPage() {
  const { orderId } = useParams()

  const { data: customer, isLoading } = useQuery({
    queryKey: ['customer', orderId],
    queryFn: () => customerAPI.get(orderId).then((r) => r.data),
    enabled: !!orderId,
  })

  const { data: refunds = [] } = useQuery({
    queryKey: ['refund-detail', orderId],
    queryFn: () => refundAPI.list({ search: orderId }).then((r) => r.data),
    enabled: !!orderId,
  })

  const refund = refunds.find((r) => r.order_id === orderId)

  if (isLoading) {
    return <div className="text-center py-20 text-slate-400">Loading customer details...</div>
  }

  if (!customer) {
    return (
      <div className="text-center py-20">
        <p className="text-slate-400 mb-4">Customer not found</p>
        <Link to="/refunds" className="btn-primary">Back to Refunds</Link>
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <Link to="/refunds" className="inline-flex items-center gap-1 text-sm text-slate-400 hover:text-slate-200">
        <ArrowLeft className="w-4 h-4" /> Back
      </Link>

      <div className="glass-card p-6">
        <div className="flex items-start gap-4">
          <div className="w-14 h-14 rounded-xl bg-accent/20 flex items-center justify-center">
            <User className="w-7 h-7 text-accent-light" />
          </div>
          <div>
            <h1 className="text-2xl font-bold">{customer.name}</h1>
            <p className="text-slate-400">{customer.email} · {customer.phone}</p>
            <div className="flex gap-2 mt-2">
              <span className="text-xs bg-accent/20 text-accent-light px-2 py-0.5 rounded">
                {customer.membership}
              </span>
              <span className="text-xs bg-slate-700 text-slate-300 px-2 py-0.5 rounded">
                {customer.customer_id}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <InfoCard icon={Package} label="Product" value={customer.product} />
        <InfoCard icon={CreditCard} label="Price" value={`₹${customer.price?.toLocaleString()}`} />
        <InfoCard icon={Calendar} label="Purchase Date" value={customer.purchase_date} />
        <InfoCard icon={Calendar} label="Delivery Date" value={customer.delivery_date} />
        <InfoCard icon={Shield} label="Order Status" value={customer.status} />
        <InfoCard icon={Package} label="Order ID" value={customer.order_id} />
      </div>

      {customer.refund_request?.requested && (
        <div className="glass-card p-6">
          <h2 className="font-semibold mb-4">Refund Request</h2>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <p className="text-slate-500">Reason</p>
              <p className="text-slate-200">{customer.refund_request.reason}</p>
            </div>
            <div>
              <p className="text-slate-500">Request Date</p>
              <p className="text-slate-200">{customer.refund_request.request_date || 'N/A'}</p>
            </div>
            <div>
              <p className="text-slate-500">Evidence Uploaded</p>
              <p className="text-slate-200">{customer.refund_request.evidence_uploaded ? 'Yes' : 'No'}</p>
            </div>
            {refund?.status && (
              <div>
                <p className="text-slate-500">Decision</p>
                <p className={`capitalize font-medium ${
                  refund.status === 'approved' ? 'text-green-400' :
                  refund.status === 'denied' ? 'text-red-400' : 'text-yellow-400'
                }`}>
                  {refund.status}
                </p>
              </div>
            )}
          </div>

          {refund?.decision_explanation && (
            <div className="mt-4 pt-4 border-t border-slate-700/50">
              <p className="text-slate-500 text-sm mb-1">Agent Explanation</p>
              <p className="text-slate-300 text-sm leading-relaxed">{refund.decision_explanation}</p>
            </div>
          )}

          {refund?.reasoning_logs?.length > 0 && (
            <div className="mt-4 pt-4 border-t border-slate-700/50">
              <p className="text-slate-500 text-sm mb-2">Reasoning Steps</p>
              <ol className="space-y-1">
                {refund.reasoning_logs.map((log, i) => (
                  <li key={i} className="text-sm text-slate-300 flex gap-2">
                    <span className="text-accent-light font-mono text-xs">{i + 1}.</span>
                    {log}
                  </li>
                ))}
              </ol>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function InfoCard({ icon: Icon, label, value }) {
  return (
    <div className="glass-card p-4">
      <div className="flex items-center gap-2 text-slate-500 text-sm mb-1">
        <Icon className="w-4 h-4" />
        {label}
      </div>
      <p className="font-medium text-slate-200">{value}</p>
    </div>
  )
}
