import { useCallback, useEffect, useMemo, useState } from 'react'
import Sidebar from './components/Sidebar'
import StatusBar from './components/StatusBar'
import { SECTOR_CORRIDORS } from './data/sampleData'
import AlertsPage from './pages/AlertsPage'
import CommandCenterPage from './pages/CommandCenterPage'
import IncidentsPage from './pages/IncidentsPage'
import ResourcesPage from './pages/ResourcesPage'
import SectorMapPage from './pages/SectorMapPage'
import SystemStatusPage from './pages/SystemStatusPage'
import {
  createDecision,
  fetchAllocations,
  fetchDecisions,
  fetchDeliveries,
  fetchHealth,
  fetchIncidents,
  fetchPopulationEstimates,
  fetchResources,
  fetchScenarios,
  fetchSectorNeeds,
  fetchSectors,
  updateIncident,
} from './services/api'

function formatTimestamp(ts) {
  if (!ts) return '—'
  if (ts.includes('T')) return ts.slice(11, 16)
  if (ts.length >= 16) return ts.slice(11, 16)
  return ts
}

export default function App() {
  const [activeView, setActiveView] = useState('overview')
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  // Live backend state
  const [health, setHealth] = useState(null)
  const [apiError, setApiError] = useState(null)
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [loadingData, setLoadingData] = useState(true)

  const [rawSectors, setRawSectors] = useState([])
  const [populationEstimates, setPopulationEstimates] = useState([])
  const [sectorNeeds, setSectorNeeds] = useState([])
  const [rawIncidents, setRawIncidents] = useState([])
  const [resources, setResources] = useState([])
  const [allocations, setAllocations] = useState([])
  const [deliveries, setDeliveries] = useState([])
  const [scenarios, setScenarios] = useState([])
  const [decisions, setDecisions] = useState([])

  const [selectedSectorId, setSelectedSectorId] = useState(null)
  const [incidentSectorFilter, setIncidentSectorFilter] = useState(null)

  const loadAllData = useCallback(async () => {
    setIsRefreshing(true)
    try {
      const [
        healthRes,
        sectorsRes,
        popRes,
        needsRes,
        incidentsRes,
        resourcesRes,
        allocsRes,
        deliveriesRes,
        scenariosRes,
        decisionsRes,
      ] = await Promise.all([
        fetchHealth(),
        fetchSectors(),
        fetchPopulationEstimates(),
        fetchSectorNeeds(),
        fetchIncidents(),
        fetchResources(),
        fetchAllocations(),
        fetchDeliveries(),
        fetchScenarios(),
        fetchDecisions(25),
      ])

      setHealth(healthRes)
      setRawSectors(sectorsRes)
      setPopulationEstimates(popRes)
      setSectorNeeds(needsRes)
      setRawIncidents(incidentsRes)
      setResources(resourcesRes)
      setAllocations(allocsRes)
      setDeliveries(deliveriesRes)
      setScenarios(scenariosRes)
      setDecisions(decisionsRes)
      setSelectedSectorId((prev) => prev ?? sectorsRes[0]?.id ?? null)
      setApiError(null)
    } catch (err) {
      setHealth(null)
      setApiError(err.message)
    } finally {
      setIsRefreshing(false)
      setLoadingData(false)
    }
  }, [])

  useEffect(() => {
    loadAllData()
  }, [loadAllData])

  // Derive enriched sectors from live API tables
  const sectors = useMemo(() => {
    return rawSectors.map((sec) => {
      const pop = populationEstimates.find((p) => p.sector_id === sec.id)
      const secIncidents = rawIncidents.filter(
        (i) => i.sector_id === sec.id && i.status !== 'resolved'
      )
      const distinctTeams = new Set(secIncidents.map((i) => i.assigned_team))
      const gaps = sectorNeeds
        .filter((n) => n.sector_id === sec.id && n.quantity_needed > n.quantity_fulfilled)
        .map(
          (n) =>
            `${n.resource_type} (-${n.quantity_needed - n.quantity_fulfilled} ${n.unit})`
        )
      return {
        ...sec,
        population: pop?.total_population ?? 0,
        activeIncidents: secIncidents.length,
        teamsAssigned: distinctTeams.size,
        resourceGap: gaps.length > 0 ? gaps.join(', ') : 'Adequate (no open deficit)',
      }
    })
  }, [rawSectors, populationEstimates, rawIncidents, sectorNeeds])

  const sectorNameMap = useMemo(
    () => Object.fromEntries(rawSectors.map((s) => [s.id, s.name])),
    [rawSectors]
  )

  const incidents = useMemo(() => {
    return rawIncidents.map((inc) => ({
      ...inc,
      sectorId: inc.sector_id,
      sectorName: sectorNameMap[inc.sector_id] ?? inc.sector_id,
      priorityScore: inc.priority_score,
      assignedTeam: inc.assigned_team,
      updatedAt: `${formatTimestamp(inc.updated_at)} UTC`,
    }))
  }, [rawIncidents, sectorNameMap])

  // Track alert acknowledgements persisted in decision_history
  const acknowledgedAlertIds = useMemo(() => {
    const ackSet = new Set()
    // decisions come newest-first; apply oldest-first so latest action wins
    const ordered = [...decisions].reverse()
    for (const d of ordered) {
      if (d.entity_type === 'alert') {
        if (d.action.startsWith('Acknowledged alert')) {
          ackSet.add(d.entity_id)
        } else if (d.action.startsWith('Reopened alert')) {
          ackSet.delete(d.entity_id)
        }
      }
    }
    return ackSet
  }, [decisions])

  // Derive live alerts from critical/high incidents and unfulfilled sector needs
  const alerts = useMemo(() => {
    const list = []
    for (const inc of incidents) {
      if (inc.status !== 'resolved' && (inc.severity === 'critical' || inc.severity === 'high')) {
        const alertId = `ALT-${inc.id}`
        list.push({
          id: alertId,
          severity: inc.severity,
          title: inc.title,
          sectorId: inc.sectorId,
          sectorName: inc.sectorName,
          message: inc.summary || `Active ${inc.type} incident assigned to ${inc.assignedTeam}.`,
          time: inc.updatedAt,
          acknowledged: acknowledgedAlertIds.has(alertId),
        })
      }
    }
    for (const need of sectorNeeds) {
      const deficit = need.quantity_needed - need.quantity_fulfilled
      if (deficit > 0 && (need.urgency === 'critical' || need.urgency === 'high')) {
        const alertId = `ALT-${need.id}`
        list.push({
          id: alertId,
          severity: need.urgency,
          title: `Shortage: ${need.resource_type}`,
          sectorId: need.sector_id,
          sectorName: sectorNameMap[need.sector_id] ?? need.sector_id,
          message: `${deficit} ${need.unit} unfulfilled (${need.quantity_fulfilled}/${need.quantity_needed} met).`,
          time: `${formatTimestamp(need.updated_at)} UTC`,
          acknowledged: acknowledgedAlertIds.has(alertId),
        })
      }
    }
    return list
  }, [incidents, sectorNeeds, sectorNameMap, acknowledgedAlertIds])

  const activities = useMemo(() => {
    return decisions.map((d) => ({
      id: d.id,
      time: formatTimestamp(d.created_at),
      actor: d.actor,
      action: d.action,
      sector: d.sector_id ?? 'SYS',
      level: d.level,
    }))
  }, [decisions])

  const handleToggleAcknowledge = async (alertId) => {
    const target = alerts.find((a) => a.id === alertId)
    if (!target) return
    const nextAck = !target.acknowledged
    try {
      await createDecision({
        actor: 'EOC Operator',
        action: `${nextAck ? 'Acknowledged alert' : 'Reopened alert'}: ${target.title}`,
        entity_type: 'alert',
        entity_id: alertId,
        sector_id: target.sectorId,
        level: nextAck ? 'ok' : 'high',
      })
      const latestDecisions = await fetchDecisions(25)
      setDecisions(latestDecisions)
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleUpdateIncidentStatus = async (incidentId, nextStatus) => {
    try {
      await updateIncident(incidentId, { status: nextStatus })
      const [latestIncidents, latestDecisions] = await Promise.all([
        fetchIncidents(),
        fetchDecisions(25),
      ])
      setRawIncidents(latestIncidents)
      setDecisions(latestDecisions)
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleInspectSectorIncidents = (sectorId) => {
    setIncidentSectorFilter(sectorId)
    setActiveView('incidents')
  }

  const handleFocusSectorOnMap = (sectorId) => {
    setSelectedSectorId(sectorId)
    setActiveView('map')
  }

  const unacknowledgedCount = alerts.filter((a) => !a.acknowledged).length
  const activeIncidentCount = incidents.filter((i) => i.status !== 'resolved').length

  return (
    <div className="min-h-screen bg-[#060b11] text-slate-100">
      <Sidebar
        activeView={activeView}
        onSelectView={setActiveView}
        isOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
        unacknowledgedCount={unacknowledgedCount}
        activeIncidentCount={activeIncidentCount}
        apiConnected={health?.status === 'ok'}
      />

      <div className="lg:pl-64 flex min-h-screen flex-col">
        <StatusBar
          activeView={activeView}
          onOpenMenu={() => setMobileMenuOpen(true)}
          health={health}
          apiError={apiError}
          isRefreshing={isRefreshing}
          onRefreshHealth={loadAllData}
          onOpenStatus={() => setActiveView('status')}
        />

        <main className="flex-1 px-4 py-5 sm:px-6 lg:px-8 max-w-[1600px] w-full mx-auto space-y-5">
          {apiError && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-rose-500/35 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-200">
              <span>Live API error: {apiError}</span>
              <button
                type="button"
                onClick={loadAllData}
                className="font-semibold underline underline-offset-2 hover:text-white"
              >
                Retry sync
              </button>
            </div>
          )}

          {loadingData ? (
            <div className="rounded-xl border border-slate-800 bg-[#0b141e] p-8 text-center text-sm text-slate-400">
              Loading live CRISISIQ data from FastAPI &amp; SQLite…
            </div>
          ) : (
            <>
              {activeView === 'overview' && (
                <CommandCenterPage
                  sectors={sectors}
                  corridors={SECTOR_CORRIDORS}
                  incidents={incidents}
                  resources={resources}
                  alerts={alerts}
                  activities={activities}
                  selectedSectorId={selectedSectorId}
                  onSelectSector={setSelectedSectorId}
                  onToggleAcknowledge={handleToggleAcknowledge}
                  onNavigate={setActiveView}
                  onInspectSectorIncidents={handleInspectSectorIncidents}
                  onFocusSectorOnMap={handleFocusSectorOnMap}
                />
              )}

              {activeView === 'incidents' && (
                <IncidentsPage
                  incidents={incidents}
                  sectorFilter={incidentSectorFilter}
                  onClearSectorFilter={() => setIncidentSectorFilter(null)}
                  onUpdateStatus={handleUpdateIncidentStatus}
                  onFocusSectorOnMap={handleFocusSectorOnMap}
                />
              )}

              {activeView === 'map' && (
                <SectorMapPage
                  sectors={sectors}
                  corridors={SECTOR_CORRIDORS}
                  selectedSectorId={selectedSectorId}
                  onSelectSector={setSelectedSectorId}
                  onInspectIncidents={handleInspectSectorIncidents}
                />
              )}

              {activeView === 'resources' && (
                <ResourcesPage resources={resources} />
              )}

              {activeView === 'alerts' && (
                <AlertsPage
                  alerts={alerts}
                  activities={activities}
                  onToggleAcknowledge={handleToggleAcknowledge}
                  onFocusSectorOnMap={handleFocusSectorOnMap}
                />
              )}

              {activeView === 'status' && (
                <SystemStatusPage
                  health={health}
                  apiError={apiError}
                  isRefreshing={isRefreshing}
                  onRefresh={loadAllData}
                  counts={{
                    sectors: sectors.length,
                    incidents: incidents.length,
                    resources: resources.length,
                    allocations: allocations.length,
                    deliveries: deliveries.length,
                    scenarios: scenarios.length,
                    decisions: decisions.length,
                  }}
                />
              )}
            </>
          )}
        </main>
      </div>
    </div>
  )
}
