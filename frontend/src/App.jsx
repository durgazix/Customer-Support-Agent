import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './contexts/AuthContext'
import Layout, { AdminLayout } from './components/Layout'
import LoginPage from './pages/LoginPage'
import ChatPage from './pages/ChatPage'
import VoiceChatPage from './pages/VoiceChatPage'
import AdminDashboard from './pages/AdminDashboard'
import RefundHistoryPage from './pages/RefundHistoryPage'
import CustomerDetailsPage from './pages/CustomerDetailsPage'

function HomeRedirect() {
  const { user, loading } = useAuth()
  if (loading) return null
  if (!user) return <Navigate to="/login" replace />
  return <Navigate to={user.role === 'admin' ? '/admin' : '/chat'} replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<HomeRedirect />} />

      <Route element={<Layout />}>
        <Route path="/chat" element={<ChatPage />} />
        <Route path="/voice" element={<VoiceChatPage />} />
        <Route path="/refunds" element={<RefundHistoryPage />} />
        <Route path="/customer/:orderId" element={<CustomerDetailsPage />} />
      </Route>

      <Route element={<AdminLayout />}>
        <Route path="/admin" element={<AdminDashboard />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
