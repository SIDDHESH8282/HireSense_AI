import React, { useState } from 'react'
import { NavLink, Outlet, Link } from 'react-router-dom'
import {
  LayoutDashboard,
  Briefcase,
  UploadCloud,
  Users,
  GitCompareArrows,
  FileSearch,
  MessageSquareText,
  Settings,
  Sun,
  Moon,
  Menu,
  X,
  BrainCircuit,
  ShieldCheck,
} from 'lucide-react'
import { useApp } from '../hooks/AppContext'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/jobs', label: 'Jobs & Matching', icon: Briefcase },
  { to: '/resumes/upload', label: 'Upload Resumes', icon: UploadCloud },
  { to: '/candidates', label: 'Candidates', icon: Users },
  { to: '/compare', label: 'Compare', icon: GitCompareArrows },
  { to: '/analysis', label: 'Resume Analysis', icon: FileSearch },
  { to: '/interviews', label: 'Interview Prep', icon: MessageSquareText },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export function AppLayout() {
  const { darkMode, toggleTheme } = useApp()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center gap-2.5 px-5 border-b border-slate-200 dark:border-slate-800">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600/15 text-blue-500 ring-1 ring-blue-500/30">
            <BrainCircuit className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-slate-900 dark:text-white">HireSense AI</div>
            <div className="text-[11px] text-slate-500 dark:text-slate-400">Resume Intelligence</div>
          </div>
        </Link>
      </div>

      <nav className="flex-1 space-y-1 p-3 overflow-y-auto">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? 'bg-blue-600/15 text-blue-600 dark:text-blue-400 ring-1 ring-blue-500/20'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-navy-800 dark:hover:text-slate-100'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-slate-200 dark:border-slate-800 p-4">
        <div className="rounded-lg bg-slate-100 dark:bg-navy-800/80 p-3 text-xs text-slate-600 dark:text-slate-400">
          <div className="flex items-center gap-1.5 font-medium text-slate-800 dark:text-slate-200 mb-1">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" />
            Decision-Support Only
          </div>
          Human review required. Protected attributes and contact info are excluded from scoring.
        </div>
      </div>
    </div>
  )

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-navy-950">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-navy-900">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile sidebar drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-950/70" onClick={() => setSidebarOpen(false)} />
          <aside className="relative z-50 w-64 bg-white dark:bg-navy-900 border-r border-slate-200 dark:border-slate-800">
            <button
              onClick={() => setSidebarOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1 text-slate-400 hover:text-slate-200"
              aria-label="Close navigation"
            >
              <X className="h-5 w-5" />
            </button>
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 px-4 sm:px-6 backdrop-blur dark:border-slate-800 dark:bg-navy-950/85">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden dark:text-slate-400 dark:hover:bg-navy-800"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-xs font-medium uppercase tracking-wider text-slate-400 dark:text-slate-500 hidden sm:inline">
              Local Recruiter Workspace
            </span>
          </div>

          <div className="flex items-center gap-2">
            <Link to="/jobs/new" className="btn-primary text-xs px-3 py-1.5">
              + New Job
            </Link>
            <button
              onClick={toggleTheme}
              className="rounded-lg border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-navy-800"
              title="Toggle theme"
              aria-label="Toggle theme"
            >
              {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
