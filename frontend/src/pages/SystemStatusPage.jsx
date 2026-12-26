import { RefreshIcon } from '../components/Icons'

export default function SystemStatusPage({
  health,
  apiError,
  isRefreshing,
  onRefresh,
  counts,
}) {
  const apiOk = health?.status === 'ok'

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-[#0b141e] p-5">
        <div>
          <div className="flex items-center gap-2">
            <span
              className={`h-2.5 w-2.5 rounded-full ${
                apiOk ? 'bg-emerald-400' : apiError ? 'bg-rose-400' : 'bg-slate-400'
              }`}
            />
            <h2 className="text-base font-semibold text-slate-100">
              {apiOk
                ? 'Live Backend Connected'
                : apiError
                  ? 'Backend Unreachable'
                  : 'Checking Backend…'}
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            This page reflects live data returned by <code className="text-cyan-300">GET /api/health</code>.
          </p>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          disabled={isRefreshing}
          className="inline-flex items-center gap-2 rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-3.5 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-500/20 disabled:opacity-50"
        >
          <RefreshIcon className={`h-3.5 w-3.5 ${isRefreshing ? 'animate-spin' : ''}`} />
          Re-check Health
        </button>
      </div>

      {apiError && (
        <div className="rounded-xl border border-rose-500/35 bg-rose-500/10 p-4 text-xs text-rose-200">
          Could not reach FastAPI backend: {apiError}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-[#0b141e] p-4">
          <p className="text-xs uppercase tracking-wider text-slate-400">Service</p>
          <p className="mt-1 text-lg font-semibold text-slate-100">
            {health ? `${health.service} v${health.version}` : '—'}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0b141e] p-4">
          <p className="text-xs uppercase tracking-wider text-slate-400">Database</p>
          <p className="mt-1 text-lg font-semibold text-emerald-300">
            {health ? `SQLite (${health.database})` : '—'}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0b141e] p-4">
          <p className="text-xs uppercase tracking-wider text-slate-400">Environment</p>
          <p className="mt-1 text-lg font-semibold text-slate-100 capitalize">
            {health?.environment ?? '—'}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0b141e] p-4">
          <p className="text-xs uppercase tracking-wider text-slate-400">Last Check</p>
          <p className="mt-1 font-mono text-sm font-semibold text-cyan-300">
            {health?.timestamp ? health.timestamp.slice(11, 19) + ' UTC' : '—'}
          </p>
        </div>
      </div>

      {counts && (
        <section className="rounded-xl border border-slate-800 bg-[#0b141e] p-5">
          <h3 className="text-sm font-semibold text-slate-100">Live Database Records</h3>
          <p className="mt-0.5 text-xs text-slate-400">
            Row counts returned by FastAPI from SQLite
          </p>
          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
            {Object.entries(counts).map(([name, total]) => (
              <div
                key={name}
                className="rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-center"
              >
                <p className="text-[11px] capitalize text-slate-400">{name}</p>
                <p className="mt-1 font-mono text-lg font-bold text-cyan-300">{total}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      {health?.modules && (
        <section className="rounded-xl border border-slate-800 bg-[#0b141e] p-5">
          <h3 className="text-sm font-semibold text-slate-100">Backend Domain Modules</h3>
          <p className="mt-0.5 text-xs text-slate-400">
            Modular packages registered in the FastAPI scaffold
          </p>
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Object.entries(health.modules).map(([name, status]) => (
              <div
                key={name}
                className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-4 py-3"
              >
                <span className="font-mono text-xs text-slate-200">{name}/</span>
                <span className="rounded-full bg-cyan-500/10 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-cyan-300 ring-1 ring-cyan-500/25">
                  {status}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
