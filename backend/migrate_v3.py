#!/usr/bin/env python3
"""
migrate_v3.py — FlowMind v3 schema migration
Adds v2 signals (if missing) + stress_score and pattern columns.
Safe to run multiple times: skips columns that already exist.
"""
import sqlite3
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
DB_PATH = BACKEND_DIR / "flowmind.db"

NEW_COLUMNS = [
    # v2 signals — safe to re-run; skipped if already present
    ("tab_switch_rate",    "REAL DEFAULT 0.0"),
    ("scroll_entropy",     "REAL DEFAULT 0.0"),
    ("idle_ratio",         "REAL DEFAULT 0.0"),
    ("dwell_time_mean",    "REAL DEFAULT 0.0"),
    ("dwell_variance",     "REAL DEFAULT 0.0"),
    ("back_nav_rate",      "REAL DEFAULT 0.0"),
    ("click_burst_count",  "INTEGER DEFAULT 0"),
    ("copy_paste_rate",    "REAL DEFAULT 0.0"),
    ("domain_type",        "TEXT DEFAULT 'general'"),
    ("hour_of_day",        "INTEGER DEFAULT 0"),
    ("session_length_min", "REAL DEFAULT 0.0"),
    ("domain_diversity",   "INTEGER DEFAULT 0"),
    # v3 — computed asynchronously after insert
    ("stress_score",       "REAL DEFAULT NULL"),
    ("pattern",            "TEXT DEFAULT NULL"),
]


def run_migration():
    if not DB_PATH.exists():
        print(f"⚠️  Database not found at {DB_PATH} — run the backend first to create it.")
        return

    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(activity_logs)")
    existing = {row[1] for row in cursor.fetchall()}

    added = []
    skipped = []

    for col_name, col_def in NEW_COLUMNS:
        if col_name in existing:
            skipped.append(col_name)
        else:
            cursor.execute(f"ALTER TABLE activity_logs ADD COLUMN {col_name} {col_def}")
            added.append(col_name)

    conn.commit()
    conn.close()

    if added:
        print(f"✅ Added {len(added)} column(s): {', '.join(added)}")
    if skipped:
        print(f"ℹ️  Skipped {len(skipped)} existing column(s): {', '.join(skipped)}")

    print("✅ Migration v3 complete.")


if __name__ == "__main__":
    run_migration()
