# Pydantic models for request/response validation
from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional, Literal
from datetime import datetime


class ActivityData(BaseModel):
    """Request model for activity tracking data from Chrome extension"""
    keystrokes: int
    scroll_speed: float
    mouse_idle_time: int
    tab_switches: int
    tab_active: bool
    timestamp: Optional[str] = None
    session_type: Optional[str] = "normal"   # "normal" or "event"
    participant_id: Optional[str] = None
    profile: Optional[str] = "default"       # Developer / Manager / Student / Default
    app_context: Optional[str] = None        # coding / design / writing / communication / entertainment / general
    # v2 signals
    tab_switch_rate: float = 0.0
    scroll_entropy: float = 0.0
    idle_ratio: float = 0.0
    dwell_time_mean: float = 0.0
    dwell_variance: float = 0.0
    back_nav_rate: float = 0.0
    click_burst_count: int = 0
    copy_paste_rate: float = 0.0
    domain_type: str = "general"
    hour_of_day: int = 0
    session_length_min: float = 0.0
    domain_diversity: int = 0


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
    session_type: Optional[str] = None
    participant_id: Optional[str] = None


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


class ConsentData(BaseModel):
    """Request model for participant consent logging"""
    participant_id: str
    timestamp: str
    event_name: str


class ConsentResponse(BaseModel):
    """Response model for consent logging"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    participant_id: str
    timestamp: str
    event_name: str
    created_at: datetime


class NASATLXData(BaseModel):
    """NASA Task Load Index survey submission (1-20 scale per dimension)"""
    mental_demand: int
    physical_demand: int
    temporal_demand: int
    performance: int
    effort: int
    frustration: int
    participant_id: Optional[str] = None

    @field_validator('mental_demand', 'physical_demand', 'temporal_demand',
                     'performance', 'effort', 'frustration')
    @classmethod
    def clamp_1_to_20(cls, v: int) -> int:
        if v < 1 or v > 20:
            raise ValueError('NASA-TLX dimensions must be between 1 and 20')
        return v


class NASATLXResponse(BaseModel):
    """Response model for NASA-TLX submission"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    mental_demand: int
    physical_demand: int
    temporal_demand: int
    performance: int
    effort: int
    frustration: int
    overall_score: float
    participant_id: Optional[str] = None
    created_at: datetime


class DNDStatus(BaseModel):
    """Do-Not-Disturb state"""
    enabled: bool
    until: Optional[str] = None   # ISO timestamp when DND expires; None = indefinite
