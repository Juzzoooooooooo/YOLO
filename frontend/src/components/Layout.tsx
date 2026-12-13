import { Outlet, NavLink, useLocation } from 'react-router-dom'
import {
  LayoutDashboard, BarChart3, FileText, Settings as SettingsIcon,
  TrafficCone, LogOut, User, ChevronRight, Camera,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'

const nav = [
  { name: 'Dashboard',   href: '/',          icon: LayoutDashboard },
  { name: 'Live Cameras',href: '/cameras',   icon: Camera },
  { name: 'Analytics',   href: '/analytics', icon: BarChart3 },
  { name: 'Reports',     href: '/reports',   icon: FileText },
  { name: 'Settings',    href: '/settings',  icon: SettingsIcon },
]

const Layout = () => {
  const { username, logout } = useAuth()
  const location = useLocation()

  const pageTitle = nav.find(n =>
    n.href === '/' ? location.pathname === '/' : location.pathname.startsWith(n.href)
  )?.name ?? 'Dashboard'

  return (
    <div className="flex h-screen bg-[#0a0f1e] text-white overflow-hidden">

      {/* ── Sidebar ── */}
      <aside className="w-64 flex flex-col bg-[#0d1424] border-r border-slate-800/60 shrink-0">

        {/* Logo */}
        <div className="px-5 py-5 border-b border-slate-800/60">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center shrink-0">
              <TrafficCone className="w-5 h-5 text-indigo-400" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-bold text-white leading-tight truncate">Traffic Control</p>
              <p className="text-[11px] text-slate-500 leading-tight truncate">Municipality of Boac</p>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
          <p className="px-3 mb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-600">
            Main Menu
          </p>
          {nav.map(item => {
            const Icon = item.icon
            const isActive = item.href === '/'
              ? location.pathname === '/'
              : location.pathname.startsWith(item.href)
            return (
              <NavLink
                key={item.href}
                to={item.href}
                className={`group flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-indigo-600/15 text-indigo-300 border border-indigo-500/20'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-indigo-400' : 'text-slate-500 group-hover:text-slate-300'}`} />
                {item.name}
                {isActive && <ChevronRight className="w-3 h-3 ml-auto text-indigo-500" />}
              </NavLink>
            )
          })}
        </nav>

        {/* User / logout */}
        <div className="px-3 py-4 border-t border-slate-800/60">
          <div className="flex items-center gap-3 px-3 py-2.5 rounded-xl bg-slate-800/40">
            <div className="w-7 h-7 rounded-lg bg-indigo-600/20 border border-indigo-500/20 flex items-center justify-center shrink-0">
              <User className="w-3.5 h-3.5 text-indigo-400" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-semibold text-white truncate">{username}</p>
              <p className="text-[10px] text-slate-500">Administrator</p>
            </div>
            <button
              onClick={logout}
              title="Sign out"
              className="text-slate-500 hover:text-red-400 transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* ── Main area ── */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">

        {/* Top bar */}
        <header className="h-14 px-6 flex items-center justify-between bg-[#0d1424]/80 border-b border-slate-800/60 backdrop-blur-sm shrink-0">
          <div className="flex items-center gap-2 text-sm text-slate-400">
            <span className="text-slate-600">System</span>
            <ChevronRight className="w-3 h-3 text-slate-700" />
            <span className="text-white font-medium">{pageTitle}</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
            <span className="text-xs text-slate-500">System online · Raspberry Pi 4 · 8-channel controller</span>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default Layout
