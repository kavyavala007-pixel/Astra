const API_BASE = import.meta.env.VITE_API_BASE_URL ?? ''

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers ?? {}),
    },
    ...options,
  })
  if (!response.ok) {
    let detail = `HTTP ${response.status}`
    try {
      const body = await response.json()
      if (body?.detail) {
        detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
      }
    } catch {
      // Keep status text fallback
    }
    throw new Error(`${path} failed: ${detail}`)
  }
  return response.json()
}

export const fetchHealth = () => request('/api/health')

export const fetchSectors = () => request('/api/sectors')
export const fetchPopulationEstimates = () => request('/api/population-estimates')
export const fetchSectorNeeds = () => request('/api/sector-needs')

export const fetchIncidents = () => request('/api/incidents')
export const updateIncident = (id, payload) =>
  request(`/api/incidents/${encodeURIComponent(id)}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })

export const fetchResources = () => request('/api/resources')
export const fetchAllocations = () => request('/api/allocations')
export const fetchDeliveries = () => request('/api/deliveries')
export const fetchScenarios = () => request('/api/scenarios')

export const fetchDecisions = (limit = 20) => request(`/api/decisions?limit=${limit}`)
export const createDecision = (payload) =>
  request('/api/decisions', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
