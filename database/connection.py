"""SQLite connection, schema initialization, and query helpers."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Any, Iterator

from backend.config import APP_VERSION, DATABASE_PATH

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or DATABASE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_db(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None, seed: bool = True) -> None:
    """Initialize SQLite with the schema and optional initial seed records."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_db(db_path) as conn:
        conn.executescript(schema_sql)
        conn.execute(
            """
            INSERT INTO system_metadata (key, value, updated_at)
            VALUES ('schema_version', ?, datetime('now'))
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """,
            (APP_VERSION,),
        )
    if seed:
        from database.seed import seed_if_empty

        seed_if_empty(db_path)


def check_db_health(db_path: Path | None = None) -> bool:
    """Return True if SQLite accepts queries."""
    try:
        with get_db(db_path) as conn:
            conn.execute("SELECT 1").fetchone()
        return True
    except sqlite3.Error:
        return False


def compute_resource_status(total: int, available: int) -> str:
    if total <= 0:
        return "constrained"
    ratio = available / total
    if ratio < 0.3:
        return "constrained"
    if ratio < 0.5:
        return "watch"
    return "optimal"


def record_decision(
    conn: sqlite3.Connection,
    *,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: str,
    sector_id: str | None = None,
    level: str = "info",
    details: str = "",
) -> dict[str, Any]:
    import uuid

    decision_id = f"DEC-{uuid.uuid4().hex[:8].upper()}"
    conn.execute(
        """
        INSERT INTO decision_history (id, actor, action, entity_type, entity_id, sector_id, level, details)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (decision_id, actor, action, entity_type, entity_id, sector_id, level, details),
    )
    row = conn.execute(
        "SELECT * FROM decision_history WHERE id = ?", (decision_id,)
    ).fetchone()
    return dict(row)
