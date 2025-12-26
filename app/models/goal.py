"""
Goal model for ZivAgent.
Supports goal tracking, progress logging, and target negotiation.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
import uuid


class GoalType(str, Enum):
    """Types of goals."""
    REDUCTION = "reduction"  # Smoking, drinking, screen time
    INCREASE = "increase"  # Exercise, water intake, savings
    HABIT = "habit"  # Build a new habit
    MILESTONE = "milestone"  # Reach a specific target


class GoalStatus(str, Enum):
    """Goal status."""
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class GoalTarget(BaseModel):
    """Target details for a goal."""
    metric: str  # What we're measuring
    target_value: float  # Target to reach
    current_value: float  # Current state
    unit: str  # cigarettes, times, km, hours, etc.
    direction: str = "decrease"  # "decrease" or "increase"


class GoalProgress(BaseModel):
    """Progress entry for a goal."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    goal_id: str
    recorded_at: datetime = Field(default_factory=datetime.now)
    value: float
    notes: Optional[str] = None
    mood: Optional[str] = None  # How user felt


class GoalMilestone(BaseModel):
    """Intermediate milestone for a goal."""
    target_value: float
    target_date: Optional[datetime] = None
    achieved: bool = False
    achieved_at: Optional[datetime] = None


class Goal(BaseModel):
    """Goal model."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    description: Optional[str] = None
    goal_type: GoalType

    # Target negotiation
    target: GoalTarget
    initial_value: float  # Starting point
    milestones: List[GoalMilestone] = Field(default_factory=list)

    # Timing
    start_date: datetime = Field(default_factory=datetime.now)
    target_date: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    # Status
    status: GoalStatus = GoalStatus.ACTIVE

    # Progress tracking
    check_in_frequency: str = "daily"  # How often to ask for updates
    last_check_in: Optional[datetime] = None
    current_streak: int = 0
    best_streak: int = 0

    # Motivation
    motivation: Optional[str] = None  # Why user wants this
    rewards: List[str] = Field(default_factory=list)
    obstacles: List[str] = Field(default_factory=list)

    # Progress history is stored separately but can be loaded
    progress_count: int = 0


class GoalCreate(BaseModel):
    """Schema for creating a goal."""
    title: str
    description: Optional[str] = None
    goal_type: GoalType
    target: GoalTarget
    initial_value: float
    target_date: Optional[datetime] = None
    check_in_frequency: str = "daily"
    motivation: Optional[str] = None


class GoalUpdate(BaseModel):
    """Schema for updating a goal."""
    title: Optional[str] = None
    description: Optional[str] = None
    target: Optional[GoalTarget] = None
    target_date: Optional[datetime] = None
    status: Optional[GoalStatus] = None
    check_in_frequency: Optional[str] = None
    motivation: Optional[str] = None


class GoalProgressCreate(BaseModel):
    """Schema for logging progress."""
    value: float
    notes: Optional[str] = None
    mood: Optional[str] = None
