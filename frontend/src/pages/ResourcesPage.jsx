import { useState } from 'react'
import ResourceOverview from '../components/ResourceOverview'

export default function ResourcesPage({ resources }) {
  const [category, setCategory] = useState('All')
  const categories = ['All', ...new Set(resources.map((r) => r.category))]
  const filtered =
    category === 'All' ? resources : resources.filter((r) => r.category === category)

  const totalUnits = filtered.reduce((sum, r) => sum + r.total, 0)
  const deployedUnits = filtered.reduce((sum, r) => sum + r.deployed, 0)
  const constrainedCount = filtered.filter((r) => r.status === 'constrained').length

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-[#0b141e] p-4">
          <p className="text-xs uppercase tracking-wider text-slate-400">Total Inventory</p>
          <p className="mt-1 text-2xl font-bold text-slate-100">{totalUnits.toLocaleString()}</p>
        </div>
        <div className="rounded-xl border border-cyan-500/25 bg-[#0b141e] p-4">
          <p className="text-xs uppercase tracking-wider text-slate-400">Currently Deployed</p>
          <p className="mt-1 text-2xl font-bold text-cyan-300">{deployedUnits.toLocaleString()}</p>
        </div>
        <div className="rounded-xl border border-amber-500/25 bg-[#0b141e] p-4">
          <p className="text-xs uppercase tracking-wider text-slate-400">Constrained Pools</p>
          <p className="mt-1 text-2xl font-bold text-amber-300">{constrainedCount}</p>
        </div>
      </div>

      {/* Category Filter */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-800/90 bg-[#0b141e] p-3.5">
        <span className="text-xs font-medium text-slate-400 mr-1">Category:</span>
        {categories.map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => setCategory(cat)}
            className={`rounded-md px-3 py-1 text-xs font-medium transition ${
              category === cat
                ? 'bg-cyan-500/20 text-cyan-200 ring-1 ring-cyan-500/35'
                : 'bg-slate-900 text-slate-400 hover:text-slate-200'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      <ResourceOverview resources={filtered} />
    </div>
  )
}
