import {
  AlertTriangleIcon,
  BellIcon,
  BoxIcon,
  CloseIcon,
  GridIcon,
  MapIcon,
  ServerIcon,
  ShieldPulseIcon,
} from './Icons'

export const NAV_ITEMS = [
  { id: 'overview', label: 'Command Center', icon: GridIcon },
  { id: 'incidents', label: 'Incidents', icon: AlertTriangleIcon },
  { id: 'map', label: 'Sector Map', icon: MapIcon },
  { id: 'resources', label: 'Resources', icon: BoxIcon },
  { id: 'alerts', label: 'Alerts & Activity', icon: BellIcon },
  { id: 'status', label: 'System Status', icon: ServerIcon },
]

export default function Sidebar({
  activeView,
  onSelectView,
  isOpen,
  onClose,
  unacknowledgedCount,
  activeIncidentCount,
  apiConnected,
}) {
  const navContent = (
    <div className="flex h-full flex-col bg-[#081018] border-r border-slate-800/80">
      {/* Brand Header */}
      <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-5">
        <button
          type="button"
          onClick={() => {
            onSelectView('overview')
            onClose()
          }}
          className="flex items-center gap-3 text-left focus:outline-none group"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-emerald-500/20 to-cyan-500/20 ring-1 ring-cyan-400/35 text-cyan-300 group-hover:ring-cyan-300/60 transition">
            <ShieldPulseIcon className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="text-sm font-bold tracking-[0.14em] text-slate-100">
                CRISIS<span className="text-cyan-400">IQ</span>
              </span>
            </div>
            <p className="text-[11px] uppercase tracking-[0.12em] text-slate-400">
              Operations Center
            </p>
          </div>
        </button>

        <button
          type="button"
          onClick={onClose}
          className="rounded-md p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-100 lg:hidden"
          aria-label="Close navigation"
        >
          <CloseIcon className="h-4 w-4" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" aria-label="Primary">
        <p className="px-3 pb-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
          Operations
        </p>
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
          const isActive = activeView === id
          const badge =
            id === 'alerts' && unacknowledgedCount > 0
              ? { value: unacknowledgedCount, tone: 'bg-rose-500/20 text-rose-300 ring-1 ring-rose-500/35' }
              : id === 'incidents' && activeIncidentCount > 0
                ? { value: activeIncidentCount, tone: 'bg-cyan-500/15 text-cyan-300 ring-1 ring-cyan-500/30' }
                : null

          return (
            <button
              key={id}
              type="button"
              onClick={() => {
                onSelectView(id)
                onClose()
              }}
              aria-current={isActive ? 'page' : undefined}
              className={`w-full flex items-center justify-between rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? 'bg-gradient-to-r from-cyan-500/15 to-emerald-500/5 text-cyan-200 ring-1 ring-cyan-400/30'
                  : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-100'
              }`}
            >
              <span className="flex items-center gap-3">
                <Icon
                  className={`h-4 w-4 ${isActive ? 'text-cyan-300' : 'text-slate-500'}`}
                />
                <span>{label}</span>
              </span>
              {badge && (
                <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${badge.tone}`}>
                  {badge.value}
                </span>
              )}
            </button>
          )
        })}
      </nav>

      {/* Footer Status */}
      <div className="border-t border-slate-800/80 p-4">
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-200">
            <span
              className={`h-2 w-2 rounded-full ${
                apiConnected ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'
              }`}
            />
            {apiConnected ? 'FastAPI Backend Live' : 'Backend Unreachable'}
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
            Live data synced via FastAPI &amp; SQLite.
          </p>
        </div>
      </div>
    </div>
  )

  return (
    <>
      {/* Desktop fixed sidebar */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:flex lg:w-64 lg:flex-col">
        {navContent}
      </aside>

      {/* Mobile slide-over drawer */}
      {isOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-slate-950/75 backdrop-blur-sm"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="fixed inset-y-0 left-0 w-72 max-w-[85vw] shadow-2xl">
            {navContent}
          </aside>
        </div>
      )}
    </>
  )
}
