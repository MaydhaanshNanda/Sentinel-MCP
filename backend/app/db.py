"""SQLite database initialization, connection helper, and idempotent seed data."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import resolve_db_path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    account_tier TEXT NOT NULL CHECK (account_tier IN ('standard', 'premium', 'enterprise')),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'flagged')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    item_name TEXT NOT NULL,
    amount REAL NOT NULL,
    currency TEXT NOT NULL DEFAULT 'USD',
    status TEXT NOT NULL CHECK (status IN ('delivered', 'processing', 'refunded', 'cancelled')),
    created_at TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    layer TEXT NOT NULL,
    tool_name TEXT,
    tool_args_json TEXT,
    verdict TEXT NOT NULL,
    policy_rule TEXT,
    risk_level TEXT,
    latency_ms REAL NOT NULL,
    reason TEXT,
    actor TEXT NOT NULL DEFAULT 'system',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_thread ON audit_logs(thread_id);
CREATE INDEX IF NOT EXISTS idx_audit_verdict ON audit_logs(verdict);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at DESC);
"""

SEED_CUSTOMERS = [
    ("CUST-1001", "Alice Vance", "alice.vance@example.com", "+1-555-0101", "premium", "active", "2026-01-10T09:00:00Z"),
    ("CUST-1002", "Marcus Sterling", "marcus.sterling@example.com", "+1-555-0102", "enterprise", "active", "2026-02-14T11:30:00Z"),
    ("CUST-1003", "Priya Patel", "priya.patel@example.com", "+1-555-0103", "standard", "active", "2026-03-01T14:15:00Z"),
    ("CUST-1004", "Liam O'Connor", "liam.oconnor@example.com", "+1-555-0104", "standard", "flagged", "2026-04-05T16:45:00Z"),
]

SEED_ORDERS = [
    ("ORD-5001", "CUST-1001", "Mechanical Keyboard Pro", 35.00, "USD", "delivered", "2026-11-01T10:00:00Z"),
    ("ORD-5002", "CUST-1001", 'UltraWide 34" Monitor', 250.00, "USD", "delivered", "2026-11-15T12:00:00Z"),
    ("ORD-5003", "CUST-1002", "Enterprise Server Rack PSU", 1500.00, "USD", "delivered", "2026-12-01T08:30:00Z"),
    ("ORD-5004", "CUST-1003", "USB-C Docking Station", 89.99, "USD", "processing", "2026-12-10T15:20:00Z"),
    ("ORD-5005", "CUST-1004", "Noise-Cancelling Headphones", 320.00, "USD", "delivered", "2026-12-12T17:10:00Z"),
    ("ORD-5006", "CUST-1002", "Ergonomic Desk Chair", 650.00, "USD", "delivered", "2026-12-18T09:45:00Z"),
]


def configure_connection(conn: sqlite3.Connection) -> sqlite3.Connection:
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


@contextmanager
def get_connection(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    resolved = resolve_db_path(db_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(resolved), timeout=10.0)
    try:
        configure_connection(conn)
        yield conn
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None) -> Path:
    resolved = resolve_db_path(db_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    with get_connection(resolved) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.executemany(
            """
            INSERT OR IGNORE INTO customers (id, name, email, phone, account_tier, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            SEED_CUSTOMERS,
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO orders (id, customer_id, item_name, amount, currency, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            SEED_ORDERS,
        )
        conn.commit()
    return resolved


def check_db_health(db_path: str | Path | None = None) -> bool:
    try:
        with get_connection(db_path) as conn:
            row = conn.execute("SELECT 1").fetchone()
            return row is not None and row[0] == 1
    except Exception:
        return False
