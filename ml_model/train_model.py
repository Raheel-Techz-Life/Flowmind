"""
Flowmind ML Model Training Script v3
=====================================
Loads activity_logs from SQLite, engineers rolling time-window features,
labels rows using the same stress-score formula as /predict, then trains:
  - Model A: binary RandomForest  → model.pkl        (backward compat)
  - Model B: 4-class RandomForest → model_multiclass.pkl

Minimum 50 records required to train. Below that, prints a warning and
exits without overwriting any existing models.

Usage:
  cd ml_model
  python train_model.py
"""

import sqlite3
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

# ── Paths ────────────────────────────────────────────────────────────────────
SCRIPT_DIR    = Path(__file__).resolve().parent
DB_PATH       = SCRIPT_DIR / ".." / "backend" / "flowmind.db"
MODEL_BIN     = SCRIPT_DIR / "model.pkl"
MODEL_MC      = SCRIPT_DIR / "model_multiclass.pkl"

MIN_RECORDS   = 50   # warn and abort if below this

# ── Signal lists ─────────────────────────────────────────────────────────────
NUMERIC_SIGNALS = [
    "keystrokes", "scroll_speed", "mouse_idle_time", "tab_switches",
    "tab_switch_rate", "scroll_entropy", "idle_ratio", "dwell_time_mean",
    "dwell_variance", "back_nav_rate", "click_burst_count", "copy_paste_rate",
    "domain_diversity", "session_length_min",
]

# Rolling window sizes (records = 5-second intervals)
MICRO_W   = 6    # ~30 seconds
ROLLING_W = 60   # ~5 minutes
SESSION_W = 360  # ~30 minutes

# ── Stress scoring (mirrors main.py::calculate_stress_score) ─────────────────
def calculate_stress_score(row: dict) -> float:
    score = 0.0

    # HIGH WEIGHT
    score += min(row.get("rolling__tab_switch_rate__mean", 0) * 4, 20)
    score += min(row.get("rolling__scroll_entropy__mean", 0) * 1.5, 15)
    dwell = row.get("rolling__dwell_time_mean__mean", 0)
    score += max(0, 15 - (dwell / 8)) if dwell > 0 else 8
    score += min(row.get("rolling__click_burst_count__mean", 0) * 5, 10)
    score += min(row.get("rolling__domain_diversity__mean", 0) * 1.5, 10)

    # MEDIUM WEIGHT
    idle = row.get("rolling__idle_ratio__mean", 0)
    if idle > 80:
        score += 8
    elif idle > 50:
        score += 4
    else:
        score += idle * 0.05

    score += min(row.get("rolling__back_nav_rate__mean", 0) * 4, 8)

    domain_scores = {"social": 10, "news": 7, "entertainment": 5, "general": 0, "work": -5}
    score += domain_scores.get(row.get("domain_type", "general"), 0)

    # LOW / INVERSE
    score -= min(row.get("rolling__copy_paste_rate__mean", 0) * 1.5, 8)

    # SESSION TREND
    rolling_tsr = row.get("rolling__tab_switch_rate__mean", 0)
    session_tsr = row.get("session__tab_switch_rate__mean", 0)
    if session_tsr > 0:
        ratio = rolling_tsr / session_tsr
        if ratio > 1.5:
            score += 5
        elif ratio < 0.5:
            score -= 3

    # MICRO SPIKE
    if row.get("micro__click_burst_count__max", 0) >= 3:
        score += 8
    if row.get("micro__tab_switch_rate__max", 0) >= 6:
        score += 5

    # TIME CONTEXT
    hour = row.get("hour_of_day", 12)
    sess = row.get("session_length_min", 0)
    if hour >= 22 or hour <= 5:
        score += 8
    elif hour >= 20:
        score += 4
    if sess > 120:
        score += 5
    elif sess > 60:
        score += 2

    return max(0.0, min(100.0, score))


def stress_to_binary(s: float) -> int:
    return 1 if s > 50 else 0


def stress_to_class(s: float) -> int:
    if s <= 25:  return 0  # Focused flow
    if s <= 50:  return 1  # Mild distraction
    if s <= 75:  return 2  # Cognitive overload
    return 3               # Acute stress


# ── Data loading ─────────────────────────────────────────────────────────────
def load_data() -> pd.DataFrame:
    if not DB_PATH.exists():
        print(f"❌ Database not found at {DB_PATH}")
        return pd.DataFrame()

    conn = sqlite3.connect(str(DB_PATH))
    try:
        df = pd.read_sql_query("SELECT * FROM activity_logs ORDER BY created_at ASC", conn)
        print(f"✅ Loaded {len(df)} records from database")
        return df
    except Exception as e:
        print(f"❌ Error loading data: {e}")
        return pd.DataFrame()
    finally:
        conn.close()


# ── Feature engineering ───────────────────────────────────────────────────────
def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    For each record, compute rolling statistics using pandas rolling().
    Windows: micro (6), rolling (60), session (360) records.
    """
    base = df.copy()

    for sig in NUMERIC_SIGNALS:
        if sig not in base.columns:
            base[sig] = 0.0
        base[sig] = pd.to_numeric(base[sig], errors="coerce").fillna(0)

    # Pass-through context fields
    if "domain_type" not in base.columns:
        base["domain_type"] = "general"
    if "hour_of_day" not in base.columns:
        base["hour_of_day"] = 0
    if "session_length_min" not in base.columns:
        base["session_length_min"] = 0.0

    # Build all rolling columns as a single concat to avoid DataFrame fragmentation
    new_cols = {}
    for prefix, window in [("micro", MICRO_W), ("rolling", ROLLING_W), ("session", SESSION_W)]:
        for sig in NUMERIC_SIGNALS:
            col = base[sig]
            new_cols[f"{prefix}__{sig}__mean"] = col.rolling(window, min_periods=1).mean()
            new_cols[f"{prefix}__{sig}__std"]  = col.rolling(window, min_periods=1).std().fillna(0)
            new_cols[f"{prefix}__{sig}__max"]  = col.rolling(window, min_periods=1).max()

    result = pd.concat([base, pd.DataFrame(new_cols, index=base.index)], axis=1)
    return result


def build_feature_columns() -> list[str]:
    cols = []
    for prefix in ["micro", "rolling", "session"]:
        for sig in NUMERIC_SIGNALS:
            for stat in ["mean", "std", "max"]:
                cols.append(f"{prefix}__{sig}__{stat}")
    return cols


# ── Training ──────────────────────────────────────────────────────────────────
def train_and_save(X: pd.DataFrame, y_binary: pd.Series, y_multi: pd.Series) -> bool:
    print(f"\n  Train/test split sizes:")
    print(f"  Total rows: {len(X)}")

    def _train(label_series: pd.Series, model_path: Path, label_names: list[str]) -> bool:
        # Guard: need ≥2 samples per class for stratification
        class_counts = label_series.value_counts()
        min_class    = int(class_counts.min())
        stratify     = label_series if min_class >= 2 else None

        X_tr, X_te, y_tr, y_te = train_test_split(
            X, label_series, test_size=0.2, random_state=42, stratify=stratify
        )
        print(f"\n  Training: {len(X_tr)}  Testing: {len(X_te)}")

        clf = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            max_features="sqrt",
            random_state=42,
            n_jobs=-1,
            class_weight="balanced",
        )
        clf.fit(X_tr, y_tr)
        y_pred   = clf.predict(X_te)
        accuracy = accuracy_score(y_te, y_pred)

        print(f"  Accuracy: {accuracy:.4f} ({accuracy*100:.1f}%)")
        if accuracy > 0.95:
            print("  ⚠️  >95% accuracy — likely overfitting on small data. Collect 200+ records.")
        elif accuracy >= 0.75:
            print("  ✅ Accuracy in target range (75–95%).")
        else:
            print("  ⚠️  Below 75% — collect more diverse data.")

        # Some classes (e.g. "Acute stress") may have zero samples in this
        # dataset — restrict target_names to the labels actually present so
        # classification_report doesn't raise a length-mismatch error.
        present_labels = sorted(set(y_tr.unique()) | set(y_te.unique()))
        present_names  = [label_names[i] for i in present_labels]

        print(f"\n  Classification Report ({model_path.name}):")
        print(classification_report(y_te, y_pred, labels=present_labels, target_names=present_names))

        # Feature importance (top 10)
        fi = (
            pd.Series(clf.feature_importances_, index=X.columns)
            .sort_values(ascending=False)
            .head(10)
        )
        print("  Top-10 Feature Importances:")
        for feat, imp in fi.items():
            bar = "█" * int(imp * 50)
            print(f"    {feat:<45} {imp:.4f}  {bar}")

        joblib.dump(clf, model_path)
        size_kb = os.path.getsize(model_path) / 1024
        print(f"\n  💾 Saved: {model_path} ({size_kb:.1f} KB)")
        return True

    print("\n" + "─" * 60)
    print("  Model A — Binary (model.pkl)")
    print("─" * 60)
    binary_names = ["Normal/Mild (0)", "Overload (1)"]
    _train(y_binary, MODEL_BIN, binary_names)

    print("\n" + "─" * 60)
    print("  Model B — 4-class (model_multiclass.pkl)")
    print("─" * 60)
    multi_names = ["Focused flow", "Mild distraction", "Cognitive overload", "Acute stress"]
    _train(y_multi, MODEL_MC, multi_names)

    return True


# ── Main ──────────────────────────────────────────────────────────────────────
def main() -> bool:
    print("=" * 60)
    print("  🧠 Flowmind ML Training — v3 (Windowed Features)")
    print("=" * 60)

    # Step 1 — Load
    df = load_data()
    if df.empty:
        print("❌ No data loaded. Exiting.")
        return False

    total = len(df)

    # Step 2 — Minimum data check
    if total < MIN_RECORDS:
        print(f"\n⚠️  WARNING: Only {total} records.")
        print(f"   Minimum {MIN_RECORDS} recommended for reliable model.")
        print("   Rule-based fallback will be used instead.")
        print("   Collect more data, then re-run this script.")
        return False

    print(f"\n✅ {total} records — proceeding with training")

    # Step 3 — Feature engineering
    print("\n🔧 Engineering windowed features...")
    df = engineer_features(df)
    feature_cols = build_feature_columns()

    # Fill any NaN that snuck through
    df[feature_cols] = df[feature_cols].fillna(0)

    X = df[feature_cols]

    # Step 4 — Labels via stress formula
    print("\n📊 Labelling rows using stress-score formula...")
    df["stress_score"] = df.apply(lambda row: calculate_stress_score(row.to_dict()), axis=1)
    df["binary_label"] = df["stress_score"].apply(stress_to_binary)
    df["multi_label"]  = df["stress_score"].apply(stress_to_class)

    # Class distribution
    print("\n  Stress score stats:")
    print(f"    min={df['stress_score'].min():.1f}  mean={df['stress_score'].mean():.1f}  max={df['stress_score'].max():.1f}")

    print("\n  4-class distribution:")
    class_names = {0: "Focused flow", 1: "Mild distraction", 2: "Cognitive overload", 3: "Acute stress"}
    for cls, name in class_names.items():
        n = (df["multi_label"] == cls).sum()
        pct = n / total * 100
        print(f"    {name:<22} {n:4d} ({pct:.1f}%)")

    print("\n  Binary distribution:")
    n_normal  = (df["binary_label"] == 0).sum()
    n_overload = (df["binary_label"] == 1).sum()
    print(f"    Normal/Mild (0): {n_normal}  ({n_normal/total*100:.1f}%)")
    print(f"    Overload    (1): {n_overload}  ({n_overload/total*100:.1f}%)")

    # Guard: need at least 2 samples in every class for multiclass
    if df["multi_label"].nunique() < 2:
        print("\n⚠️  All records fell into a single class — not enough diversity.")
        print("   Collect data from more varied sessions and re-run.")
        return False

    # Step 5 — Train + save
    print("\n🤖 Training both models...")
    train_and_save(X, df["binary_label"], df["multi_label"])

    print("\n" + "=" * 60)
    print("  ✨ Training Complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("  1. Restart backend: python -m uvicorn main:app --port 8001")
    print("  2. /predict will now use model_multiclass.pkl automatically")
    print("  3. Collect 200+ records for best accuracy")
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
