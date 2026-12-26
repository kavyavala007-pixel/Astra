-- CRISISIQ Relational SQLite Schema (v0.2.0)

CREATE TABLE IF NOT EXISTS system_metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sectors (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    zone TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('critical', 'high', 'moderate', 'low')),
    status TEXT NOT NULL,
    x REAL NOT NULL CHECK (x >= 0 AND x <= 100),
    y REAL NOT NULL CHECK (y >= 0 AND y <= 100),
    radius REAL NOT NULL CHECK (radius > 0 AND radius <= 40),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS population_estimates (
    id TEXT PRIMARY KEY,
    sector_id TEXT NOT NULL,
    total_population INTEGER NOT NULL CHECK (total_population >= 0),
    displaced_estimate INTEGER NOT NULL DEFAULT 0 CHECK (displaced_estimate >= 0),
    vulnerable_estimate INTEGER NOT NULL DEFAULT 0 CHECK (vulnerable_estimate >= 0),
    confidence TEXT NOT NULL DEFAULT 'medium' CHECK (confidence IN ('low', 'medium', 'high')),
    source TEXT NOT NULL DEFAULT 'manual',
    recorded_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (sector_id) REFERENCES sectors(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS incidents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    sector_id TEXT NOT NULL,
    type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('critical', 'high', 'moderate', 'low')),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'monitoring', 'resolved')),
    affected INTEGER NOT NULL DEFAULT 0 CHECK (affected >= 0),
    priority_score REAL NOT NULL DEFAULT 50 CHECK (priority_score >= 0 AND priority_score <= 100),
    assigned_team TEXT NOT NULL DEFAULT 'Unassigned',
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (sector_id) REFERENCES sectors(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS sector_needs (
    id TEXT PRIMARY KEY,
    sector_id TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    quantity_needed INTEGER NOT NULL CHECK (quantity_needed >= 0),
    quantity_fulfilled INTEGER NOT NULL DEFAULT 0 CHECK (quantity_fulfilled >= 0),
    urgency TEXT NOT NULL CHECK (urgency IN ('critical', 'high', 'moderate', 'low')),
    unit TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (sector_id) REFERENCES sectors(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS resource_inventory (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    total INTEGER NOT NULL CHECK (total >= 0),
    deployed INTEGER NOT NULL DEFAULT 0 CHECK (deployed >= 0),
    available INTEGER NOT NULL CHECK (available >= 0),
    unit TEXT NOT NULL,
    depot TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('optimal', 'watch', 'constrained')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK (deployed + available = total)
);

CREATE TABLE IF NOT EXISTS allocations (
    id TEXT PRIMARY KEY,
    resource_id TEXT NOT NULL,
    sector_id TEXT NOT NULL,
    incident_id TEXT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    status TEXT NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'dispatched', 'delivered', 'cancelled')),
    allocated_by TEXT NOT NULL DEFAULT 'system',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (resource_id) REFERENCES resource_inventory(id) ON DELETE RESTRICT,
    FOREIGN KEY (sector_id) REFERENCES sectors(id) ON DELETE RESTRICT,
    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS deliveries (
    id TEXT PRIMARY KEY,
    allocation_id TEXT NOT NULL,
    vehicle_id TEXT NOT NULL,
    origin_depot TEXT NOT NULL,
    destination_sector_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'in_transit', 'delayed', 'delivered', 'cancelled')),
    eta_minutes INTEGER CHECK (eta_minutes IS NULL OR eta_minutes >= 0),
    dispatched_at TEXT,
    delivered_at TEXT,
    notes TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (allocation_id) REFERENCES allocations(id) ON DELETE CASCADE,
    FOREIGN KEY (destination_sector_id) REFERENCES sectors(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS simulation_scenarios (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    severity_multiplier REAL NOT NULL DEFAULT 1.0 CHECK (severity_multiplier > 0 AND severity_multiplier <= 10.0),
    blocked_corridors TEXT NOT NULL DEFAULT '[]',
    parameters_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'ready', 'running', 'completed')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS decision_history (
    id TEXT PRIMARY KEY,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    sector_id TEXT,
    level TEXT NOT NULL DEFAULT 'info' CHECK (level IN ('critical', 'high', 'info', 'ok')),
    details TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_incidents_sector ON incidents(sector_id);
CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status);
CREATE INDEX IF NOT EXISTS idx_population_sector ON population_estimates(sector_id);
CREATE INDEX IF NOT EXISTS idx_sector_needs_sector ON sector_needs(sector_id);
CREATE INDEX IF NOT EXISTS idx_allocations_sector ON allocations(sector_id);
CREATE INDEX IF NOT EXISTS idx_allocations_resource ON allocations(resource_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_allocation ON deliveries(allocation_id);
CREATE INDEX IF NOT EXISTS idx_decisions_created ON decision_history(created_at DESC);
