import { ArrowRightIcon } from './Icons'

export default function IncidentSummary({
  incidents,
  sectors,
  unacknowledgedAlerts,
  onNavigate,
}) {
  const activeIncidents = incidents.filter((i) => i.status !== 'resolved')
  const criticalIncidents = activeIncidents.filter((i) => i.severity === 'critical')
  const totalAffected = activeIncidents.reduce((sum, i) => sum + i.affected, 0)
  const deployedTeams = sectors.reduce((sum, s) => sum + s.teamsAssigned, 0)

  const cards = [
    {
      label: 'Active Incidents',
      value: activeIncidents.length,
      detail: `${criticalIncidents.length} critical priority`,
      accent: 'text-cyan-300',
      border: 'border-cyan-500/25 hover:border-cyan-400/50',
      bar: 'bg-cyan-400',
      action: () => onNavigate('incidents'),
      actionLabel: 'Open incidents',
    },
    {
      label: 'Unack. Alerts',
      value: unacknowledgedAlerts,
      detail: unacknowledgedAlerts > 0 ? 'Requires operator triage' : 'All alerts reviewed',
      accent: unacknowledgedAlerts > 0 ? 'text-rose-300' : 'text-emerald-300',
      border:
        unacknowledgedAlerts > 0
          ? 'border-rose-500/25 hover:border-rose-400/50'
          : 'border-emerald-500/25 hover:border-emerald-400/50',
      bar: unacknowledgedAlerts > 0 ? 'bg-rose-400' : 'bg-emerald-400',
      action: () => onNavigate('alerts'),
      actionLabel: 'Triage alerts',
    },
    {
      label: 'Est. Affected Pop.',
      value: totalAffected.toLocaleString(),
      detail: `Across ${sectors.length} monitored sectors`,
      accent: 'text-amber-300',
      border: 'border-slate-800 hover:border-amber-400/40',
      bar: 'bg-amber-400',
      action: () => onNavigate('map'),
      actionLabel: 'Inspect sectors',
    },
    {
      label: 'Field Teams Deployed',
      value: deployedTeams,
      detail: 'Active across Zones A–E',
      accent: 'text-emerald-300',
      border: 'border-emerald-500/25 hover:border-emerald-400/50',
      bar: 'bg-emerald-400',
      action: () => onNavigate('resources'),
      actionLabel: 'View resources',
    },
  ]

  return (
    <section aria-label="Incident summary">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => (
          <button
            key={card.label}
            type="button"
            onClick={card.action}
            className={`group relative overflow-hidden rounded-xl border bg-[#0b141e] p-5 text-left transition focus:outline-none focus:ring-2 focus:ring-cyan-400/40 ${card.border}`}
          >
            <div className={`absolute inset-x-0 top-0 h-0.5 ${card.bar} opacity-70`} />
            <div className="flex items-start justify-between gap-2">
              <p className="text-xs font-medium uppercase tracking-[0.12em] text-slate-400">
                {card.label}
              </p>
              <span className="text-[10px] font-medium uppercase tracking-wider text-emerald-400/80">
                Live
              </span>
            </div>
            <p className={`mt-2 text-3xl font-bold tracking-tight ${card.accent}`}>
              {card.value}
            </p>
            <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
              <span>{card.detail}</span>
              <span className="inline-flex items-center gap-1 text-slate-400 group-hover:text-cyan-300 transition">
                <ArrowRightIcon className="h-3.5 w-3.5" />
              </span>
            </div>
          </button>
        ))}
      </div>
    </section>
  )
}
