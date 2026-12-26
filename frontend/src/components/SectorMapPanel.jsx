import { SEVERITY_STYLES } from '../data/sampleData'
import { ArrowRightIcon } from './Icons'

const CORRIDOR_COLORS = {
  open: { stroke: '#34d399', dash: 'none', label: 'Open' },
  congested: { stroke: '#fbbf24', dash: '2 2', label: 'Congested' },
  blocked: { stroke: '#fb7185', dash: '1.5 1.5', label: 'Blocked' },
}

export default function SectorMapPanel({
  sectors,
  corridors,
  selectedSectorId,
  onSelectSector,
  showCorridors = true,
  showPopLabels = true,
  expanded = false,
  onInspectIncidents,
}) {
  const selected = sectors.find((s) => s.id === selectedSectorId) ?? sectors[0]
  const sectorMap = Object.fromEntries(sectors.map((s) => [s.id, s]))

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0b141e] p-5 flex flex-col">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-3.5">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-sm font-semibold text-slate-100">
              Affected-Sector Map
            </h2>
            <span className="rounded bg-emerald-500/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-300 ring-1 ring-emerald-500/25">
              Live Sectors
            </span>
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            Select a sector node to inspect status, assigned teams, and supply gaps
          </p>
        </div>

        {/* Legend */}
        <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-rose-400" />
            Critical
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-amber-400" />
            High
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-cyan-400" />
            Moderate
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            Low
          </span>
        </div>
      </div>

      {/* Tactical Map Canvas */}
      <div className={`mt-4 grid gap-4 ${expanded ? 'lg:grid-cols-3' : 'grid-cols-1'}`}>
        <div
          className={`relative overflow-hidden rounded-lg border border-slate-800 bg-[#060d14] tactical-grid ${
            expanded ? 'lg:col-span-2 aspect-[16/10]' : 'aspect-[16/9]'
          }`}
        >
          {/* Decorative compass & coordinate frame (purely visual map styling) */}
          <div className="pointer-events-none absolute left-3 top-2.5 font-mono text-[10px] text-cyan-400/50">
            SECTOR GRID • 37.7°N / 122.4°W
          </div>
          <div className="pointer-events-none absolute right-3 top-2.5 font-mono text-[10px] text-slate-500">
            SIMULATED OVERLAY
          </div>

          <svg viewBox="0 0 100 100" className="h-full w-full">
            {/* Subtle coastline / zone rings */}
            <ellipse
              cx="50"
              cy="50"
              rx="42"
              ry="38"
              fill="none"
              stroke="rgba(34,211,238,0.12)"
              strokeWidth="0.35"
              strokeDasharray="1 1.5"
            />
            <ellipse
              cx="50"
              cy="50"
              rx="25"
              ry="22"
              fill="none"
              stroke="rgba(16,185,129,0.10)"
              strokeWidth="0.35"
            />

            {/* Corridors */}
            {showCorridors &&
              corridors.map((cor) => {
                const a = sectorMap[cor.from]
                const b = sectorMap[cor.to]
                if (!a || !b) return null
                const style = CORRIDOR_COLORS[cor.status] ?? CORRIDOR_COLORS.open
                const mx = (a.x + b.x) / 2
                const my = (a.y + b.y) / 2
                return (
                  <g key={cor.id}>
                    <line
                      x1={a.x}
                      y1={a.y}
                      x2={b.x}
                      y2={b.y}
                      stroke={style.stroke}
                      strokeOpacity="0.65"
                      strokeWidth={cor.status === 'blocked' ? '0.9' : '0.65'}
                      strokeDasharray={style.dash === 'none' ? undefined : style.dash}
                    />
                    <text
                      x={mx}
                      y={my - 1.5}
                      textAnchor="middle"
                      fontSize="2.3"
                      fill="#94a3b8"
                      className="pointer-events-none select-none font-mono"
                    >
                      {cor.label}
                    </text>
                  </g>
                )
              })}

            {/* Sector Nodes */}
            {sectors.map((sector) => {
              const style = SEVERITY_STYLES[sector.severity] ?? SEVERITY_STYLES.moderate
              const isSelected = sector.id === selected?.id
              return (
                <g
                  key={sector.id}
                  onClick={() => onSelectSector(sector.id)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault()
                      onSelectSector(sector.id)
                    }
                  }}
                  role="button"
                  tabIndex={0}
                  aria-label={`${sector.name}, ${sector.severity} severity`}
                  className="cursor-pointer focus:outline-none"
                >
                  {/* Impact halo */}
                  <circle
                    cx={sector.x}
                    cy={sector.y}
                    r={sector.radius}
                    fill={style.fill}
                    stroke={style.stroke}
                    strokeOpacity={isSelected ? 0.95 : 0.45}
                    strokeWidth={isSelected ? 0.9 : 0.4}
                  />
                  {/* Selection ring */}
                  {isSelected && (
                    <circle
                      cx={sector.x}
                      cy={sector.y}
                      r={sector.radius + 2.6}
                      fill="none"
                      stroke="#22d3ee"
                      strokeWidth="0.6"
                      strokeDasharray="1.8 1.2"
                    />
                  )}
                  {/* Core pin */}
                  <circle
                    cx={sector.x}
                    cy={sector.y}
                    r={2.5}
                    fill={style.stroke}
                  />
                  {/* Labels */}
                  <text
                    x={sector.x}
                    y={sector.y - sector.radius - 1.8}
                    textAnchor="middle"
                    fontSize="2.9"
                    fontWeight="600"
                    fill="#f1f5f9"
                    className="pointer-events-none select-none"
                  >
                    {sector.name}
                  </text>
                  {showPopLabels && (
                    <text
                      x={sector.x}
                      y={sector.y + 6.5}
                      textAnchor="middle"
                      fontSize="2.3"
                      fill="#cbd5e1"
                      className="pointer-events-none select-none font-mono"
                    >
                      {sector.id} • {sector.activeIncidents} inc
                    </text>
                  )}
                </g>
              )
            })}
          </svg>
        </div>

        {/* Selected Sector Detail Card */}
        {selected && (
          <div className="rounded-lg border border-slate-800 bg-slate-900/50 p-4 flex flex-col justify-between gap-4">
            <div>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="font-mono text-[11px] uppercase tracking-wider text-cyan-300">
                    {selected.id} • {selected.zone}
                  </p>
                  <h3 className="mt-0.5 text-base font-semibold text-slate-100">
                    {selected.name}
                  </h3>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ${
                    (SEVERITY_STYLES[selected.severity] ?? SEVERITY_STYLES.moderate).badge
                  }`}
                >
                  {selected.severity}
                </span>
              </div>

              <p className="mt-2 text-xs text-slate-300">{selected.status}</p>

              <dl className="mt-4 grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-md border border-slate-800 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Population</dt>
                  <dd className="mt-0.5 text-sm font-semibold text-slate-100">
                    {selected.population.toLocaleString()}
                  </dd>
                </div>
                <div className="rounded-md border border-slate-800 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Assigned Teams</dt>
                  <dd className="mt-0.5 text-sm font-semibold text-emerald-300">
                    {selected.teamsAssigned}
                  </dd>
                </div>
                <div className="col-span-2 rounded-md border border-slate-800 bg-slate-950/50 p-2.5">
                  <dt className="text-slate-400">Resource Gap</dt>
                  <dd className="mt-0.5 font-medium text-slate-200">
                    {selected.resourceGap}
                  </dd>
                </div>
              </dl>
            </div>

            {onInspectIncidents && (
              <button
                type="button"
                onClick={() => onInspectIncidents(selected.id)}
                className="inline-flex w-full items-center justify-center gap-2 rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-3 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-500/20"
              >
                Inspect {selected.name} Incidents
                <ArrowRightIcon className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        )}
      </div>
    </section>
  )
}
