/* Lifeline — Crisis Supply Planner (plain JS, no frameworks, no CDNs) */

const SVG_NS = 'http://www.w3.org/2000/svg'
let state = null
let activeTab = 'overview'
let blockMode = false
let autoTimer = null
let worstRoadId = null
let cmdAlloc = {}

const $ = (id) => document.getElementById(id)

function svgEl(tag, attrs = {}, parent = null) {
  const el = document.createElementNS(SVG_NS, tag)
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v))
  }
  if (parent) parent.appendChild(el)
  return el
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`)
  return data
}

function showBanner(html, isInfo = false, durationMs = 0) {
  const el = $('banner')
  el.innerHTML = html
  el.classList.toggle('info', isInfo)
  el.classList.remove('hidden')
  if (durationMs > 0) {
    setTimeout(() => el.classList.add('hidden'), durationMs)
  }
}

function hideBanner() {
  $('banner').classList.add('hidden')
}

function fmtClock(h) {
  if (h >= 99) return '99h+'
  return `${Number(h).toFixed(1)}h`
}

function fairnessLabel(v) {
  if (v <= 0.2) return 'Most people'
  if (v >= 0.75) return 'Equal share'
  return 'Balanced'
}

function humanRole(role) {
  if (role === 'Heavy UGV') return 'Heavy Truck'
  if (role === 'Med Rover') return 'Medical Van'
  if (role === 'Rapid Rig') return 'Fast Van'
  return role || 'Supply Van'
}

function statusOf(sector) {
  if (!sector.reachable) return { label: 'Cut off', cls: 'pill-red', color: '#fb7185' }
  if (sector.min_collapse_without < 2.5) return { label: 'Urgent', cls: 'pill-red', color: '#fb7185' }
  if (sector.min_collapse_without < 5.5) return { label: 'Low', cls: 'pill-amber', color: '#fbbf24' }
  return { label: 'Okay', cls: 'pill-green', color: '#34d399' }
}

function switchTab(tabId) {
  activeTab = tabId
  document.querySelectorAll('.tab').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.tab === tabId)
  })
  document.querySelectorAll('.view').forEach((sec) => {
    sec.classList.toggle('hidden', sec.id !== `view-${tabId}`)
  })
  if (tabId === 'compare' && state) renderCommanderGrid()
}

function renderHeader() {
  const ds = state.depot.stock
  const du = state.depot.used
  $('header-meta').textContent =
    `Hour ${state.hour} · Warehouse left: ${ds.medical - du.medical} Medical, ${ds.water - du.water} Water, ${ds.power - du.power} Power`
  $('fairness-val').textContent = fairnessLabel(state.fairness)
  $('slider-fairness').value = String(state.fairness)
}

function renderStats() {
  const urgent = state.sectors.filter((s) => !s.reachable || s.min_collapse_without < 2.5).length
  const activeTrucks = state.convoys.filter((c) => c.assigned_sector && c.used > 0).length
  const totalLoaded = state.convoys.reduce((a, c) => a + c.used, 0)
  const totalCap = state.convoys.reduce((a, c) => a + c.capacity, 0)
  const saved = (state.comparison.baseline.total_unmet - state.comparison.engine.total_unmet).toFixed(1)

  $('stat-row').innerHTML = `
    <div class="stat">
      <div class="stat-label">Urgent Areas</div>
      <div class="stat-value ${urgent > 0 ? 'red' : 'green'}">${urgent} of ${state.sectors.length}</div>
      <div class="stat-sub">${urgent > 0 ? 'Under 2.5 hours of supplies left' : 'All areas have safe breathing room'}</div>
    </div>
    <div class="stat">
      <div class="stat-label">Trucks on the Road</div>
      <div class="stat-value">${activeTrucks} of ${state.convoys.length}</div>
      <div class="stat-sub">${totalLoaded} of ${totalCap} boxes loaded right now</div>
    </div>
    <div class="stat">
      <div class="stat-label">Saved vs Splitting Equally (24h)</div>
      <div class="stat-value green">${Number(saved) >= 0 ? '+' : ''}${saved}</div>
      <div class="stat-sub">Fewer missing supplies with smart routing</div>
    </div>
  `
}

function renderMap() {
  const svg = $('tactical-map')
  svg.innerHTML = ''

  const nodeMap = { [state.depot.id]: state.depot }
  for (const s of state.sectors) nodeMap[s.id] = s

  // 0. Subtle glowing Arabian Sea & Thane Creek water shading (Mumbai coastline)
  svgEl('path', {
    d: 'M 0 0 L 175 0 Q 150 110 135 190 Q 165 280 220 365 Q 240 420 225 470 L 0 470 Z',
    fill: 'rgba(14, 58, 92, 0.34)',
    stroke: 'rgba(56, 189, 248, 0.28)',
    'stroke-width': 1.4,
  }, svg)
  svgEl('text', {
    x: 68, y: 245, 'text-anchor': 'middle',
    fill: 'rgba(125, 211, 252, 0.55)', 'font-size': 12, 'font-weight': 700,
    'letter-spacing': '0.18em', transform: 'rotate(-90 68 245)',
  }, svg).textContent = 'ARABIAN SEA'

  svgEl('path', {
    d: 'M 755 0 L 880 0 L 880 470 L 700 470 Q 740 330 765 220 Q 775 110 755 0 Z',
    fill: 'rgba(14, 58, 92, 0.28)',
    stroke: 'rgba(56, 189, 248, 0.22)',
    'stroke-width': 1.2,
  }, svg)
  svgEl('text', {
    x: 826, y: 245, 'text-anchor': 'middle',
    fill: 'rgba(125, 211, 252, 0.45)', 'font-size': 10, 'font-weight': 700,
    'letter-spacing': '0.16em', transform: 'rotate(90 826 245)',
  }, svg).textContent = 'THANE CREEK'

  // 1. Danger zones (labels placed cleanly BELOW the circle edge so they never collide with roads)
  for (const t of state.threats) {
    svgEl('circle', {
      cx: t.x,
      cy: t.y,
      r: t.radius,
      fill: 'rgba(244, 63, 94, 0.16)',
      stroke: '#fb7185',
      'stroke-width': 1.6,
      'stroke-dasharray': '5 4',
      class: 'threat-circle',
    }, svg)
    const ly = Math.min(454, t.y + t.radius + 14)
    svgEl('text', {
      x: t.x,
      y: ly,
      'text-anchor': 'middle',
      fill: '#fda4af',
      'font-size': 10,
      'font-weight': 700,
    }, svg).textContent = t.name
  }

  // 2. Active truck route lookup
  const activeRoads = {}
  for (const cp of state.convoys) {
    if (!cp.assigned_sector || cp.used <= 0) continue
    for (const rid of cp.roads || []) {
      activeRoads[rid] = cp.color
    }
  }

  // 3. Roads
  for (const r of state.roads) {
    const a = nodeMap[r.a]
    const b = nodeMap[r.b]
    if (!a || !b) continue
    const isWorst = worstRoadId === r.id
    let stroke = '#355044'
    let width = 3
    let dash = ''
    if (r.blocked) {
      stroke = '#fb7185'
      width = 3.5
      dash = '6 5'
    } else if (isWorst) {
      stroke = '#fb7185'
      width = 5.5
    } else if (r.risk > 0) {
      stroke = '#fbbf24'
      width = 3.5
    }

    svgEl('line', {
      x1: a.x, y1: a.y, x2: b.x, y2: b.y,
      stroke,
      'stroke-width': width,
      'stroke-dasharray': dash || undefined,
      'stroke-linecap': 'round',
      class: isWorst ? 'road-worst' : '',
    }, svg)

    if (activeRoads[r.id] && !r.blocked) {
      svgEl('line', {
        x1: a.x, y1: a.y, x2: b.x, y2: b.y,
        stroke: activeRoads[r.id],
        'stroke-width': 2.6,
        'stroke-linecap': 'round',
        class: 'route-active',
      }, svg)
    }

    // Wide clickable hit area
    const hit = svgEl('line', {
      x1: a.x, y1: a.y, x2: b.x, y2: b.y,
      stroke: 'transparent',
      'stroke-width': 18,
      class: 'road-hit',
    }, svg)
    hit.addEventListener('click', () => handleRoadClick(r))

    // Show clean status pills ONLY for Closed, Risky, or Weakest Road (keeps map super calm!)
    if (r.blocked || r.risk > 0 || isWorst) {
      const mx = (a.x + b.x) / 2
      const my = (a.y + b.y) / 2 - 12
      const label = r.blocked ? 'Closed' : isWorst ? 'Weakest' : 'Risky'
      const borderCol = r.blocked || isWorst ? '#fb7185' : '#fbbf24'
      svgEl('rect', {
        x: mx - 24, y: my - 9, width: 48, height: 15, rx: 4,
        fill: 'rgba(6, 14, 11, 0.92)', stroke: borderCol, 'stroke-width': 1, 'pointer-events': 'none',
      }, svg)
      svgEl('text', {
        x: mx, y: my + 2, 'text-anchor': 'middle',
        fill: borderCol, 'font-size': 9, 'font-weight': 700, 'pointer-events': 'none',
      }, svg).textContent = label
    }
  }

  // 4. Moving delivery trucks (only trucks with actual cargo!)
  for (const cp of state.convoys) {
    if (!cp.assigned_sector || cp.used <= 0 || !cp.route || cp.route.length < 2) continue
    const pathCoords = cp.route.map((nid) => nodeMap[nid]).filter(Boolean)
    const dStr = pathCoords.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ')
    const g = svgEl('g', {}, svg)
    const dot = svgEl('circle', {
      r: 7, fill: cp.color, stroke: '#1a1d1a', 'stroke-width': 1.8,
    }, g)
    svgEl('animateMotion', {
      dur: `${Math.max(3.2, cp.eta_hours * 1.4 + 2.8)}s`,
      repeatCount: 'indefinite',
      path: dStr,
    }, dot)
  }

  // 5. BKC Relief Hub with subtle live radar ping
  const d = state.depot
  const dg = svgEl('g', {}, svg)
  svgEl('circle', {
    cx: d.x, cy: d.y, r: 22,
    fill: 'none', stroke: '#4ade80', 'stroke-width': 1.5, class: 'radar-ring',
  }, dg)
  svgEl('rect', {
    x: d.x - 36, y: d.y - 22, width: 72, height: 44, rx: 10,
    fill: 'rgba(12, 34, 24, 0.94)', stroke: '#4ade80', 'stroke-width': 2.2,
  }, dg)
  svgEl('text', {
    x: d.x, y: d.y + 4, 'text-anchor': 'middle',
    fill: '#6ee7b7', 'font-size': 10, 'font-weight': 800,
  }, dg).textContent = 'DEPOT'
  svgEl('text', {
    x: d.x, y: d.y + 38, 'text-anchor': 'middle',
    fill: '#ecfdf5', 'font-size': 11, 'font-weight': 700,
  }, dg).textContent = 'BKC Relief Hub'

  // 6. Affected Areas (glossy dark glass nodes with neon status rings)
  for (const s of state.sectors) {
    const st = statusOf(s)
    const g = svgEl('g', { style: 'cursor:pointer' }, svg)
    g.addEventListener('click', () => openWhyModal(s.id))

    svgEl('circle', {
      cx: s.x, cy: s.y, r: 28,
      fill: 'none', stroke: st.color, 'stroke-opacity': 0.25, 'stroke-width': 1.2,
    }, g)
    svgEl('circle', {
      cx: s.x, cy: s.y, r: 24,
      fill: 'rgba(8, 18, 14, 0.94)', stroke: st.color, 'stroke-width': 2.5,
    }, g)
    svgEl('text', {
      x: s.x, y: s.y - 1, 'text-anchor': 'middle',
      fill: '#f0fdf4', 'font-size': 10.5, 'font-weight': 800,
    }, g).textContent = !s.reachable ? 'CUT OFF' : fmtClock(s.min_collapse_without)
    svgEl('text', {
      x: s.x, y: s.y + 11, 'text-anchor': 'middle',
      fill: st.color, 'font-size': 8, 'font-weight': 700,
    }, g).textContent = !s.reachable ? 'no road' : 'left'
    svgEl('text', {
      x: s.x, y: s.y + 40, 'text-anchor': 'middle',
      fill: '#e6f7ed', 'font-size': 11.5, 'font-weight': 700,
    }, g).textContent = s.name
  }

  $('map-hint').classList.toggle('hidden', !blockMode)
}

function renderTruckCards(containerId) {
  const el = $(containerId)
  el.innerHTML = ''
  for (const c of state.convoys) {
    const active = c.assigned_sector && c.used > 0
    const div = document.createElement('div')
    div.className = 'item-card'
    div.innerHTML = `
      <div class="item-top">
        <span class="item-title">
          <i class="swatch" style="background:${active ? c.color : '#c7cac4'}"></i>
          ${c.name} <span class="muted" style="font-weight:500;">· ${humanRole(c.role)}</span>
        </span>
        <span class="muted">${c.used}/${c.capacity}</span>
      </div>
      <div class="item-meta">
        ${active
          ? `Heading to <strong>${c.sector_name}</strong> · arrives in ~${c.eta_hours}h`
          : 'Waiting at warehouse (no supplies left to load)'}
      </div>
      ${active
        ? `<div class="cargo-tags">
             <span>Medical ${c.cargo.medical}</span>
             <span>Water ${c.cargo.water}</span>
             <span>Power ${c.cargo.power}</span>
           </div>`
        : ''}
    `
    el.appendChild(div)
  }
}

function renderLogs() {
  const el = $('overview-log')
  el.innerHTML = ''
  for (const entry of state.logs.slice(0, 6)) {
    const div = document.createElement('div')
    div.className = `log-item ${entry.level || 'info'}`
    div.innerHTML = `<strong>Hr ${entry.hour}</strong>${entry.message}`
    el.appendChild(div)
  }
}

function renderAreasTable() {
  const tbody = $('areas-tbody')
  tbody.innerHTML = ''
  const cellBar = (s, res) => {
    const max = Math.max(s.use_per_hour[res] * 12, s.stock[res] + s.allocated[res], 1)
    const pct = Math.min(100, Math.round((s.stock[res] / max) * 100))
    const add = s.allocated[res]
    return `
      <div>${Math.round(s.stock[res])}${add > 0 ? ` <strong style="color:#4ade80">+${add}</strong>` : ''}</div>
      <div class="mini-bar"><div class="mini-fill ${res}" style="width:${pct}%"></div></div>
    `
  }

  for (const s of state.sectors) {
    const st = statusOf(s)
    const tr = document.createElement('tr')
    tr.innerHTML = `
      <td><strong>${s.name}</strong></td>
      <td><span class="pill ${st.cls}">${st.label}</span></td>
      <td>${s.population.toLocaleString()} <span class="muted">(${s.injured} inj)</span></td>
      <td>${s.reachable ? `<strong>${fmtClock(s.min_collapse_without)}</strong> → <strong style="color:#4ade80">${fmtClock(s.min_collapse_with)}</strong>` : '<strong style="color:#fb7185">No open road</strong>'}</td>
      <td>${cellBar(s, 'medical')}</td>
      <td>${cellBar(s, 'water')}</td>
      <td>${cellBar(s, 'power')}</td>
      <td><button class="btn btn-sm" data-why="${s.id}">Why?</button></td>
    `
    tr.querySelector('[data-why]').addEventListener('click', () => openWhyModal(s.id))
    tbody.appendChild(tr)
  }
}

function renderRoadsTable() {
  const tbody = $('roads-tbody')
  tbody.innerHTML = ''
  const nameOf = (id) => (id === 'DEPOT' ? 'BKC Relief Hub' : (state.sectors.find((s) => s.id === id)?.name || id))

  for (const r of state.roads) {
    const st = r.blocked
      ? '<span class="pill pill-red">Closed</span>'
      : r.risk > 0
        ? '<span class="pill pill-amber">Risky</span>'
        : '<span class="pill pill-green">Open</span>'
    const tr = document.createElement('tr')
    tr.innerHTML = `
      <td><strong>${r.name}</strong></td>
      <td class="muted">${nameOf(r.a)} ↔ ${nameOf(r.b)}</td>
      <td>${r.travel_time}h</td>
      <td>${st}</td>
      <td><button class="btn btn-sm ${r.manual_blocked ? 'btn-primary' : ''}" data-road="${r.id}">${r.manual_blocked ? 'Reopen' : 'Close'}</button></td>
    `
    tr.querySelector('[data-road]').addEventListener('click', async () => {
      worstRoadId = null
      state = await api(`/api/road/${r.id}/toggle`, { method: 'POST' })
      renderAll()
    })
    tbody.appendChild(tr)
  }
}

function renderChart() {
  const eng = state.comparison.engine
  const base = state.comparison.baseline
  const saved = (base.total_unmet - eng.total_unmet).toFixed(1)

  $('kpi-strip').innerHTML = `
    <span>Smart Plan missing:<strong class="good">${eng.total_unmet}</strong></span>
    <span>Equal Split missing:<strong class="bad">${base.total_unmet}</strong></span>
    <span>Saved:<strong class="good">${Number(saved) >= 0 ? '+' : ''}${saved}</strong></span>
  `

  const svg = $('comparison-chart')
  svg.innerHTML = ''
  const W = 1120
  const H = 200
  const padL = 48
  const padR = 20
  const padT = 26
  const padB = 28
  const plotW = W - padL - padR
  const plotH = H - padT - padB

  const maxY = Math.max(
    10,
    ...eng.series.map((p) => p.cumulative_unmet),
    ...base.series.map((p) => p.cumulative_unmet)
  )
  const xOf = (i) => padL + (i / Math.max(eng.series.length - 1, 1)) * plotW
  const yOf = (v) => padT + plotH - (v / maxY) * plotH

  for (let i = 0; i <= 4; i++) {
    const gy = padT + (i / 4) * plotH
    svgEl('line', { x1: padL, y1: gy, x2: W - padR, y2: gy, stroke: 'rgba(74, 222, 128, 0.12)', 'stroke-width': 1 }, svg)
    svgEl('text', {
      x: padL - 8, y: gy + 4, 'text-anchor': 'end', fill: '#8ea999', 'font-size': 10.5,
    }, svg).textContent = Math.round(maxY * (1 - i / 4))
  }

  const makePath = (series) =>
    series.map((p, i) => `${i === 0 ? 'M' : 'L'} ${xOf(i).toFixed(1)} ${yOf(p.cumulative_unmet).toFixed(1)}`).join(' ')

  svgEl('path', {
    d: makePath(base.series), fill: 'none', stroke: '#fb7185', 'stroke-width': 2.5, 'stroke-dasharray': '6 4',
  }, svg)
  svgEl('path', {
    d: makePath(eng.series), fill: 'none', stroke: '#4ade80', 'stroke-width': 3.2,
  }, svg)

  ;[0, 5, 11, 17, 23].forEach((idx) => {
    if (!eng.series[idx]) return
    svgEl('text', {
      x: xOf(idx), y: H - 8, 'text-anchor': 'middle', fill: '#8ea999', 'font-size': 10.5,
    }, svg).textContent = `Hour ${eng.series[idx].hour}`
  })

  svgEl('text', { x: padL, y: 15, fill: '#4ade80', 'font-size': 11.5, 'font-weight': 700 }, svg)
    .textContent = '— Lifeline Smart Plan'
  svgEl('text', { x: padL + 165, y: 15, fill: '#fb7185', 'font-size': 11.5, 'font-weight': 700 }, svg)
    .textContent = '- - Splitting Equally'
}

function renderCommanderGrid() {
  if (!Object.keys(cmdAlloc).length) {
    for (const s of state.sectors) cmdAlloc[s.id] = { medical: 0, water: 0, power: 0 }
  }
  updateCommanderBudgets()
  const ds = state.depot.stock
  const grid = $('cmd-grid')
  grid.innerHTML = ''
  for (const s of state.sectors) {
    const box = document.createElement('div')
    box.className = 'cmd-box'
    const row = (r, lbl, max) => `
      <label class="cmd-row">
        <span>${lbl}</span>
        <input type="range" min="0" max="${max}" step="5" value="${cmdAlloc[s.id][r]}" data-sec="${s.id}" data-res="${r}" />
        <strong id="cv-${s.id}-${r}">${cmdAlloc[s.id][r]}</strong>
      </label>
    `
    box.innerHTML = `
      <h4>${s.name}<span>${fmtClock(s.min_collapse_without)} left</span></h4>
      ${row('medical', 'Medical', Math.min(80, ds.medical))}
      ${row('water', 'Water', Math.min(100, ds.water))}
      ${row('power', 'Power', Math.min(80, ds.power))}
    `
    grid.appendChild(box)
  }

  grid.querySelectorAll('input[type="range"]').forEach((inp) => {
    inp.addEventListener('input', (e) => {
      const sec = e.target.dataset.sec
      const res = e.target.dataset.res
      cmdAlloc[sec][res] = Number(e.target.value)
      $(`cv-${sec}-${res}`).textContent = String(e.target.value)
      updateCommanderBudgets()
    })
  })
}

function updateCommanderBudgets() {
  const totals = { medical: 0, water: 0, power: 0 }
  for (const s of state.sectors) {
    for (const r of ['medical', 'water', 'power']) totals[r] += (cmdAlloc[s.id]?.[r] || 0)
  }
  const used = totals.medical + totals.water + totals.power
  const cap = state.convoys.reduce((a, c) => a + c.capacity, 0)
  const ds = state.depot.stock
  const cls = (u, m) => (u > m ? 'over' : 'ok')
  $('cmd-budgets').innerHTML = `
    <span>Medical: <span class="${cls(totals.medical, ds.medical)}">${totals.medical} / ${ds.medical}</span></span>
    <span>Water: <span class="${cls(totals.water, ds.water)}">${totals.water} / ${ds.water}</span></span>
    <span>Power: <span class="${cls(totals.power, ds.power)}">${totals.power} / ${ds.power}</span></span>
    <span>Truck space: <span class="${cls(used, cap)}">${used} / ${cap}</span></span>
  `
}

function renderAll() {
  if (!state) return
  renderHeader()
  renderStats()
  renderMap()
  renderTruckCards('overview-trucks')
  renderTruckCards('logistics-trucks')
  renderLogs()
  renderAreasTable()
  renderRoadsTable()
  renderChart()
  if (activeTab === 'compare') renderCommanderGrid()
  const activeCount = state.convoys.filter((c) => c.assigned_sector && c.used > 0).length
  $('truck-summary').textContent = `${activeCount} active`
}

async function handleRoadClick(road) {
  if (!blockMode && !road.manual_blocked) {
    showBanner(`To close or reopen <strong>${road.name}</strong>, click <strong>Close a Road</strong> first (or use the Trucks &amp; Roads tab).`, true, 3500)
    return
  }
  try {
    worstRoadId = null
    state = await api(`/api/road/${road.id}/toggle`, { method: 'POST' })
    renderAll()
  } catch (err) {
    showBanner(`Could not update road: ${err.message}`)
  }
}

function openWhyModal(sectorId) {
  const exp = state.explanations[sectorId]
  if (!exp) return
  $('why-title').textContent = exp.sector_name
  const list = (items) =>
    items.length ? `<ul>${items.map((x) => `<li>• ${x}</li>`).join('')}</ul>` : '<p class="muted">None.</p>'

  $('why-body').innerHTML = `
    <div class="why-box good">
      <h4>Why it got supplies</h4>
      ${list(exp.why_got)}
    </div>
    <div class="why-box warn">
      <h4>Why it couldn't get more</h4>
      ${list(exp.why_denied)}
    </div>
    <div class="why-box bad">
      <h4>Who would lose if we sent more here</h4>
      ${list(exp.who_loses)}
    </div>
    <div class="why-box">
      <h4>Quick numbers</h4>
      <ul>
        <li>• Sent now: Medical <strong>${exp.allocated.medical}</strong>, Water <strong>${exp.allocated.water}</strong>, Power <strong>${exp.allocated.power}</strong></li>
        <li>• Time until empty: <strong>${fmtClock(exp.min_collapse_without)}</strong> without help → <strong>${fmtClock(exp.min_collapse_with)}</strong> with this delivery</li>
        <li>• Road: ${exp.reachable ? `Open (~${exp.travel_time}h drive)` : 'No open road right now'}</li>
      </ul>
    </div>
  `
  $('why-modal').classList.remove('hidden')
}

function buildHumanReportHtml(report) {
  const esc = (v) => String(v ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
  const ev = report.engine_vs_baseline_24h || {}
  const saved = Number(ev.unmet_saved || 0)

  const convoyRows = (report.convoys || []).map((c) => {
    const active = c.assigned_sector && c.used > 0
    return `<tr>
      <td><strong>${esc(c.name)}</strong><br><small>${esc(humanRole(c.role))}</small></td>
      <td>${active ? `${esc(c.sector_name)} (~${c.eta_hours}h drive)` : 'Waiting at warehouse'}</td>
      <td>${c.used} / ${c.capacity} boxes</td>
      <td>${active ? `Medical ${c.cargo.medical} · Water ${c.cargo.water} · Power ${c.cargo.power}` : '—'}</td>
    </tr>`
  }).join('')

  const sectorRows = Object.values(report.sector_explanations || {}).map((s) => {
    const why = (s.why_got && s.why_got[0]) || (s.why_denied && s.why_denied[0]) || '—'
    return `<tr>
      <td><strong>${esc(s.sector_name)}</strong></td>
      <td>${s.reachable ? `${s.min_collapse_without}h → ${s.min_collapse_with}h` : 'No open road'}</td>
      <td>Med ${s.allocated.medical} · Water ${s.allocated.water} · Power ${s.allocated.power}</td>
      <td>${esc(why)}</td>
    </tr>`
  }).join('')

  const logs = (report.recent_log || []).slice(0, 10).map((l) => `<li><strong>Hour ${l.hour}:</strong> ${esc(l.message)}</li>`).join('')

  return `<!doctype html><html lang="en"><head><meta charset="utf-8" /><title>Lifeline Report — Hour ${report.hour}</title>
<style>
  body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:#1a1d1a;background:#f6f6f4;margin:0;padding:32px;line-height:1.5}
  .sheet{max-width:820px;margin:0 auto;background:#fff;border:1px solid #e4e4df;border-radius:10px;padding:32px 36px}
  header{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid #166534;padding-bottom:14px;margin-bottom:22px}
  h1{margin:0;font-size:22px;color:#166534}h2{font-size:15px;margin:22px 0 8px;border-bottom:1px solid #e4e4df;padding-bottom:5px}
  .cards{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.card{background:#fafaf8;border:1px solid #e4e4df;border-radius:8px;padding:12px}
  .lbl{font-size:11px;color:#626862;text-transform:uppercase}.val{font-size:19px;font-weight:700;margin-top:2px;color:#166534}
  .callout{background:#fbf5e6;border:1px solid #e9d59c;color:#5a3a08;border-radius:8px;padding:11px 14px;font-size:13.5px}
  table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:9px 10px;border-bottom:1px solid #e4e4df;vertical-align:top}
  th{font-size:11.5px;color:#626862;text-transform:uppercase;background:#fafaf8}ul{padding-left:18px;font-size:13px}
  @media print{body{background:#fff;padding:0}.sheet{border:none}.no-print{display:none}}
</style></head><body><div class="sheet">
<header><div><h1>Lifeline — Supply Dispatch Report</h1><div style="font-size:13px;color:#626862">Hour ${report.hour} · Saved ${esc(new Date().toLocaleString())}</div></div>
<button class="no-print" onclick="window.print()" style="padding:7px 14px;border:1px solid #166534;background:#166534;color:#fff;border-radius:6px;font-weight:600;cursor:pointer">Print / Save PDF</button></header>
<div class="cards">
  <div class="card"><div class="lbl">Warehouse Left</div><div class="val" style="font-size:14px;color:#1a1d1a">${report.depot_stock.medical} Med · ${report.depot_stock.water} Water · ${report.depot_stock.power} Power</div></div>
  <div class="card"><div class="lbl">Missing (Next 24h)</div><div class="val">${ev.engine_unmet}</div><div style="font-size:12px;color:#626862">vs ${ev.baseline_unmet} equal split</div></div>
  <div class="card"><div class="lbl">Saved vs Equal Split</div><div class="val">${saved >= 0 ? '+' : ''}${saved}</div><div style="font-size:12px;color:#626862">${ev.baseline_critical_sector_hours - ev.engine_critical_sector_hours} fewer dry hours</div></div>
</div>
<h2>Weakest Road Note</h2><div class="callout">${esc(report.breaking_point?.recommendation || 'All roads open.')}</div>
<h2>Delivery Vehicles</h2><table><thead><tr><th>Vehicle</th><th>Destination</th><th>Load</th><th>Supplies</th></tr></thead><tbody>${convoyRows}</tbody></table>
<h2>Area Summary</h2><table><thead><tr><th>Area</th><th>Runs Out</th><th>Sent Now</th><th>Why</th></tr></thead><tbody>${sectorRows}</tbody></table>
<h2>Recent Updates</h2><ul>${logs}</ul>
</div></body></html>`
}

function bindEvents() {
  document.querySelectorAll('.tab').forEach((btn) => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab))
  })

  $('btn-step').onclick = async () => {
    worstRoadId = null
    state = await api('/api/step', { method: 'POST' })
    renderAll()
  }

  $('btn-auto').onclick = () => {
    const btn = $('btn-auto')
    if (autoTimer) {
      clearInterval(autoTimer)
      autoTimer = null
      btn.classList.remove('active')
      btn.textContent = 'Auto Play'
    } else {
      btn.classList.add('active')
      btn.textContent = 'Pause'
      autoTimer = setInterval(async () => {
        worstRoadId = null
        state = await api('/api/step', { method: 'POST' })
        renderAll()
      }, 2400)
    }
  }

  $('btn-threat').onclick = async () => {
    worstRoadId = null
    state = await api('/api/threat/spawn', { method: 'POST' })
    renderAll()
  }

  $('btn-block-mode').onclick = () => {
    blockMode = !blockMode
    $('btn-block-mode').classList.toggle('active', blockMode)
    $('map-hint').classList.toggle('hidden', !blockMode)
  }

  $('btn-breaking').onclick = async () => {
    try {
      const bp = await api('/api/breaking-point')
      if (bp.worst_road) {
        worstRoadId = bp.worst_road.road_id
        renderMap()
        showBanner(
          `<span><strong>Weakest Road:</strong> ${bp.recommendation}</span>
           <button class="btn btn-sm" onclick="window.dismissWorst()">Dismiss</button>`
        )
      }
    } catch (err) {
      showBanner(`Error: ${err.message}`)
    }
  }

  window.dismissWorst = () => {
    worstRoadId = null
    hideBanner()
    renderMap()
  }

  $('slider-fairness').addEventListener('input', (e) => {
    $('fairness-val').textContent = fairnessLabel(Number(e.target.value))
  })
  $('slider-fairness').addEventListener('change', async (e) => {
    state = await api('/api/fairness', {
      method: 'POST',
      body: JSON.stringify({ fairness: Number(e.target.value) }),
    })
    renderAll()
  })

  $('btn-export').onclick = async () => {
    try {
      const report = await api('/api/report')
      const blob = new Blob([buildHumanReportHtml(report)], { type: 'text/html;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `lifeline-report-hour${state.hour}.html`
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(url)
      showBanner(`Saved <strong>${a.download}</strong> — open it in your browser to read or print to PDF.`, true, 4000)
    } catch (err) {
      showBanner(`Could not save report: ${err.message}`)
    }
  }

  $('btn-reset').onclick = async () => {
    if (autoTimer) {
      clearInterval(autoTimer)
      autoTimer = null
      $('btn-auto').classList.remove('active')
      $('btn-auto').textContent = 'Auto Play'
    }
    blockMode = false
    $('btn-block-mode').classList.remove('active')
    worstRoadId = null
    hideBanner()
    cmdAlloc = {}
    state = await api('/api/reset', { method: 'POST' })
    $('cmd-result').classList.add('hidden')
    renderAll()
  }

  // Try Yourself controls
  $('btn-cmd-clear').onclick = () => {
    for (const s of state.sectors) cmdAlloc[s.id] = { medical: 0, water: 0, power: 0 }
    renderCommanderGrid()
    $('cmd-result').classList.add('hidden')
  }

  $('btn-cmd-equal').onclick = () => {
    const n = state.sectors.length
    const capPer = Math.floor(state.convoys.reduce((a, c) => a + c.capacity, 0) / n / 5) * 5
    for (const s of state.sectors) {
      const m = Math.min(Math.floor(state.depot.stock.medical / n / 5) * 5, 10)
      const w = Math.min(Math.floor(state.depot.stock.water / n / 5) * 5, Math.max(0, capPer - m - 5))
      const p = Math.min(Math.floor(state.depot.stock.power / n / 5) * 5, Math.max(0, capPer - m - w))
      cmdAlloc[s.id] = { medical: m, water: w, power: p }
    }
    renderCommanderGrid()
  }

  $('btn-cmd-eval').onclick = async () => {
    const box = $('cmd-result')
    try {
      const res = await api('/api/commander/evaluate', {
        method: 'POST',
        body: JSON.stringify({ allocations: cmdAlloc }),
      })
      box.classList.remove('hidden')
      box.innerHTML = `
        <div class="cmd-verdict">${res.verdict}</div>
        <div class="cmp-cards">
          <div class="cmp-card"><div class="lbl">Your Plan</div><div class="big" style="color:#38bdf8">${res.commander.total_unmet}</div><div class="muted">missing (24h)</div></div>
          <div class="cmp-card"><div class="lbl">Lifeline Plan</div><div class="big" style="color:#4ade80">${res.engine.total_unmet}</div><div class="muted">missing (24h)</div></div>
          <div class="cmp-card"><div class="lbl">Equal Split</div><div class="big" style="color:#fb7185">${res.baseline.total_unmet}</div><div class="muted">missing (24h)</div></div>
        </div>
      `
    } catch (err) {
      box.classList.remove('hidden')
      box.innerHTML = `<div class="cmd-verdict" style="color:#fb7185">Please adjust sliders: ${err.message}</div>`
    }
  }

  document.querySelectorAll('[data-close]').forEach((el) => {
    el.addEventListener('click', () => $(el.dataset.close).classList.add('hidden'))
  })
}

async function init() {
  bindEvents()
  try {
    state = await api('/api/state')
    renderAll()
  } catch (err) {
    showBanner(`Could not connect to server: ${err.message}`)
  }
}

init()
