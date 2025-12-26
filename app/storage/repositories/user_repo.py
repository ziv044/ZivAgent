"""
User repository for data access.
"""

from typing import Optional
from datetime import datetime

from app.storage.json_store import stores
from app.models.user import User, UserCreate, UserUpdate


class UserRepository:
    """Repository for User entity."""

    def __init__(self):
        self.store = stores.users

    def get_by_id(self, id: str) -> Optional[User]:
        """Get user by ID."""
        data = self.store.get_by_id(id)
        return User(**data) if data else None

    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        data = self.store.find_one(lambda x: x.get('email') == email)
        return User(**data) if data else None

    def get_all(self):
        """Get all users."""
        return [User(**item) for item in self.store.get_all()]

    def create(self, data: UserCreate) -> User:
        """Create a new user."""
        user = User(**data.model_dump())
        self.store.create(user.model_dump())
        return user

    def update(self, id: str, updates: UserUpdate) -> Optional[User]:
        """Update a user."""
        update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
        update_data['updated_at'] = datetime.now()
        result = self.store.update(id, update_data)
        return User(**result) if result else None

    def delete(self, id: str) -> bool:
        """Delete a user."""
        return self.store.delete(id)

    def get_or_create_default(self, user_id: str, name: str = "Ziv") -> User:
        """Get existing user or create default one."""
        user = self.get_by_id(user_id)
        if not user:
            user = User(id=user_id, name=name)
            self.store.create(user.model_dump())
        return user


# Singleton instance
user_repository = UserRepository()
