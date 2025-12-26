"""
Reminder model for ZivAgent.
Supports one-time, recurring, and maintenance reminders.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class ReminderType(str, Enum):
    """Types of reminders."""
    ONE_TIME = "one_time"
    RECURRING = "recurring"
    MAINTENANCE = "maintenance"  # Haircut, car service, dentist, etc.


class RecurrencePattern(BaseModel):
    """Pattern for recurring reminders."""
    frequency: str  # daily, weekly, monthly, yearly, custom
    interval: int = 1  # Every N frequency units
    days_of_week: Optional[List[int]] = None  # For weekly (0=Monday, 6=Sunday)
    day_of_month: Optional[int] = None  # For monthly
    end_date: Optional[datetime] = None
    occurrences: Optional[int] = None  # Max occurrences


class Reminder(BaseModel):
    """Reminder model."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    description: Optional[str] = None
    reminder_type: ReminderType = ReminderType.ONE_TIME

    # Timing
    scheduled_at: datetime
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    # Recurrence
    recurrence: Optional[RecurrencePattern] = None

    # Status
    is_active: bool = True
    is_completed: bool = False
    completed_at: Optional[datetime] = None
    snoozed_until: Optional[datetime] = None

    # Maintenance-specific fields
    last_completed: Optional[datetime] = None
    average_frequency_days: Optional[int] = None  # Learned from user

    # Metadata
    tags: List[str] = Field(default_factory=list)
    notes: Optional[str] = None

    # Smart features
    auto_suggested: bool = False  # Was this suggested by the agent?
    suggested_frequency: Optional[str] = None


class ReminderCreate(BaseModel):
    """Schema for creating a reminder."""
    title: str
    description: Optional[str] = None
    reminder_type: ReminderType = ReminderType.ONE_TIME
    scheduled_at: datetime
    recurrence: Optional[RecurrencePattern] = None
    tags: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class ReminderUpdate(BaseModel):
    """Schema for updating a reminder."""
    title: Optional[str] = None
    description: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    recurrence: Optional[RecurrencePattern] = None
    is_active: Optional[bool] = None
    tags: Optional[List[str]] = None
    notes: Optional[str] = None
