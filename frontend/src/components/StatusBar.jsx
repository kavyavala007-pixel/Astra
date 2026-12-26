import { useEffect, useState } from 'react'
import { MenuIcon, RefreshIcon } from './Icons'

const VIEW_META = {
  overview: {
    title: 'Command Center',
    subtitle: 'Unified situational awareness across active sectors',
  },
  incidents: {
    title: 'Incidents',
    subtitle: 'Prioritized incident queue and status control',
  },
  map: {
    title: 'Affected-Sector Map',
    subtitle: 'Interactive tactical overview of zones and corridors',
  },
  resources: {
    title: 'Resource Overview',
    subtitle: 'Depot reserves, active deployments, and bottlenecks',
  },
  alerts: {
    title: 'Alerts & Activity',
    subtitle: 'Critical alert triage and operational timeline',
  },
  status: {
    title: 'System Status',
    subtitle: 'Live FastAPI gateway, SQLite database, and module health',
  },
}

export default function StatusBar({
  activeView,
  onOpenMenu,
  health,
  apiError,
  isRefreshing,
  onRefreshHealth,
  onOpenStatus,
}) {
  const [now, setNow] = useState(() => new Date())

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000)
    return () => clearInterval(id)
  }, [])

  const meta = VIEW_META[activeView] ?? VIEW_META.overview
  const utcClock = now.toISOString().slice(11, 19)
  const apiOk = health?.status === 'ok'

  return (
    <header className="sticky top-0 z-20 border-b border-slate-800/80 bg-[#070e16]/90 backdrop-blur-md">
      <div className="flex h-16 items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        {/* Left: Menu + Page Title */}
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={onOpenMenu}
            className="rounded-lg border border-slate-800 bg-slate-900 p-2 text-slate-300 hover:border-cyan-500/40 hover:text-cyan-200 lg:hidden"
            aria-label="Open navigation"
          >
            <MenuIcon className="h-4 w-4" />
          </button>

          <div className="min-w-0">
            <h1 className="truncate text-base font-semibold tracking-tight text-slate-100 sm:text-lg">
              {meta.title}
            </h1>
            <p className="hidden truncate text-xs text-slate-400 sm:block">
              {meta.subtitle}
            </p>
          </div>
        </div>

        {/* Right: Sample data label + Clock + Live API status */}
        <div className="flex items-center gap-2 sm:gap-3">
          <span
            title="All operational records are fetched live from FastAPI + SQLite."
            className="hidden md:inline-flex items-center gap-1.5 rounded-full bg-cyan-500/10 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-cyan-300 ring-1 ring-cyan-500/30"
          >
            SQLite Live
          </span>

          <div className="hidden sm:flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1 font-mono text-xs text-slate-300">
            <span className="text-slate-500">UTC</span>
            <span>{utcClock}</span>
          </div>

          <button
            type="button"
            onClick={onOpenStatus}
            className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium transition ${
              apiOk
                ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/35 hover:bg-emerald-500/20'
                : apiError
                  ? 'bg-rose-500/15 text-rose-300 ring-1 ring-rose-500/35 hover:bg-rose-500/20'
                  : 'bg-slate-800 text-slate-300 ring-1 ring-slate-700'
            }`}
            title="View live API & database diagnostics"
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                apiOk ? 'bg-emerald-400' : apiError ? 'bg-rose-400' : 'bg-slate-400'
              }`}
            />
            <span className="hidden sm:inline">
              {apiOk ? 'API Connected' : apiError ? 'API Offline' : 'Connecting…'}
            </span>
            <span className="sm:hidden">{apiOk ? 'API' : 'Off'}</span>
          </button>

          <button
            type="button"
            onClick={onRefreshHealth}
            disabled={isRefreshing}
            className="inline-flex items-center justify-center rounded-lg border border-slate-800 bg-slate-900/80 p-2 text-slate-300 transition hover:border-cyan-500/40 hover:text-cyan-200 disabled:opacity-50"
            title="Re-check live backend health"
            aria-label="Refresh API health status"
          >
            <RefreshIcon className={`h-4 w-4 ${isRefreshing ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>
    </header>
  )
}
