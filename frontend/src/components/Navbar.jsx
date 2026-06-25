import { Link, useLocation } from 'react-router-dom'
import { Bot, LayoutDashboard, MessageSquare, Mic, History, LogOut, User } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'

export default function Navbar() {
  const { user, logout, isAdmin } = useAuth()
  const location = useLocation()

  const links = isAdmin
    ? [
        { to: '/admin', label: 'Dashboard', icon: LayoutDashboard },
        { to: '/refunds', label: 'Refunds', icon: History },
      ]
    : [
        { to: '/chat', label: 'Chat', icon: MessageSquare },
        { to: '/voice', label: 'Voice', icon: Mic },
        { to: '/refunds', label: 'History', icon: History },
      ]

  return (
    <nav className="glass-card mx-4 mt-4 px-6 py-3 flex items-center justify-between">
      <div className="flex items-center gap-6">
        <Link to={isAdmin ? '/admin' : '/chat'} className="flex items-center gap-2 text-accent-light font-bold text-lg">
          <Bot className="w-6 h-6" />
          Refund Agent
        </Link>
        <div className="hidden md:flex items-center gap-1">
          {links.map(({ to, label, icon: Icon }) => (
            <Link
              key={to}
              to={to}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition-colors ${
                location.pathname.startsWith(to)
                  ? 'bg-accent/20 text-accent-light'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-700/50'
              }`}
            >
              <Icon className="w-4 h-4" />
              {label}
            </Link>
          ))}
        </div>
      </div>
      <div className="flex items-center gap-4">
        <span className="flex items-center gap-1.5 text-sm text-slate-400">
          <User className="w-4 h-4" />
          {user?.name}
          <span className="text-xs bg-slate-700 px-2 py-0.5 rounded capitalize">{user?.role}</span>
        </span>
        <button onClick={logout} className="text-slate-400 hover:text-red-400 transition-colors" title="Logout">
          <LogOut className="w-5 h-5" />
        </button>
      </div>
    </nav>
  )
}
