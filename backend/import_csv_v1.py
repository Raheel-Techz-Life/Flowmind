"""
import_csv_v1.py — Clean a legacy v1 CSV export (7 columns: timestamp,
participant_id, keystrokes, scroll_speed, mouse_idle_time, tab_switches,
tab_active) and import it into activity_logs.

The v1 schema predates the 12 v2 signals (tab_switch_rate, scroll_entropy,
etc.) — those columns are filled with safe defaults so train_model.py can
still consume these rows without crashing. hour_of_day is derived from the
real timestamp instead of defaulting to 0, since that's free information.

Usage:
  cd backend
  python import_csv_v1.py "C:\\Users\\ADMIN\\Downloads\\flowmind-all-2026-06-20.csv"
"""
import sys
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent
DB_PATH = BACKEND_DIR / "flowmind.db"

# Defaults for v2/v3 columns this CSV doesn't have.
# tab_switch_rate and idle_ratio are NOT here — they're derived per-row in
# clean() from columns we do have, since the formulas are exact/approximable.
V2_DEFAULTS = {
    "session_type": "normal",
    "scroll_entropy": 0.0,
    "dwell_time_mean": 0.0,
    "dwell_variance": 0.0,
    "back_nav_rate": 0.0,
    "click_burst_count": 0,
    "copy_paste_rate": 0.0,
    "domain_type": "general",
    "session_length_min": 0.0,
    "domain_diversity": 0,
    "stress_score": None,
    "pattern": None,
}


def clean(df: pd.DataFrame) -> pd.DataFrame:
    n0 = len(df)
    print(f"Loaded {n0} raw rows")

    # 1. Drop debug/test participants
    is_test = df["participant_id"].astype(str).str.upper().str.startswith("DEBUG_TEST") \
        | (df["participant_id"].astype(str).str.upper() == "ANON_TEST1234")
    df = df[~is_test].copy()
    print(f"Dropped {is_test.sum()} debug/test rows -> {len(df)} remaining")

    # 2. Normalize participant_id casing (anon_X and ANON_X are the same participant)
    df["participant_id"] = df["participant_id"].astype(str).str.upper()

    # 3. Parse timestamp, drop unparseable rows
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    bad_ts = df["timestamp"].isna()
    if bad_ts.any():
        print(f"Dropped {bad_ts.sum()} rows with unparseable timestamp")
        df = df[~bad_ts].copy()

    # 4. Drop exact duplicates (same participant + same timestamp)
    before = len(df)
    df = df.drop_duplicates(subset=["participant_id", "timestamp"], keep="first")
    print(f"Dropped {before - len(df)} duplicate rows -> {len(df)} remaining")

    # 5. Type coercion + clip invalid negative values to 0
    df["keystrokes"] = pd.to_numeric(df["keystrokes"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    df["scroll_speed"] = pd.to_numeric(df["scroll_speed"], errors="coerce").fillna(0.0).clip(lower=0.0)
    df["mouse_idle_time"] = pd.to_numeric(df["mouse_idle_time"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    df["tab_switches"] = pd.to_numeric(df["tab_switches"], errors="coerce").fillna(0).clip(lower=0).astype(int)
    df["tab_active"] = df["tab_active"].astype(str).str.lower().map({"true": True, "false": False}).fillna(True)

    # 6. Derive hour_of_day from the real timestamp (free signal, better than defaulting to 0)
    df["hour_of_day"] = df["timestamp"].dt.hour

    # 6b. Derive idle_ratio from mouse_idle_time — exact formula from the v2 spec:
    #     idle_ratio = (mouse_idle_time / 5) * 100, capped at 100
    df["idle_ratio"] = (df["mouse_idle_time"] / 5 * 100).clip(upper=100)

    # 6c. Derive tab_switch_rate from tab_switches — scales the 5s-interval count
    #     to a per-minute rate (12 intervals per minute). An approximation, not
    #     exact (no true 60s window here), but far better than a flat 0.
    df["tab_switch_rate"] = df["tab_switches"] * 12

    # 7. Sort chronologically (train_model.py relies on time order for rolling windows)
    df = df.sort_values("timestamp").reset_index(drop=True)

    # 8. created_at + timestamp as ISO string (matches existing schema convention)
    df["created_at"] = df["timestamp"].dt.tz_localize(None)
    df["timestamp"] = df["timestamp"].dt.tz_localize(None).apply(lambda t: t.isoformat() + "Z")

    print(f"\nFinal clean dataset: {len(df)} rows ({n0 - len(df)} removed total)")
    print(f"Participants: {sorted(df['participant_id'].unique().tolist())}")
    return df


def import_to_db(df: pd.DataFrame):
    for col, default in V2_DEFAULTS.items():
        df[col] = default

    cols = [
        "keystrokes", "scroll_speed", "mouse_idle_time", "tab_switches", "tab_active",
        "timestamp", "created_at", "session_type", "participant_id",
        "tab_switch_rate", "scroll_entropy", "idle_ratio", "dwell_time_mean",
        "dwell_variance", "back_nav_rate", "click_burst_count", "copy_paste_rate",
        "domain_type", "hour_of_day", "session_length_min", "domain_diversity",
        "stress_score", "pattern",
    ]
    out = df[cols]

    conn = sqlite3.connect(str(DB_PATH))
    try:
        out.to_sql("activity_logs", conn, if_exists="append", index=False, chunksize=5000)
        conn.commit()
        total = conn.execute("SELECT COUNT(*) FROM activity_logs").fetchone()[0]
        print(f"\nInserted {len(out)} rows into activity_logs")
        print(f"Total rows in DB now: {total}")
    finally:
        conn.close()


def main():
    if len(sys.argv) < 2:
        print("Usage: python import_csv_v1.py <path-to-csv>")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    if not csv_path.exists():
        print(f"❌ File not found: {csv_path}")
        sys.exit(1)

    df = pd.read_csv(csv_path)
    df = clean(df)
    import_to_db(df)


if __name__ == "__main__":
    main()
