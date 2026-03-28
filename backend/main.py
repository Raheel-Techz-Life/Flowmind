# FastAPI application for Flowmind activity tracking
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime
import logging
from contextlib import asynccontextmanager

from database import get_db, ActivityLog, engine, Base
from schemas import ActivityData, ActivityResponse, AllDataResponse, HealthResponse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    # Startup
    logger.info("🚀 Flowmind Activity Tracker API started")
    logger.info("📊 Database: flowmind.db")
    logger.info("📍 API endpoints: /track (POST), /data (GET), /health (GET)")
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


@app.get("/data", response_model=AllDataResponse)
async def get_all_data(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Retrieve all stored activity data
    
    ### Query Parameters:
    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum number of records to return (default: 100, max: 1000)
    
    ### Returns:
    - Total number of records and paginated activity data
    """
    try:
        # Validate limit
        if limit > 1000:
            limit = 1000
        
        # Query all activity logs with pagination
        activities = db.query(ActivityLog).offset(skip).limit(limit).all()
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
