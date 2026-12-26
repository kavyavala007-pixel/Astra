const LEVEL_DOT = {
  critical: 'bg-rose-400',
  high: 'bg-amber-400',
  info: 'bg-cyan-400',
  ok: 'bg-emerald-400',
}

export default function RecentActivity({ activities, onFocusSector }) {
  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0b141e] p-5">
      <div className="flex items-center justify-between gap-2 border-b border-slate-800/80 pb-3.5">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-sm font-semibold text-slate-100">Recent Activity</h2>
            <span className="rounded bg-emerald-500/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-300 ring-1 ring-emerald-500/25">
              Live Log
            </span>
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            Latest operator &amp; field unit updates
          </p>
        </div>
      </div>

      <ol className="mt-4 space-y-3.5">
        {activities.map((item) => (
          <li key={item.id} className="relative flex gap-3">
            <div className="flex flex-col items-center">
              <span
                className={`mt-1.5 h-2.5 w-2.5 rounded-full ${
                  LEVEL_DOT[item.level] ?? LEVEL_DOT.info
                }`}
              />
              <span className="mt-1 w-px flex-1 bg-slate-800" />
            </div>
            <div className="min-w-0 flex-1 pb-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs font-semibold text-slate-200">{item.actor}</p>
                <div className="flex items-center gap-2">
                  {onFocusSector ? (
                    <button
                      type="button"
                      onClick={() => onFocusSector(item.sector)}
                      className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300 hover:bg-slate-700"
                    >
                      {item.sector}
                    </button>
                  ) : (
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                      {item.sector}
                    </span>
                  )}
                  <span className="font-mono text-[11px] text-slate-500">
                    {item.time}
                  </span>
                </div>
              </div>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">
                {item.action}
              </p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}
