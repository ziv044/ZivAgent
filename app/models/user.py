"""
User model for ZivAgent.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
import uuid


class UserProfile(BaseModel):
    """Extended profile information inferred from conversations."""
    occupation: Optional[str] = None
    interests: List[str] = Field(default_factory=list)
    family_info: Dict[str, Any] = Field(default_factory=dict)
    health_info: Dict[str, Any] = Field(default_factory=dict)
    financial_profile: Dict[str, Any] = Field(default_factory=dict)


class User(BaseModel):
    """User model."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: Optional[str] = None
    timezone: str = "UTC"
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    preferences: Dict[str, Any] = Field(default_factory=dict)
    profile: UserProfile = Field(default_factory=UserProfile)

    def model_dump(self, **kwargs) -> Dict[str, Any]:
        """Convert to dictionary with datetime serialization."""
        data = super().model_dump(**kwargs)
        return data


class UserCreate(BaseModel):
    """Schema for creating a user."""
    name: str
    email: Optional[str] = None
    timezone: str = "UTC"


class UserUpdate(BaseModel):
    """Schema for updating a user."""
    name: Optional[str] = None
    email: Optional[str] = None
    timezone: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None
