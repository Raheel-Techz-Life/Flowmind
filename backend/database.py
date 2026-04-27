# Database models and configuration
from sqlalchemy import create_engine, Column, Integer, Float, String, Boolean, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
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


class HITLLog(Base):
    """Database model for Human-In-The-Loop responses"""
    __tablename__ = "hitl_logs"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String, index=True)  # e.g., "PENDING", "IDLE", "APPROVED", etc.
    timestamp = Column(String, index=True)
    user_response = Column(String, nullable=True)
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
