import { useState } from 'react'
import SectorMapPanel from '../components/SectorMapPanel'
import { SEVERITY_STYLES } from '../data/sampleData'

export default function SectorMapPage({
  sectors,
  corridors,
  selectedSectorId,
  onSelectSector,
  onInspectIncidents,
}) {
  const [showCorridors, setShowCorridors] = useState(true)
  const [showPopLabels, setShowPopLabels] = useState(true)

  return (
    <div className="space-y-5">
      {/* Layer controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800/90 bg-[#0b141e] p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-slate-400 mr-1">Map Layers:</span>
          <button
            type="button"
            onClick={() => setShowCorridors((v) => !v)}
            className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
              showCorridors
                ? 'bg-cyan-500/20 text-cyan-200 ring-1 ring-cyan-500/35'
                : 'bg-slate-900 text-slate-400 hover:text-slate-200'
            }`}
          >
            Corridors: {showCorridors ? 'On' : 'Off'}
          </button>
          <button
            type="button"
            onClick={() => setShowPopLabels((v) => !v)}
            className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
              showPopLabels
                ? 'bg-emerald-500/20 text-emerald-200 ring-1 ring-emerald-500/35'
                : 'bg-slate-900 text-slate-400 hover:text-slate-200'
            }`}
          >
            Sector IDs: {showPopLabels ? 'On' : 'Off'}
          </button>
        </div>

        <span className="text-[11px] font-medium uppercase tracking-wider text-amber-300">
          Simulated Sector Overlay
        </span>
      </div>

      <SectorMapPanel
        sectors={sectors}
        corridors={corridors}
        selectedSectorId={selectedSectorId}
        onSelectSector={onSelectSector}
        showCorridors={showCorridors}
        showPopLabels={showPopLabels}
        expanded
        onInspectIncidents={onInspectIncidents}
      />

      {/* Sector quick-switch cards */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {sectors.map((sector) => {
          const isSelected = sector.id === selectedSectorId
          const sev = SEVERITY_STYLES[sector.severity] ?? SEVERITY_STYLES.moderate
          return (
            <button
              key={sector.id}
              type="button"
              onClick={() => onSelectSector(sector.id)}
              className={`rounded-xl border p-3.5 text-left transition ${
                isSelected
                  ? 'border-cyan-400/50 bg-cyan-500/10'
                  : 'border-slate-800 bg-[#0b141e] hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] text-slate-400">{sector.id}</span>
                <span className={`h-2 w-2 rounded-full ${sev.dot}`} />
              </div>
              <p className="mt-1 text-sm font-semibold text-slate-100">{sector.name}</p>
              <p className="mt-0.5 text-[11px] text-slate-400">
                {sector.activeIncidents} active • {sector.teamsAssigned} teams
              </p>
            </button>
          )
        })}
      </div>
    </div>
  )
}
