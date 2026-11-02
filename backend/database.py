# Database models and configuration
from sqlalchemy import create_engine, Column, Integer, Float, String, Boolean, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime
from pathlib import Path

# Database configuration with absolute path to prevent ghost databases
BACKEND_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BACKEND_DIR / "flowmind.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# Create engine and session
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class ActivityLog(Base):
    """Database model for activity tracking data"""
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    keystrokes = Column(Integer, default=0)
    scroll_speed = Column(Float, default=0.0)
    mouse_idle_time = Column(Integer, default=0)
    tab_switches = Column(Integer, default=0)
    tab_active = Column(Boolean, default=True)
    timestamp = Column(String, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    # Event mode fields
    session_type = Column(String, default="normal", nullable=True)
    participant_id = Column(String, nullable=True, index=True)
    # v2 signals
    tab_switch_rate = Column(Float, default=0.0, nullable=True)
    scroll_entropy = Column(Float, default=0.0, nullable=True)
    idle_ratio = Column(Float, default=0.0, nullable=True)
    dwell_time_mean = Column(Float, default=0.0, nullable=True)
    dwell_variance = Column(Float, default=0.0, nullable=True)
    back_nav_rate = Column(Float, default=0.0, nullable=True)
    click_burst_count = Column(Integer, default=0, nullable=True)
    copy_paste_rate = Column(Float, default=0.0, nullable=True)
    domain_type = Column(String, default="general", nullable=True)
    hour_of_day = Column(Integer, default=0, nullable=True)
    session_length_min = Column(Float, default=0.0, nullable=True)
    domain_diversity = Column(Integer, default=0, nullable=True)
    # v3 — computed after insert
    stress_score = Column(Float, nullable=True, default=None)
    pattern = Column(String, nullable=True, default=None)


class HITLLog(Base):
    """Database model for Human-In-The-Loop responses"""
    __tablename__ = "hitl_logs"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String, index=True)  # e.g., "PENDING", "IDLE", "APPROVED", etc.
    timestamp = Column(String, index=True)
    user_response = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class ConsentLog(Base):
    """Database model for participant consent tracking"""
    __tablename__ = "consent_logs"

    id = Column(Integer, primary_key=True, index=True)
    participant_id = Column(String, index=True)
    timestamp = Column(String, index=True)
    event_name = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class NASATLXLog(Base):
    """NASA Task Load Index survey responses"""
    __tablename__ = "nasa_tlx_logs"

    id = Column(Integer, primary_key=True, index=True)
    mental_demand = Column(Integer)    # 1-20 scale
    physical_demand = Column(Integer)  # 1-20 scale
    temporal_demand = Column(Integer)  # 1-20 scale
    performance = Column(Integer)      # 1-20 scale (lower = better)
    effort = Column(Integer)           # 1-20 scale
    frustration = Column(Integer)      # 1-20 scale
    overall_score = Column(Float)      # average of all six dimensions
    participant_id = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


# Create tables
Base.metadata.create_all(bind=engine)


def get_db():
    """Database session generator for dependency injection"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
