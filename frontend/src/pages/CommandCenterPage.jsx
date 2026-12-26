import CriticalAlerts from '../components/CriticalAlerts'
import IncidentSummary from '../components/IncidentSummary'
import RecentActivity from '../components/RecentActivity'
import ResourceOverview from '../components/ResourceOverview'
import SectorMapPanel from '../components/SectorMapPanel'

export default function CommandCenterPage({
  sectors,
  corridors,
  incidents,
  resources,
  alerts,
  activities,
  selectedSectorId,
  onSelectSector,
  onToggleAcknowledge,
  onNavigate,
  onInspectSectorIncidents,
  onFocusSectorOnMap,
}) {
  const unackCount = alerts.filter((a) => !a.acknowledged).length

  return (
    <div className="space-y-6">
      <IncidentSummary
        incidents={incidents}
        sectors={sectors}
        unacknowledgedAlerts={unackCount}
        onNavigate={onNavigate}
      />

      {/* Primary grid: Map + Critical Alerts */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <SectorMapPanel
            sectors={sectors}
            corridors={corridors}
            selectedSectorId={selectedSectorId}
            onSelectSector={onSelectSector}
            onInspectIncidents={onInspectSectorIncidents}
          />
        </div>
        <div>
          <CriticalAlerts
            alerts={alerts}
            onToggleAcknowledge={onToggleAcknowledge}
            onFocusSector={onFocusSectorOnMap}
            compact
          />
        </div>
      </div>

      {/* Secondary grid: Resources + Recent Activity */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <ResourceOverview
          resources={resources}
          compact
          onViewAll={() => onNavigate('resources')}
        />
        <RecentActivity
          activities={activities}
          onFocusSector={onFocusSectorOnMap}
        />
      </div>
    </div>
  )
}
