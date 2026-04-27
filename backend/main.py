# FastAPI application for Flowmind activity tracking
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from datetime import datetime
import logging
from contextlib import asynccontextmanager
import joblib
import pandas as pd
import os
import time

from database import get_db, ActivityLog, HITLLog, engine, Base
from schemas import ActivityData, ActivityResponse, AllDataResponse, HealthResponse, HITLResponse, HITLLogResponse, HITLStatusResponse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Global model variable
model = None

# Global HITL state variable - tracks current HITL state
global hitl_state
hitl_state = "IDLE" # States: IDLE, PENDING

# Triage report from agents
triage_report = {"report": "", "timestamp": 0}

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    # Startup
    global model
    logger.info("🚀 Flowmind Activity Tracker API started")
    logger.info("📊 Database: flowmind.db")
    logger.info("📍 API endpoints: /track (POST), /predict (POST), /data (GET), /health (GET)")
    
    # Load ML model
    model_path = os.path.join(os.path.dirname(__file__), '..', 'ml_model', 'model.pkl')
    if os.path.exists(model_path):
        try:
            model = joblib.load(model_path)
            logger.info(f"✅ ML model loaded from {model_path}")
        except Exception as e:
            logger.warning(f"⚠️ Failed to load ML model: {e}")
    else:
        logger.warning(f"⚠️ ML model not found at {model_path}")
    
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

# Mount frontend as static files (mounted after routes so API routes take precedence)
frontend_path = os.path.join(os.path.dirname(__file__), '..', 'frontend')
if os.path.exists(frontend_path):
    app.mount("/dashboard", StaticFiles(directory=frontend_path, html=True), name="dashboard")


@app.get("/")
async def root():
    """Root endpoint - returns API information"""
    return {
        "name": "Flowmind Activity Tracker API",
        "version": "1.0.0",
        "description": "Real-time cognitive load monitoring from browser activity",
        "status": "running",
        "dashboard": "Visit http://localhost:8000/dashboard to view the Flowmind Dashboard",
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
            timestamp=data.timestamp
        )
        
        # Save to database
        db.add(db_activity)
        db.commit()
        db.refresh(db_activity)
        
        logger.info(f"✅ Activity logged - Keystrokes: {data.keystrokes}, Scroll: {data.scroll_speed}px/s")
        
        return db_activity
    
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error logging activity: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error logging activity: {str(e)}")


@app.post("/predict")
async def predict_cognitive_load(data: ActivityData):
    """
    Predict cognitive load based on recent activity metrics
    
    ### Request Body:
    - **keystrokes**: Number of keystrokes in the tracking period
    - **scroll_speed**: Scrolling speed in pixels per second
    - **mouse_idle_time**: Time since last mouse movement in seconds
    - **tab_switches**: Total number of tab switches
    - **tab_active**: Whether the tab is currently active (USED in prediction)
    - **timestamp**: (Optional) ISO timestamp when data was recorded (not used in prediction)
    
    ### Returns:
    - **cognitive_load**: 0 = Normal activity, 1 = Cognitive overload detected
    - **confidence**: Prediction confidence (0-1) if available
    
    ### Model Logic:
    The model predicts overload based on behavioral patterns using all 5 features:
    - Low keystrokes + High mouse idle time + Multiple tab switches + Inactive tab = Likely overload
    """
    global model
    
    if model is None:
        logger.error("❌ ML model not loaded")
        raise HTTPException(status_code=503, detail="ML model not available")
    
    try:
        # Prepare features for prediction (order matters - must match training)
        features = pd.DataFrame({
            'keystrokes': [data.keystrokes],
            'scroll_speed': [data.scroll_speed],
            'mouse_idle_time': [data.mouse_idle_time],
            'tab_switches': [data.tab_switches],
            'tab_active': [data.tab_active]
        })
        
        # Make prediction
        prediction = model.predict(features)[0]
        
        # Get prediction probabilities if available
        confidence = None
        if hasattr(model, 'predict_proba'):
            probabilities = model.predict_proba(features)[0]
            confidence = float(max(probabilities))
        
        # Log prediction
        load_status = "🚨 OVERLOAD" if prediction == 1 else "✅ NORMAL"
        logger.info(f"{load_status} - Keystrokes: {data.keystrokes}, Idle: {data.mouse_idle_time}s, Tab Switches: {data.tab_switches}")
        
        return {
            "cognitive_load": int(prediction),
            "confidence": confidence,
            "interpretation": "User appears cognitively overloaded" if prediction == 1 else "User cognitive load is normal"
        }
    
    except Exception as e:
        logger.error(f"❌ Error making prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error making prediction: {str(e)}")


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
        
        # Query all activity logs with pagination - order by ID based on order parameter
        from sqlalchemy import desc, asc
        order_by_clause = desc(ActivityLog.id) if order.lower() == "desc" else asc(ActivityLog.id)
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
            hitl_state = "APPROVED"
            logger.info(f"✅ HITL state set to APPROVED")
        elif data.type == "HITL_DISMISSED":
            hitl_state = "DISMISSED"
            logger.info(f"✅ HITL state set to DISMISSED")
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


@app.post("/set-triage-report")
async def set_triage_report(data: dict):
    """
    Receive triage report from orchestrator agents
    
    ### Request Body:
    - **report**: Combined report from email and Slack triage
    - **timestamp**: ISO timestamp when report was generated
    - **emails**: Optional array of triaged emails
    - **slack**: Optional array of triaged Slack messages
    
    ### Returns:
    - Confirmation message
    """
    global triage_report
    try:
        # Store all provided data (report, timestamp, emails, slack, etc.)
        triage_report.update(data)
        triage_report["stored_at"] = time.time()  # Add server-side timestamp
        
        email_count = len(data.get("emails", []))
        slack_count = len(data.get("slack", []))
        logger.info(f"✅ Triage Report received: {email_count} emails, {slack_count} Slack messages")
        
        return {"message": "Triage report updated", "emails": email_count, "slack": slack_count}
    
    except Exception as e:
        logger.error(f"❌ Error handling triage report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error handling triage report: {str(e)}")


@app.get("/get-triage-report")
async def get_triage_report():
    """
    Get the latest triage report from agents
    
    ### Returns:
    - **report**: Combined triage findings from email and Slack
    - **timestamp**: Unix timestamp of report generation
    """
    return triage_report


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
