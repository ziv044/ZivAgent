"""
Calendar event model for ZivAgent (mock calendar).
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class EventType(str, Enum):
    """Types of calendar events."""
    REMINDER = "reminder"
    GOAL_CHECK_IN = "goal_check_in"
    APPOINTMENT = "appointment"
    TASK = "task"
    OTHER = "other"


class CalendarEvent(BaseModel):
    """Calendar event model."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str

    # Event details
    title: str
    description: Optional[str] = None
    event_type: EventType = EventType.OTHER

    # Timing
    start_time: datetime
    end_time: Optional[datetime] = None
    all_day: bool = False

    # Recurrence (simple for mock)
    is_recurring: bool = False
    recurrence_rule: Optional[str] = None  # Simple string like "weekly", "monthly"

    # Links to other entities
    reminder_id: Optional[str] = None
    goal_id: Optional[str] = None

    # Metadata
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    completed: bool = False
    notes: Optional[str] = None


class CalendarEventCreate(BaseModel):
    """Schema for creating a calendar event."""
    title: str
    description: Optional[str] = None
    event_type: EventType = EventType.OTHER
    start_time: datetime
    end_time: Optional[datetime] = None
    all_day: bool = False
    reminder_id: Optional[str] = None
    goal_id: Optional[str] = None


class CalendarEventUpdate(BaseModel):
    """Schema for updating a calendar event."""
    title: Optional[str] = None
    description: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    completed: Optional[bool] = None
    notes: Optional[str] = None
