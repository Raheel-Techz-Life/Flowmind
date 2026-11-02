# FastAPI application for Flowmind activity tracking
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse, Response
from sqlalchemy.orm import Session
from datetime import datetime
import logging
from contextlib import asynccontextmanager
import joblib
import pandas as pd
import os
import time
import csv
import io

from database import get_db, ActivityLog, HITLLog, ConsentLog, NASATLXLog, engine, Base
from schemas import (
    ActivityData, ActivityResponse, AllDataResponse, HealthResponse,
    HITLResponse, HITLLogResponse, HITLStatusResponse,
    ConsentData, ConsentResponse,
    NASATLXData, NASATLXResponse,
    DNDStatus,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Global model variables
model = None            # binary model (backward compat)
model_multiclass = None # 4-class stress pattern model (v3)

# Global HITL state variable - tracks current HITL state
hitl_state = "IDLE"  # States: IDLE, PENDING, HITL_APPROVED, HITL_DISMISSED

# Triage report from agents - global storage for triage results
triage_report = {"emails": [], "slack": [], "timestamp": None}

# Do-Not-Disturb state — suppresses HITL notifications when active
dnd_state: dict = {"enabled": False, "until": None}

# Profile → threshold multipliers for cognitive load detection
# Each profile tweaks how aggressively we flag overload
PROFILE_THRESHOLDS = {
    "developer": {"idle_threshold": 90, "tab_switch_threshold": 12, "keystroke_min": 2},
    "manager":   {"idle_threshold": 45, "tab_switch_threshold": 6,  "keystroke_min": 1},
    "student":   {"idle_threshold": 60, "tab_switch_threshold": 8,  "keystroke_min": 2},
    "default":   {"idle_threshold": 60, "tab_switch_threshold": 8,  "keystroke_min": 2},
}

# ── Numeric columns used in windowed feature computation ───────────────────
NUMERIC_SIGNALS = [
    "keystrokes", "scroll_speed", "mouse_idle_time", "tab_switches",
    "tab_switch_rate", "scroll_entropy", "idle_ratio", "dwell_time_mean",
    "dwell_variance", "back_nav_rate", "click_burst_count", "copy_paste_rate",
    "domain_diversity", "session_length_min",
]

# ── Four-class pattern meta ─────────────────────────────────────────────────
MULTICLASS_PATTERNS = {
    0: ("Focused flow",      "User is in focused flow. Orchestrator suppresses notification."),
    1: ("Mild distraction",  "Typical workday fluctuation. No intervention needed."),
    2: ("Cognitive overload","High cognitive load detected. HITL intervention recommended."),
    3: ("Acute stress",      "Acute stress or burnout pattern. Immediate intervention recommended."),
}


def compute_windowed_features(db: Session) -> dict:
    """
    Fetches records for three time windows and computes per-signal statistics.
    Returns a flat dict keyed as {prefix}__{signal}__{stat}.
    """
    import sqlite3 as _sqlite3
    from pathlib import Path as _Path

    db_path = _Path(__file__).resolve().parent / "flowmind.db"

    windows = {
        "micro":   "datetime('now', '-30 seconds')",
        "rolling": "datetime('now', '-5 minutes')",
        "session": "datetime('now', '-30 minutes')",
    }

    features: dict = {}

    try:
        conn = _sqlite3.connect(str(db_path))
        conn.row_factory = _sqlite3.Row

        for prefix, since_expr in windows.items():
            query = f"""
                SELECT * FROM activity_logs
                WHERE created_at >= {since_expr}
                ORDER BY created_at DESC
            """
            rows = conn.execute(query).fetchall()
            count = len(rows)
            features[f"{prefix}_record_count"] = count

            if count == 0:
                for sig in NUMERIC_SIGNALS:
                    features[f"{prefix}__{sig}__mean"] = 0.0
                    features[f"{prefix}__{sig}__std"]  = 0.0
                    features[f"{prefix}__{sig}__max"]  = 0.0
                features[f"{prefix}_dominant_domain_type"] = "general"
                features[f"{prefix}_hour_of_day"]          = 0
                features[f"{prefix}_session_length_min"]   = 0.0
                continue

            df = pd.DataFrame([dict(r) for r in rows])

            for sig in NUMERIC_SIGNALS:
                if sig in df.columns:
                    col = pd.to_numeric(df[sig], errors="coerce").fillna(0)
                    features[f"{prefix}__{sig}__mean"] = float(col.mean())
                    features[f"{prefix}__{sig}__std"]  = float(col.std(ddof=0)) if count > 1 else 0.0
                    features[f"{prefix}__{sig}__max"]  = float(col.max())
                else:
                    features[f"{prefix}__{sig}__mean"] = 0.0
                    features[f"{prefix}__{sig}__std"]  = 0.0
                    features[f"{prefix}__{sig}__max"]  = 0.0

            # Categorical / scalar from most recent record
            if "domain_type" in df.columns:
                features[f"{prefix}_dominant_domain_type"] = (
                    df["domain_type"].mode().iloc[0] if not df["domain_type"].empty else "general"
                )
            else:
                features[f"{prefix}_dominant_domain_type"] = "general"

            features[f"{prefix}_hour_of_day"]        = int(df["hour_of_day"].iloc[0]) if "hour_of_day" in df.columns else 0
            features[f"{prefix}_session_length_min"] = float(df["session_length_min"].iloc[0]) if "session_length_min" in df.columns else 0.0

        conn.close()

    except Exception as exc:
        logger.warning(f"⚠️ compute_windowed_features error: {exc}")
        # Return safe zeros on any failure
        for prefix in ["micro", "rolling", "session"]:
            features[f"{prefix}_record_count"] = 0
            for sig in NUMERIC_SIGNALS:
                for stat in ["mean", "std", "max"]:
                    features[f"{prefix}__{sig}__{stat}"] = 0.0

    return features


def calculate_stress_score(features: dict, latest: dict) -> float:
    """
    Weighted scoring across three time windows → stress score 0-100.
    """
    score = 0.0

    # === HIGH WEIGHT ===
    # Tab switch rate — distraction/overwhelm (max 20 pts)
    rate = features.get("rolling__tab_switch_rate__mean", 0)
    score += min(rate * 4, 20)

    # Scroll entropy — erratic scanning (max 15 pts)
    entropy = features.get("rolling__scroll_entropy__mean", 0)
    score += min(entropy * 1.5, 15)

    # Dwell time — short dwell = inability to focus (max 15 pts)
    dwell = features.get("rolling__dwell_time_mean__mean", 0)
    if dwell > 0:
        score += max(0, 15 - (dwell / 8))
    else:
        score += 8  # unknown dwell → moderate penalty

    # Click bursts — frustration (max 10 pts)
    bursts = features.get("rolling__click_burst_count__mean", 0)
    score += min(bursts * 5, 10)

    # Domain diversity — can't settle (max 10 pts)
    diversity = features.get("rolling__domain_diversity__mean", 0)
    score += min(diversity * 1.5, 10)

    # === MEDIUM WEIGHT ===
    # Idle ratio — cognitive freeze (max 8 pts)
    idle = features.get("rolling__idle_ratio__mean", 0)
    # But if mouse idle > 5 min, user stepped away — not overload
    mouse_idle = features.get("rolling__mouse_idle_time__mean", 0)
    if mouse_idle > 300:
        score -= 20  # AFK penalty — actively reduce score
    elif idle > 80:
        score += 8
    elif idle > 50:
        score += 4
    else:
        score += idle * 0.05

    # Back nav rate — indecision (max 8 pts)
    back_nav = features.get("rolling__back_nav_rate__mean", 0)
    score += min(back_nav * 4, 8)

    # Domain type penalty / bonus
    domain_type = latest.get("domain_type", "general")
    domain_scores = {"social": 10, "news": 7, "entertainment": 5, "general": 0, "work": -5}
    score += domain_scores.get(domain_type, 0)

    # === LOW WEIGHT / INVERSE ===
    # Copy-paste — productive flow (reduces score, max -8 pts)
    copy_paste = features.get("rolling__copy_paste_rate__mean", 0)
    score -= min(copy_paste * 1.5, 8)

    # === SESSION TREND DETECTION ===
    rolling_tsr = features.get("rolling__tab_switch_rate__mean", 0)
    session_tsr = features.get("session__tab_switch_rate__mean", 0)
    if session_tsr > 0:
        trend_ratio = rolling_tsr / session_tsr
        if trend_ratio > 1.5:
            score += 5   # stress rising
        elif trend_ratio < 0.5:
            score -= 3   # stress falling

    # === MICRO WINDOW — ACUTE SPIKE DETECTION ===
    micro_bursts = features.get("micro__click_burst_count__max", 0)
    micro_tsr    = features.get("micro__tab_switch_rate__max", 0)
    if micro_bursts >= 3:
        score += 8   # acute frustration spike
    if micro_tsr >= 6:
        score += 5   # acute distraction spike

    # === TIME CONTEXT ===
    hour        = latest.get("hour_of_day", 12)
    session_min = latest.get("session_length_min", 0)

    if hour >= 22 or hour <= 5:
        score += 8
    elif hour >= 20:
        score += 4

    if session_min > 120:
        score += 5
    elif session_min > 60:
        score += 2

    return max(0.0, min(100.0, score))


def score_to_pattern(stress_score: float) -> tuple[str, str, int]:
    """Returns (pattern, description, cognitive_load) from stress score."""
    if stress_score <= 25:
        return (
            "Focused flow",
            "User is in focused flow. Orchestrator suppresses notification. Logs score to DB.",
            0,
        )
    elif stress_score <= 50:
        return (
            "Mild distraction",
            "Typical workday fluctuation. No intervention needed.",
            0,
        )
    elif stress_score <= 75:
        return (
            "Cognitive overload",
            "High cognitive load detected. HITL intervention recommended.",
            1,
        )
    else:
        return (
            "Acute stress",
            "Acute stress or burnout pattern. Immediate intervention recommended.",
            1,
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    # Startup
    global model
    logger.info("🚀 Flowmind Activity Tracker API started on port 8001")
    logger.info("📊 Database: flowmind.db")
    logger.info("📍 Dashboard: http://127.0.0.1:8001/dashboard")

    # Auto-run v3 migration (supersedes v2 — includes all columns)
    try:
        from migrate_v3 import run_migration as run_migration_v3
        run_migration_v3()
        logger.info("✅ migrate_v3: schema check complete")
    except Exception as _me:
        logger.warning(f"⚠️ migrate_v3 skipped: {_me}")

    # Auto-cleanup: delete records older than 7 days to prevent stale data buildup
    try:
        import sqlite3 as _sqlite3
        from pathlib import Path as _Path
        _db_path = _Path(__file__).resolve().parent / "flowmind.db"
        if _db_path.exists():
            _conn = _sqlite3.connect(str(_db_path))
            _cursor = _conn.cursor()
            _cursor.execute(
                "DELETE FROM activity_logs WHERE created_at < datetime('now', '-7 days')"
            )
            _deleted = _cursor.rowcount
            _conn.commit()
            _conn.close()
            if _deleted > 0:
                logger.info(f"🧹 Auto-cleanup: removed {_deleted} records older than 7 days")
    except Exception as _e:
        logger.warning(f"⚠️ Auto-cleanup skipped: {_e}")

    # Load binary ML model (backward compat)
    model_path = os.path.join(os.path.dirname(__file__), '..', 'ml_model', 'model.pkl')
    if os.path.exists(model_path):
        try:
            model = joblib.load(model_path)
            logger.info(f"✅ Binary ML model loaded from {model_path}")
        except Exception as e:
            logger.warning(f"⚠️ Failed to load binary ML model: {e}")
    else:
        logger.warning(f"⚠️ Binary ML model not found — formula-based scoring will be used")

    # Load 4-class multiclass model (v3)
    mc_path = os.path.join(os.path.dirname(__file__), '..', 'ml_model', 'model_multiclass.pkl')
    if os.path.exists(mc_path):
        try:
            model_multiclass = joblib.load(mc_path)
            logger.info(f"✅ Multiclass model loaded from {mc_path}")
        except Exception as e:
            logger.warning(f"⚠️ Failed to load multiclass model: {e}")
    else:
        logger.info("ℹ️  Multiclass model not found — run ml_model/train_model.py after collecting 50+ records")

    yield
    # Shutdown
    logger.info("🛑 Flowmind Activity Tracker API stopped")


# Initialize FastAPI app with lifespan
app = FastAPI(
    title="Flowmind Activity Tracker API",
    description="Backend API for tracking user activity from Chrome extension",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware to allow requests from Chrome extension
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create database tables
Base.metadata.create_all(bind=engine)

@app.get("/dashboard")
async def dashboard():
    """Dashboard endpoint - serves the dashboard HTML"""
    dashboard_path = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'dashboard.html')
    return FileResponse(dashboard_path)


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    """Return empty favicon — stops 404 spam in backend logs"""
    return Response(content=b"", media_type="image/x-icon")


@app.get("/")
async def root():
    """Root endpoint - returns API information"""
    return {
        "name": "Flowmind Activity Tracker API",
        "version": "1.0.0",
        "description": "Real-time cognitive load monitoring from browser activity",
        "status": "running",
        "dashboard": "Visit http://localhost:8001/dashboard to view the Flowmind Dashboard",
        "endpoints": {
            "health": "GET /health - Health check",
            "track": "POST /track - Log activity data",
            "predict": "POST /predict - Get cognitive load prediction",
            "data": "GET /data - Retrieve stored activity data",
            "data_summary": "GET /data/summary - Get summary statistics",
            "docs": "GET /docs - Interactive API documentation (Swagger UI)",
            "openapi": "GET /openapi.json - OpenAPI schema"
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "Flowmind Activity Tracker API is running"
    }


@app.post("/track", response_model=ActivityResponse, status_code=201)
async def track_activity(data: ActivityData, db: Session = Depends(get_db)):
    """
    Receive activity tracking data from Chrome extension
    
    ### Request Body:
    - **keystrokes**: Number of keystrokes in the tracking period
    - **scroll_speed**: Scrolling speed in pixels per second
    - **mouse_idle_time**: Time since last mouse movement in seconds
    - **tab_switches**: Total number of tab switches
    - **tab_active**: Whether the tab is currently active
    - **timestamp**: ISO timestamp when data was recorded
    
    ### Returns:
    - Stored activity record with ID and creation timestamp
    """
    try:
        # Create new activity log entry
        db_activity = ActivityLog(
            keystrokes=data.keystrokes,
            scroll_speed=data.scroll_speed,
            mouse_idle_time=data.mouse_idle_time,
            tab_switches=data.tab_switches,
            tab_active=data.tab_active,
            timestamp=data.timestamp,
            session_type=data.session_type,
            participant_id=data.participant_id,
            # v2 signals
            tab_switch_rate=data.tab_switch_rate,
            scroll_entropy=data.scroll_entropy,
            idle_ratio=data.idle_ratio,
            dwell_time_mean=data.dwell_time_mean,
            dwell_variance=data.dwell_variance,
            back_nav_rate=data.back_nav_rate,
            click_burst_count=data.click_burst_count,
            copy_paste_rate=data.copy_paste_rate,
            domain_type=data.domain_type,
            hour_of_day=data.hour_of_day,
            session_length_min=data.session_length_min,
            domain_diversity=data.domain_diversity,
        )
        
        # Save to database
        db.add(db_activity)
        db.commit()
        db.refresh(db_activity)
        
        if data.session_type == "event":
            logger.info(f"📊 Event Mode activity logged - Participant: {data.participant_id}, Keystrokes: {data.keystrokes}")
        else:
            logger.info(f"✅ Activity logged - Keystrokes: {data.keystrokes}, Scroll: {data.scroll_speed}px/s")
        
        return db_activity
    
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error logging activity: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error logging activity: {str(e)}")


@app.post("/predict")
async def predict_cognitive_load(data: ActivityData, db: Session = Depends(get_db)):
    """
    Predict cognitive load using three rolling time windows + four-pattern scoring.

    ### Returns:
    - **cognitive_load**: 0 = Normal/Mild, 1 = Overload (stress_score > 50)
    - **stress_score**: 0-100 weighted score
    - **pattern**: "Focused flow" | "Mild distraction" | "Cognitive overload" | "Acute stress"
    - **description**: human-readable explanation of the pattern
    - **confidence**: stress_score / 100
    - **interpretation**: same as pattern (backward compat)
    - **windows**: record counts for each time window
    """
    global model_multiclass

    try:
        # ── Step 1: Compute three-window features from DB ─────────────────────
        features = compute_windowed_features(db)

        micro_count   = features.get("micro_record_count", 0)
        rolling_count = features.get("rolling_record_count", 0)
        session_count = features.get("session_record_count", 0)
        total_window_records = micro_count + rolling_count + session_count

        latest = {
            "domain_type":        data.domain_type,
            "hour_of_day":        data.hour_of_day,
            "session_length_min": data.session_length_min,
        }

        # ── Step 2: No data yet → backward-compatible rule override ──────────
        if total_window_records == 0:
            if data.mouse_idle_time > 300:
                stress_score  = 20.0
                pattern       = "Focused flow"
                description   = "Rule override: user appears AFK"
                cognitive_load = 0
                logger.info("🔧 Fallback rule: NORMAL (user appears AFK)")
            else:
                stress_score  = 20.0
                pattern       = "Focused flow"
                description   = "No data yet — default normal"
                cognitive_load = 0
                logger.info("🔧 Fallback rule: NORMAL (no window data)")

            return {
                "cognitive_load": cognitive_load,
                "stress_score":   round(stress_score, 1),
                "pattern":        pattern,
                "description":    description,
                "confidence":     round(stress_score / 100, 2),
                "interpretation": pattern,
                "windows": {
                    "micro_records":   micro_count,
                    "rolling_records": rolling_count,
                    "session_records": session_count,
                },
            }

        # ── Step 3: Try multiclass ML model if available ──────────────────────
        ml_used = False
        if model_multiclass is not None:
            try:
                feature_cols = []
                for prefix in ["micro", "rolling", "session"]:
                    for sig in NUMERIC_SIGNALS:
                        for stat in ["mean", "std", "max"]:
                            feature_cols.append(f"{prefix}__{sig}__{stat}")

                feat_vec = pd.DataFrame([[features.get(c, 0.0) for c in feature_cols]],
                                        columns=feature_cols)
                mc_pred = int(model_multiclass.predict(feat_vec)[0])
                mc_pattern, mc_desc = MULTICLASS_PATTERNS.get(mc_pred, ("Focused flow", ""))[:2]
                # Derive a stress score midpoint for the predicted class
                stress_midpoints = {0: 12.5, 1: 37.5, 2: 62.5, 3: 87.5}
                stress_score  = stress_midpoints.get(mc_pred, 20.0)
                pattern       = mc_pattern
                description   = mc_desc
                cognitive_load = 1 if mc_pred >= 2 else 0
                ml_used = True
                logger.info(f"🤖 Multiclass model → class {mc_pred}: {pattern} (score~{stress_score})")
            except Exception as ml_err:
                logger.warning(f"⚠️ Multiclass model failed, falling back to formula: {ml_err}")

        # ── Step 4: Formula-based scoring (primary path when no model) ────────
        if not ml_used:
            stress_score = calculate_stress_score(features, latest)
            pattern, description, cognitive_load = score_to_pattern(stress_score)

        load_icon = "🚨" if cognitive_load == 1 else "✅"
        logger.info(
            f"{load_icon} Stress Score: {stress_score:.1f}/100 — {pattern} "
            f"(micro={micro_count}r, rolling={rolling_count}r, session={session_count}r, "
            f"domain={data.domain_type}, {'ML' if ml_used else 'formula'})"
        )

        return {
            "cognitive_load": cognitive_load,
            "stress_score":   round(stress_score, 1),
            "pattern":        pattern,
            "description":    description,
            "confidence":     round(stress_score / 100, 2),
            "interpretation": pattern,
            "windows": {
                "micro_records":   micro_count,
                "rolling_records": rolling_count,
                "session_records": session_count,
            },
        }

    except Exception as e:
        logger.error(f"❌ Error making prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error making prediction: {str(e)}")


@app.post("/compute-stress")
async def compute_stress_for_record(payload: dict, db: Session = Depends(get_db)):
    """
    Compute and persist stress_score + pattern for a specific activity_log record.
    Called by the orchestrator after each prediction cycle.

    ### Request Body:
    - **record_id**: int — ID of the activity_logs row to update

    ### Returns:
    - Updated stress_score, pattern, and record_id
    """
    try:
        record_id = int(payload.get("record_id", 0))
        if not record_id:
            raise HTTPException(status_code=400, detail="record_id is required")

        record = db.query(ActivityLog).filter(ActivityLog.id == record_id).first()
        if not record:
            raise HTTPException(status_code=404, detail=f"Record {record_id} not found")

        # Compute windowed features at this moment
        features = compute_windowed_features(db)
        latest   = {
            "domain_type":        record.domain_type or "general",
            "hour_of_day":        record.hour_of_day or 0,
            "session_length_min": record.session_length_min or 0.0,
        }
        stress_score = calculate_stress_score(features, latest)
        pattern, _, _ = score_to_pattern(stress_score)

        # Persist
        record.stress_score = round(stress_score, 1)
        record.pattern      = pattern
        db.commit()
        db.refresh(record)

        logger.info(f"📝 Stress computed for record {record_id}: {stress_score:.1f}/100 — {pattern}")
        return {
            "record_id":   record_id,
            "stress_score": round(stress_score, 1),
            "pattern":      pattern,
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error computing stress for record: {e}")
        raise HTTPException(status_code=500, detail=f"Error computing stress: {str(e)}")


@app.get("/data", response_model=AllDataResponse)
async def get_all_data(skip: int = 0, limit: int = 100, order: str = "desc", db: Session = Depends(get_db)):
    """
    Retrieve all stored activity data
    
    ### Query Parameters:
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    - **order**: Sort order - "asc" for ascending, "desc" for descending (default: "desc")
    
    ### Returns:
    - Total number of records and paginated activity data
    """
    try:
        # Validate limit
        if limit > 1000:
            limit = 1000
        
        # Query all activity logs with pagination - order by created_at (most recent first)
        from sqlalchemy import desc, asc
        order_by_clause = desc(ActivityLog.created_at) if order.lower() == "desc" else asc(ActivityLog.created_at)
        activities = db.query(ActivityLog).order_by(order_by_clause).offset(skip).limit(limit).all()
        total_count = db.query(ActivityLog).count()
        
        logger.info(f"📊 Retrieved {len(activities)} records (Total: {total_count})")
        
        return {
            "total_records": total_count,
            "data": activities
        }
    
    except Exception as e:
        logger.error(f"❌ Error retrieving data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error retrieving data: {str(e)}")


@app.get("/data/summary")
async def get_data_summary(db: Session = Depends(get_db)):
    """
    Get summary statistics of all tracked activity
    
    ### Returns:
    - Statistics including average keystrokes, scroll speed, etc.
    """
    try:
        from sqlalchemy import func
        
        result = db.query(
            func.count(ActivityLog.id).label("total_records"),
            func.avg(ActivityLog.keystrokes).label("avg_keystrokes"),
            func.avg(ActivityLog.scroll_speed).label("avg_scroll_speed"),
            func.avg(ActivityLog.mouse_idle_time).label("avg_idle_time"),
            func.max(ActivityLog.keystrokes).label("max_keystrokes"),
            func.sum(ActivityLog.tab_switches).label("total_tab_switches"),
        ).first()
        
        return {
            "total_records": result.total_records or 0,
            "average_keystrokes": round(result.avg_keystrokes or 0, 2),
            "average_scroll_speed": round(result.avg_scroll_speed or 0, 2),
            "average_idle_time": round(result.avg_idle_time or 0, 2),
            "max_keystrokes": result.max_keystrokes or 0,
            "total_tab_switches": result.total_tab_switches or 0,
        }
    
    except Exception as e:
        logger.error(f"❌ Error calculating summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error calculating summary: {str(e)}")


@app.delete("/data")
async def clear_data(db: Session = Depends(get_db)):
    """
    Clear all activity data from the database
    
    ### Returns:
    - Number of records deleted
    """
    try:
        count = db.query(ActivityLog).delete()
        db.commit()
        logger.warning(f"🗑️  Deleted {count} records from database")
        return {"deleted_records": count, "message": "All data cleared"}
    
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error clearing data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error clearing data: {str(e)}")


@app.post("/hitl-response", response_model=HITLLogResponse, status_code=201)
async def handle_hitl(data: HITLResponse, db: Session = Depends(get_db)):
    """
    Handle HITL (Human-In-The-Loop) response from Chrome extension
    
    ### Request Body:
    - **type**: HITL event type ("OVERLOAD_DETECTED", "HITL_APPROVED", "HITL_DISMISSED")
    - **timestamp**: ISO timestamp of user response
    - **userResponse**: Human-readable response status (optional)
    
    ### State Transitions:
    - OVERLOAD_DETECTED → state becomes PENDING
    - HITL_APPROVED or HITL_DISMISSED → state becomes IDLE
    
    ### Returns:
    - Stored HITL log entry with ID and creation timestamp
    """
    global hitl_state
    try:
        # Create new HITL log entry
        db_hitl_log = HITLLog(
            type=data.type,
            timestamp=data.timestamp,
            user_response=data.userResponse
        )
        
        # Save to database
        db.add(db_hitl_log)
        db.commit()
        db.refresh(db_hitl_log)
        
        # Update global state based on type
        if data.type == "HITL_APPROVED":
            hitl_state = "HITL_APPROVED"
            logger.info(f"✅ HITL state set to HITL_APPROVED")
        elif data.type == "HITL_DISMISSED":
            hitl_state = "HITL_DISMISSED"
            logger.info(f"✅ HITL state set to HITL_DISMISSED")
        elif data.type == "HITL_RESET":
            hitl_state = "IDLE"
            logger.info(f"✅ HITL state reset to IDLE")
        elif data.type == "OVERLOAD_DETECTED":
            hitl_state = "PENDING"
            logger.info(f"✅ HITL state set to PENDING - Overload detected")
        
        logger.info(f"✅ HITL Response logged: {data.type}")
        
        return db_hitl_log
    
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error handling HITL response: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error handling HITL response: {str(e)}")


@app.get("/get-hitl-status", response_model=HITLStatusResponse)
async def get_hitl():
    """
    Get the current HITL (Human-In-The-Loop) state
    
    ### Returns:
    - **state**: Current HITL state ("PENDING" or "IDLE")
        - PENDING: Waiting for user response to overload detection
        - IDLE: No active intervention waiting
    """
    logger.info(f"📋 Retrieved current HITL state: {hitl_state}")
    return {"state": hitl_state}


@app.post("/hitl-complete")
async def hitl_complete():
    """
    Called by orchestrator when HITL workflow completes (agents finished)
    Resets HITL state to IDLE for next cycle
    """
    global hitl_state
    hitl_state = "IDLE"
    logger.info(f"✅ HITL workflow complete - state reset to IDLE")
    return {"status": "reset"}


@app.post("/triage-report")
async def set_triage_report(data: dict):
    """Store triage results from orchestrator agents"""
    global triage_report
    triage_report = data
    email_count = len(data.get('emails', []))
    slack_count = len(data.get('slack', []))
    logger.info(f"📬 Triage report saved - Emails: {email_count}, Slack: {slack_count}, Timestamp: {data.get('timestamp')}")
    return triage_report  # Return the stored data for verification


@app.get("/triage-report")
async def get_triage_report_unified():
    """Retrieve latest triage report"""
    return triage_report


@app.post("/log-consent", response_model=ConsentResponse, status_code=201)
async def log_consent(data: ConsentData, db: Session = Depends(get_db)):
    """
    Log participant consent for event data collection
    
    ### Request Body:
    - **participant_id**: Unique participant ID (e.g., "anon_XXXX")
    - **timestamp**: ISO timestamp of consent
    - **event_name**: Name of the event (e.g., "Hackathon 2026")
    
    ### Returns:
    - Stored consent log entry with ID and creation timestamp
    """
    try:
        db_consent = ConsentLog(
            participant_id=data.participant_id,
            timestamp=data.timestamp,
            event_name=data.event_name
        )
        
        db.add(db_consent)
        db.commit()
        db.refresh(db_consent)
        
        logger.info(f"✅ Consent logged - Participant: {data.participant_id}, Event: {data.event_name}")
        
        return db_consent
    
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error logging consent: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error logging consent: {str(e)}")


@app.get("/export-csv")
async def export_csv(db: Session = Depends(get_db)):
    """
    Export all activity logs as CSV file
    
    ### Returns:
    - CSV file download with all activity data
    - Filename: flowmind_data_{timestamp}.csv
    """
    try:
        # Query all records
        activities = db.query(ActivityLog).all()
        
        if not activities:
            raise HTTPException(status_code=404, detail="No activity data to export")
        
        # Create CSV in memory
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'id', 'keystrokes', 'scroll_speed', 'mouse_idle_time', 'tab_switches',
            'tab_active', 'timestamp', 'created_at', 'session_type', 'participant_id'
        ])
        
        # Write data rows
        for activity in activities:
            writer.writerow([
                activity.id,
                activity.keystrokes,
                activity.scroll_speed,
                activity.mouse_idle_time,
                activity.tab_switches,
                activity.tab_active,
                activity.timestamp,
                activity.created_at.isoformat() if activity.created_at else '',
                activity.session_type or 'normal',
                activity.participant_id or ''
            ])
        
        # Create streaming response
        output.seek(0)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"flowmind_data_{timestamp}.csv"
        
        logger.info(f"📥 Exported {len(activities)} records to {filename}")
        
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    except HTTPException:
        raise  # preserve the real status code (e.g. 404 for no data)
    except Exception as e:
        logger.error(f"❌ Error exporting CSV: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error exporting CSV: {str(e)}")


@app.get("/export-event-csv")
async def export_event_csv(db: Session = Depends(get_db)):
    """
    Export only event mode activity logs as CSV file
    
    ### Returns:
    - CSV file download with event data only
    - Filename: flowmind_event_data_{timestamp}.csv
    """
    try:
        # Query only event mode records
        activities = db.query(ActivityLog).filter(
            ActivityLog.session_type == "event"
        ).all()
        
        if not activities:
            raise HTTPException(status_code=404, detail="No event data to export")
        
        # Create CSV in memory
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'id', 'keystrokes', 'scroll_speed', 'mouse_idle_time', 'tab_switches',
            'tab_active', 'timestamp', 'created_at', 'session_type', 'participant_id'
        ])
        
        # Write data rows
        for activity in activities:
            writer.writerow([
                activity.id,
                activity.keystrokes,
                activity.scroll_speed,
                activity.mouse_idle_time,
                activity.tab_switches,
                activity.tab_active,
                activity.timestamp,
                activity.created_at.isoformat() if activity.created_at else '',
                activity.session_type or 'normal',
                activity.participant_id or ''
            ])
        
        # Create streaming response
        output.seek(0)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"flowmind_event_data_{timestamp}.csv"
        
        logger.info(f"📥 Exported {len(activities)} event records to {filename}")
        
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    except HTTPException:
        raise  # preserve the real status code (e.g. 404 for no data)
    except Exception as e:
        logger.error(f"❌ Error exporting event CSV: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error exporting event CSV: {str(e)}")


@app.get("/dnd")
async def get_dnd():
    """
    Get current Do-Not-Disturb state.
    Auto-expires if the 'until' timestamp has passed.
    """
    global dnd_state
    if dnd_state["enabled"] and dnd_state["until"]:
        try:
            if datetime.fromisoformat(dnd_state["until"]) < datetime.utcnow():
                dnd_state = {"enabled": False, "until": None}
                logger.info("🔔 DND auto-expired")
        except Exception:
            pass
    return dnd_state


@app.post("/dnd")
async def set_dnd(data: DNDStatus):
    """
    Enable or disable Do-Not-Disturb mode.

    ### Request Body:
    - **enabled**: true to enable DND, false to disable
    - **until**: ISO timestamp for auto-expiry (optional — if omitted, DND stays until manually disabled)
    """
    global dnd_state
    dnd_state = {"enabled": data.enabled, "until": data.until}
    status = "enabled" if data.enabled else "disabled"
    logger.info(f"🔕 DND {status} — until: {data.until}")
    return dnd_state


@app.post("/nasa-tlx", response_model=NASATLXResponse, status_code=201)
async def submit_nasa_tlx(data: NASATLXData, db: Session = Depends(get_db)):
    """
    Submit a NASA Task Load Index (TLX) survey response.

    ### Request Body (all dimensions on 1–20 scale):
    - **mental_demand**, **physical_demand**, **temporal_demand**
    - **performance** (lower = better self-rating)
    - **effort**, **frustration**
    - **participant_id**: optional participant identifier

    ### Returns:
    - Stored TLX entry with computed overall_score (mean of all six dimensions)
    """
    try:
        overall = (
            data.mental_demand + data.physical_demand + data.temporal_demand
            + data.performance + data.effort + data.frustration
        ) / 6.0

        log_entry = NASATLXLog(
            mental_demand=data.mental_demand,
            physical_demand=data.physical_demand,
            temporal_demand=data.temporal_demand,
            performance=data.performance,
            effort=data.effort,
            frustration=data.frustration,
            overall_score=round(overall, 2),
            participant_id=data.participant_id,
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)
        logger.info(f"📊 NASA-TLX submitted — Overall: {overall:.1f}, Participant: {data.participant_id}")
        return log_entry
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error saving NASA-TLX: {e}")
        raise HTTPException(status_code=500, detail=f"Error saving NASA-TLX: {str(e)}")


@app.get("/nasa-tlx")
async def get_nasa_tlx(limit: int = 20, db: Session = Depends(get_db)):
    """Get the most recent NASA-TLX submissions"""
    from sqlalchemy import desc
    entries = db.query(NASATLXLog).order_by(desc(NASATLXLog.created_at)).limit(limit).all()
    return [
        {
            "id": e.id,
            "mental_demand": e.mental_demand,
            "physical_demand": e.physical_demand,
            "temporal_demand": e.temporal_demand,
            "performance": e.performance,
            "effort": e.effort,
            "frustration": e.frustration,
            "overall_score": e.overall_score,
            "participant_id": e.participant_id,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in entries
    ]


# ── Label endpoint for real ground truth data collection ──────────────────
@app.post("/label")
async def submit_label(data: dict):
    """
    Store a human label for a behavioral session.
    Called after HITL flow when user rates their experience.

    Request body:
    {
        "label": 0-3 (0=Focused, 1=MildDistraction, 2=Overloaded, 3=VeryStressed),
        "label_text": "Focused / Normal",
        "stress_score_at_time": 65.0,
        "pattern_at_time": "Cognitive overload",
        "timestamp": "2026-08-01T...",
        "participant_id": "anon_XXXX" (optional)
    }
    """
    global triage_report
    try:
        import sqlite3 as _sqlite3
        from pathlib import Path as _Path

        db_path = _Path(__file__).resolve().parent / "flowmind.db"
        conn = _sqlite3.connect(str(db_path))

        # Create label_logs table if not exists
        conn.execute("""
            CREATE TABLE IF NOT EXISTS label_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                label INTEGER NOT NULL,
                label_text TEXT,
                stress_score_at_time REAL,
                pattern_at_time TEXT,
                participant_id TEXT,
                timestamp TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            INSERT INTO label_logs
            (label, label_text, stress_score_at_time, pattern_at_time, participant_id, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data.get("label", 0),
            data.get("label_text", ""),
            data.get("stress_score_at_time"),
            data.get("pattern_at_time", ""),
            data.get("participant_id"),
            data.get("timestamp", datetime.utcnow().isoformat())
        ))

        conn.commit()

        # Get total label count
        count = conn.execute("SELECT COUNT(*) FROM label_logs").fetchone()[0]
        conn.close()

        logger.info(f"✅ Label saved: {data.get('label_text')} (total labels: {count})")
        return {"status": "saved", "total_labels": count}

    except Exception as e:
        logger.error(f"❌ Error saving label: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/labels")
async def get_labels(limit: int = 100):
    """Get all collected labels for ML training"""
    try:
        import sqlite3 as _sqlite3
        from pathlib import Path as _Path

        db_path = _Path(__file__).resolve().parent / "flowmind.db"
        conn = _sqlite3.connect(str(db_path))
        conn.row_factory = _sqlite3.Row

        # Check if table exists
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='label_logs'"
        ).fetchone()

        if not tables:
            conn.close()
            return {"total": 0, "labels": [], "distribution": {}}

        rows = conn.execute(
            "SELECT * FROM label_logs ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()

        total = conn.execute("SELECT COUNT(*) FROM label_logs").fetchone()[0]

        # Distribution
        dist = conn.execute(
            "SELECT label_text, COUNT(*) as count FROM label_logs GROUP BY label_text"
        ).fetchall()

        conn.close()

        return {
            "total": total,
            "labels": [dict(r) for r in rows],
            "distribution": {row["label_text"]: row["count"] for row in dist}
        }

    except Exception as e:
        logger.error(f"❌ Error getting labels: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/export-labels-csv")
async def export_labels_csv():
    """Export labels as CSV for ML training"""
    try:
        import sqlite3 as _sqlite3
        from pathlib import Path as _Path

        db_path = _Path(__file__).resolve().parent / "flowmind.db"
        conn = _sqlite3.connect(str(db_path))
        conn.row_factory = _sqlite3.Row

        rows = conn.execute("SELECT * FROM label_logs ORDER BY created_at ASC").fetchall()
        conn.close()

        if not rows:
            raise HTTPException(status_code=404, detail="No labels collected yet")

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id","label","label_text","stress_score_at_time",
                         "pattern_at_time","participant_id","timestamp","created_at"])
        for row in rows:
            writer.writerow([row["id"], row["label"], row["label_text"],
                            row["stress_score_at_time"], row["pattern_at_time"],
                            row["participant_id"], row["timestamp"], row["created_at"]])

        output.seek(0)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=flowmind_labels_{timestamp}.csv"}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
