"""
Baaz Ki Nazar — Database Connection

SQLite connection management with automatic schema initialization.
"""

import sqlite3
import logging
from pathlib import Path
from typing import Optional
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages SQLite database connections, schema initialization, and integrity."""

    def __init__(self, db_path: str | Path, timeout: float = 30.0):
        self.db_path = str(db_path)
        self.timeout = timeout
        self._ensure_directory()
        self._init_schema()

    def _ensure_directory(self):
        """Ensure the database directory exists."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    def _init_schema(self):
        """Initialize database schema and ensure default reference integrity."""
        with self.get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS cameras (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    source_type TEXT NOT NULL DEFAULT 'webcam',
                    source_reference TEXT NOT NULL DEFAULT '0',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS safety_events (
                    id TEXT PRIMARY KEY,
                    camera_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'warning',
                    status TEXT NOT NULL DEFAULT 'active',
                    confidence REAL NOT NULL DEFAULT 0.0,
                    description TEXT NOT NULL DEFAULT '',
                    rule_id TEXT NOT NULL DEFAULT '',
                    evidence_path TEXT NOT NULL DEFAULT '',
                    first_seen_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    duration_seconds REAL NOT NULL DEFAULT 0.0,
                    review_status TEXT NOT NULL DEFAULT 'pending',
                    track_id INTEGER,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (camera_id) REFERENCES cameras(id)
                );

                CREATE TABLE IF NOT EXISTS safety_rules (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    description TEXT NOT NULL DEFAULT '',
                    min_confidence REAL NOT NULL DEFAULT 0.5,
                    min_duration REAL NOT NULL DEFAULT 2.0,
                    cooldown REAL NOT NULL DEFAULT 30.0,
                    severity TEXT NOT NULL DEFAULT 'warning',
                    configuration TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS event_reviews (
                    id TEXT PRIMARY KEY,
                    event_id TEXT NOT NULL,
                    reviewer_reference TEXT NOT NULL DEFAULT 'supervisor',
                    review_decision TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    reviewed_at TEXT NOT NULL,
                    FOREIGN KEY (event_id) REFERENCES safety_events(id)
                );

                CREATE INDEX IF NOT EXISTS idx_events_camera
                    ON safety_events(camera_id);
                CREATE INDEX IF NOT EXISTS idx_events_type
                    ON safety_events(event_type);
                CREATE INDEX IF NOT EXISTS idx_events_severity
                    ON safety_events(severity);
                CREATE INDEX IF NOT EXISTS idx_events_status
                    ON safety_events(status);
                CREATE INDEX IF NOT EXISTS idx_events_review
                    ON safety_events(review_status);
                CREATE INDEX IF NOT EXISTS idx_events_created
                    ON safety_events(created_at);
                CREATE INDEX IF NOT EXISTS idx_reviews_event
                    ON event_reviews(event_id);

                -- Auto-seed default camera to guarantee FK integrity across threads/tests
                INSERT OR IGNORE INTO cameras (id, name, source_type, source_reference, enabled, created_at)
                VALUES ('cam_default', 'Default Camera', 'webcam', '0', 1, datetime('now'));
            """)
            logger.info(f"Database initialized at {self.db_path}")

    @contextmanager
    def get_connection(self):
        """Get a hardened database connection with WAL mode and busy timeout."""
        conn = sqlite3.connect(self.db_path, timeout=self.timeout)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA busy_timeout=30000")
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def check_integrity(self) -> dict:
        """Verify database integrity and quick health checks."""
        with self.get_connection() as conn:
            integrity_row = conn.execute("PRAGMA integrity_check").fetchone()
            quick_check_row = conn.execute("PRAGMA quick_check").fetchone()
            fk_check_rows = conn.execute("PRAGMA foreign_key_check").fetchall()
            
            return {
                "integrity_check": integrity_row[0] if integrity_row else "unknown",
                "quick_check": quick_check_row[0] if quick_check_row else "unknown",
                "foreign_key_violations": len(fk_check_rows),
                "is_healthy": (
                    integrity_row and integrity_row[0] == "ok" and len(fk_check_rows) == 0
                ),
            }

    def backup(self, destination_path: str | Path) -> bool:
        """Create a consistent online backup using SQLite backup API."""
        dest_path = Path(destination_path)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with sqlite3.connect(self.db_path) as src_conn:
                with sqlite3.connect(str(dest_path)) as dest_conn:
                    src_conn.backup(dest_conn)
            logger.info(f"Database successfully backed up to {dest_path}")
            return True
        except Exception as e:
            logger.error(f"Database backup failed: {e}")
            return False

    def optimize(self):
        """Run SQLite optimize and analyze for query planner efficiency."""
        with self.get_connection() as conn:
            conn.execute("PRAGMA optimize")
            conn.execute("ANALYZE")
            logger.info("Database optimization complete")


# Singleton instance
_db: Optional[DatabaseConnection] = None


def get_database(db_path: Optional[str | Path] = None) -> DatabaseConnection:
    """Get or create the database connection singleton."""
    global _db
    if _db is None:
        if db_path is None:
            from config.settings import get_settings
            db_path = get_settings().database_path
        _db = DatabaseConnection(db_path)
    return _db
