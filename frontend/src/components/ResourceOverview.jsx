import { ArrowRightIcon } from './Icons'

const STATUS_STYLE = {
  optimal: { label: 'Optimal', pill: 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30', bar: 'bg-emerald-400' },
  watch: { label: 'Watch', pill: 'bg-cyan-500/15 text-cyan-300 ring-1 ring-cyan-500/30', bar: 'bg-cyan-400' },
  constrained: { label: 'Constrained', pill: 'bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30', bar: 'bg-amber-400' },
}

export default function ResourceOverview({ resources, compact = false, onViewAll }) {
  const visible = compact ? resources.slice(0, 5) : resources

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0b141e] p-5">
      <div className="flex items-center justify-between gap-3 border-b border-slate-800/80 pb-3.5">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-sm font-semibold text-slate-100">Resource Overview</h2>
            <span className="rounded bg-emerald-500/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-300 ring-1 ring-emerald-500/25">
              Live
            </span>
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            Deployed capacity vs. total staging inventory
          </p>
        </div>

        {onViewAll && (
          <button
            type="button"
            onClick={onViewAll}
            className="inline-flex items-center gap-1 text-xs font-medium text-cyan-300 hover:text-cyan-200 transition"
          >
            All Resources
            <ArrowRightIcon className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      <div className="mt-4 space-y-4">
        {visible.map((res) => {
          const pct = Math.round((res.deployed / res.total) * 100)
          const st = STATUS_STYLE[res.status] ?? STATUS_STYLE.watch
          return (
            <div key={res.id} className="space-y-1.5">
              <div className="flex items-center justify-between gap-2 text-xs">
                <div className="min-w-0">
                  <span className="font-medium text-slate-200">{res.name}</span>
                  <span className="ml-2 text-slate-500">{res.depot}</span>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className="font-mono text-slate-300">
                    {res.deployed}/{res.total}{' '}
                    <span className="text-slate-500">{res.unit}</span>
                  </span>
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${st.pill}`}>
                    {st.label}
                  </span>
                </div>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800/90">
                <div
                  className={`h-full rounded-full transition-all duration-300 ${st.bar}`}
                  style={{ width: `${pct}%` }}
                />
              </div>
              <div className="flex items-center justify-between text-[11px] text-slate-500">
                <span>{pct}% deployed</span>
                <span>{res.available} {res.unit} in reserve</span>
              </div>
            </div>
          )
        })}
      </div>
    </section>
  )
}
