import { useEffect, useState } from 'react'
import { SEVERITY_STYLES } from '../data/sampleData'

const STATUS_BADGE = {
  active: 'bg-cyan-500/15 text-cyan-300 ring-1 ring-cyan-500/35',
  monitoring: 'bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35',
  resolved: 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/35',
}

export default function IncidentsPage({
  incidents,
  sectorFilter,
  onClearSectorFilter,
  onUpdateStatus,
  onFocusSectorOnMap,
}) {
  const [severityFilter, setSeverityFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')
  const [selectedId, setSelectedId] = useState(incidents[0]?.id ?? null)

  const filtered = incidents.filter((inc) => {
    if (sectorFilter && inc.sectorId !== sectorFilter) return false
    if (severityFilter !== 'all' && inc.severity !== severityFilter) return false
    if (statusFilter !== 'all' && inc.status !== statusFilter) return false
    return true
  })

  useEffect(() => {
    if (filtered.length > 0 && !filtered.some((i) => i.id === selectedId)) {
      setSelectedId(filtered[0].id)
    }
  }, [filtered, selectedId])

  const selected = filtered.find((i) => i.id === selectedId) ?? null

  return (
    <div className="space-y-5">
      {/* Filters Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800/90 bg-[#0b141e] p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-slate-400 mr-1">Severity:</span>
          {['all', 'critical', 'high', 'moderate', 'low'].map((sev) => (
            <button
              key={sev}
              type="button"
              onClick={() => setSeverityFilter(sev)}
              className={`rounded-md px-2.5 py-1 text-xs font-medium capitalize transition ${
                severityFilter === sev
                  ? 'bg-cyan-500/20 text-cyan-200 ring-1 ring-cyan-500/35'
                  : 'bg-slate-900 text-slate-400 hover:text-slate-200'
              }`}
            >
              {sev}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-slate-400 mr-1">Status:</span>
          {['all', 'active', 'monitoring', 'resolved'].map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setStatusFilter(st)}
              className={`rounded-md px-2.5 py-1 text-xs font-medium capitalize transition ${
                statusFilter === st
                  ? 'bg-emerald-500/20 text-emerald-200 ring-1 ring-emerald-500/35'
                  : 'bg-slate-900 text-slate-400 hover:text-slate-200'
              }`}
            >
              {st}
            </button>
          ))}
          {sectorFilter && (
            <button
              type="button"
              onClick={onClearSectorFilter}
              className="ml-2 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-1 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
            >
              Sector: {sectorFilter} ×
            </button>
          )}
        </div>
      </div>

      {/* Table + Inspector */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2 overflow-hidden rounded-xl border border-slate-800/90 bg-[#0b141e]">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 bg-slate-950/60 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-3">Incident</th>
                  <th className="px-4 py-3">Sector</th>
                  <th className="px-4 py-3">Severity</th>
                  <th className="px-4 py-3">Score</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {filtered.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-slate-400">
                      No sample incidents match the selected filters.
                    </td>
                  </tr>
                ) : (
                  filtered.map((inc) => {
                    const isSelected = inc.id === selected?.id
                    const sevStyle = SEVERITY_STYLES[inc.severity] ?? SEVERITY_STYLES.moderate
                    return (
                      <tr
                        key={inc.id}
                        onClick={() => setSelectedId(inc.id)}
                        className={`cursor-pointer transition ${
                          isSelected ? 'bg-cyan-500/10' : 'hover:bg-slate-900/70'
                        }`}
                      >
                        <td className="px-4 py-3">
                          <p className="font-mono text-[11px] text-slate-400">{inc.id}</p>
                          <p className="font-medium text-slate-100">{inc.title}</p>
                        </td>
                        <td className="px-4 py-3 text-slate-300">
                          <span className="font-mono text-[11px] text-cyan-300">{inc.sectorId}</span>
                          <span className="block text-[11px] text-slate-500">{inc.sectorName}</span>
                        </td>
                        <td className="px-4 py-3">
                          <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${sevStyle.badge}`}>
                            {inc.severity}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-mono text-sm font-semibold text-slate-100">
                          {inc.priorityScore}
                        </td>
                        <td className="px-4 py-3">
                          <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold capitalize ${STATUS_BADGE[inc.status]}`}>
                            {inc.status}
                          </span>
                        </td>
                      </tr>
                    )
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Selected Incident Inspector */}
        <aside className="rounded-xl border border-slate-800/90 bg-[#0b141e] p-5">
          {selected ? (
            <div className="space-y-4">
              <div className="border-b border-slate-800 pb-3">
                <p className="font-mono text-xs text-cyan-300">{selected.id} • {selected.type}</p>
                <h2 className="mt-1 text-base font-semibold text-slate-100">{selected.title}</h2>
                <p className="mt-1 text-xs text-slate-400">Updated {selected.updatedAt}</p>
              </div>

              <p className="text-xs leading-relaxed text-slate-300">{selected.summary}</p>

              <dl className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-3">
                  <dt className="text-slate-400">Affected Pop.</dt>
                  <dd className="mt-1 text-sm font-semibold text-slate-100">
                    {selected.affected.toLocaleString()}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-3">
                  <dt className="text-slate-400">Assigned Team</dt>
                  <dd className="mt-1 text-sm font-semibold text-emerald-300">
                    {selected.assignedTeam}
                  </dd>
                </div>
              </dl>

              <div>
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Update Status (Sample State)
                </p>
                <div className="mt-2 grid grid-cols-3 gap-2">
                  {['active', 'monitoring', 'resolved'].map((status) => (
                    <button
                      key={status}
                      type="button"
                      onClick={() => onUpdateStatus(selected.id, status)}
                      className={`rounded-lg px-2 py-1.5 text-xs font-medium capitalize transition ${
                        selected.status === status
                          ? 'bg-cyan-500/20 text-cyan-200 ring-1 ring-cyan-400/40'
                          : 'border border-slate-800 bg-slate-900 text-slate-400 hover:text-slate-100'
                      }`}
                    >
                      {status}
                    </button>
                  ))}
                </div>
              </div>

              <button
                type="button"
                onClick={() => onFocusSectorOnMap(selected.sectorId)}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-semibold text-slate-200 transition hover:border-cyan-500/40 hover:text-cyan-200"
              >
                Show {selected.sectorId} on Sector Map
              </button>
            </div>
          ) : (
            <p className="text-xs text-slate-400">Select an incident row to inspect details.</p>
          )}
        </aside>
      </div>
    </div>
  )
}
