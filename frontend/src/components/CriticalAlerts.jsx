import { useState } from 'react'
import { SEVERITY_STYLES } from '../data/sampleData'
import { CheckIcon } from './Icons'

export default function CriticalAlerts({
  alerts,
  onToggleAcknowledge,
  onFocusSector,
  compact = false,
}) {
  const [filter, setFilter] = useState('unack')

  const filtered = alerts.filter((a) => {
    if (filter === 'unack') return !a.acknowledged
    if (filter === 'critical') return a.severity === 'critical'
    return true
  })

  const visible = compact ? filtered.slice(0, 4) : filtered
  const unackCount = alerts.filter((a) => !a.acknowledged).length

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0b141e] p-5 flex flex-col">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3.5">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-sm font-semibold text-slate-100">Critical Alerts</h2>
            {unackCount > 0 && (
              <span className="rounded-full bg-rose-500/20 px-2 py-0.5 text-[10px] font-semibold text-rose-300 ring-1 ring-rose-500/35">
                {unackCount} open
              </span>
            )}
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            Derived from live incidents &amp; sector needs; acknowledgements persist in SQLite
          </p>
        </div>

        {/* Working filter buttons */}
        <div className="inline-flex rounded-lg border border-slate-800 bg-slate-950/70 p-0.5 text-[11px]">
          {[
            { id: 'unack', label: 'Open' },
            { id: 'critical', label: 'Critical' },
            { id: 'all', label: 'All' },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setFilter(tab.id)}
              className={`rounded-md px-2.5 py-1 font-medium transition ${
                filter === tab.id
                  ? 'bg-cyan-500/20 text-cyan-200'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-4 space-y-2.5 flex-1">
        {visible.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-800 bg-slate-950/40 px-4 py-8 text-center text-xs text-slate-400">
            No alerts match this filter.
          </div>
        ) : (
          visible.map((alert) => {
            const style = SEVERITY_STYLES[alert.severity] ?? SEVERITY_STYLES.moderate
            return (
              <article
                key={alert.id}
                className={`rounded-lg border p-3.5 transition ${
                  alert.acknowledged
                    ? 'border-slate-800/70 bg-slate-950/40 opacity-75'
                    : 'border-slate-800 bg-slate-900/60'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${style.badge}`}
                      >
                        {alert.severity}
                      </span>
                      <button
                        type="button"
                        onClick={() => onFocusSector?.(alert.sectorId)}
                        className="font-mono text-[11px] text-cyan-300 hover:underline"
                      >
                        {alert.sectorId}
                      </button>
                      <span className="text-[11px] text-slate-500">{alert.time}</span>
                    </div>
                    <h3 className="mt-1.5 text-sm font-medium text-slate-100">
                      {alert.title}
                    </h3>
                    <p className="mt-1 text-xs leading-relaxed text-slate-400">
                      {alert.message}
                    </p>
                  </div>
                </div>

                <div className="mt-3 flex items-center justify-between gap-2">
                  <span className="text-[11px] text-slate-500">{alert.sectorName}</span>
                  <button
                    type="button"
                    onClick={() => onToggleAcknowledge(alert.id)}
                    className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-[11px] font-semibold transition ${
                      alert.acknowledged
                        ? 'border border-emerald-500/30 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/20'
                        : 'border border-slate-700 bg-slate-800 text-slate-200 hover:border-cyan-500/50 hover:text-cyan-200'
                    }`}
                  >
                    <CheckIcon className="h-3 w-3" />
                    {alert.acknowledged ? 'Acknowledged' : 'Acknowledge'}
                  </button>
                </div>
              </article>
            )
          })
        )}
      </div>
    </section>
  )
}
