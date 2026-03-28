# Database models and configuration
from sqlalchemy import create_engine, Column, Integer, Float, String, Boolean, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

# Database configuration
DATABASE_URL = "sqlite:///./flowmind.db"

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

    class Config:
        from_attributes = True


# Create tables
Base.metadata.create_all(bind=engine)


def get_db():
    """Database session generator for dependency injection"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
