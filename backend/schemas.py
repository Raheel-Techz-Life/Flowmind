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
    timestamp: Optional[str] = None
    created_at: datetime


class AllDataResponse(BaseModel):
    """Response model for all activity data"""
    total_records: int
    data: list[ActivityResponse]


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    message: str


class HITLResponse(BaseModel):
    """Request model for HITL response data"""
    model_config = ConfigDict(populate_by_name=True)
    
    type: str
    timestamp: str
    userResponse: Optional[str] = None


class HITLLogResponse(BaseModel):
    """Response model for HITL log entries"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    type: str
    timestamp: str
    user_response: Optional[str] = None
    created_at: datetime


class HITLStatusResponse(BaseModel):
    """Response model for HITL status"""
    state: str
