import CriticalAlerts from '../components/CriticalAlerts'
import RecentActivity from '../components/RecentActivity'

export default function AlertsPage({
  alerts,
  activities,
  onToggleAcknowledge,
  onFocusSectorOnMap,
}) {
  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
      <CriticalAlerts
        alerts={alerts}
        onToggleAcknowledge={onToggleAcknowledge}
        onFocusSector={onFocusSectorOnMap}
      />
      <RecentActivity
        activities={activities}
        onFocusSector={onFocusSectorOnMap}
      />
    </div>
  )
}
