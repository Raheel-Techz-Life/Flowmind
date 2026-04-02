# Pydantic models for request/response validation
from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class ActivityData(BaseModel):
    """Request model for activity tracking data from Chrome extension"""
    keystrokes: int
    scroll_speed: float
    mouse_idle_time: int
    tab_switches: int
    tab_active: bool
    timestamp: Optional[str] = None


class ActivityResponse(BaseModel):
    """Response model for activity data"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    keystrokes: int
    scroll_speed: float
    mouse_idle_time: int
    tab_switches: int
    tab_active: bool
    timestamp: str
    created_at: datetime


class AllDataResponse(BaseModel):
    """Response model for all activity data"""
    total_records: int
    data: list[ActivityResponse]


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    message: str
