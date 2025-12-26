"""
Reminder repository for data access.
"""

from typing import List, Optional
from datetime import datetime

from app.storage.json_store import stores
from app.models.reminder import Reminder, ReminderCreate, ReminderUpdate


class ReminderRepository:
    """Repository for Reminder entity."""

    def __init__(self):
        self.store = stores.reminders

    def get_by_id(self, id: str) -> Optional[Reminder]:
        """Get reminder by ID."""
        data = self.store.get_by_id(id)
        return Reminder(**data) if data else None

    def get_all(self, user_id: str) -> List[Reminder]:
        """Get all reminders for a user."""
        data = self.store.find(lambda x: x.get('user_id') == user_id)
        return [Reminder(**item) for item in data]

    def get_active(self, user_id: str) -> List[Reminder]:
        """Get active reminders for a user."""
        data = self.store.find(
            lambda x: x.get('user_id') == user_id and
                      x.get('is_active') and
                      not x.get('is_completed')
        )
        return [Reminder(**item) for item in data]

    def get_upcoming(self, user_id: str, hours: int = 24) -> List[Reminder]:
        """Get upcoming reminders within specified hours."""
        now = datetime.now()
        cutoff = datetime.now().replace(hour=now.hour + hours if now.hour + hours < 24 else 23)

        data = self.store.find(
            lambda x: (
                x.get('user_id') == user_id and
                x.get('is_active') and
                not x.get('is_completed')
            )
        )

        reminders = [Reminder(**item) for item in data]
        return [r for r in reminders if r.scheduled_at <= cutoff]

    def create(self, data: ReminderCreate, user_id: str) -> Reminder:
        """Create a new reminder."""
        reminder = Reminder(user_id=user_id, **data.model_dump())
        self.store.create(reminder.model_dump())
        return reminder

    def update(self, id: str, updates: ReminderUpdate) -> Optional[Reminder]:
        """Update a reminder."""
        update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
        update_data['updated_at'] = datetime.now()
        result = self.store.update(id, update_data)
        return Reminder(**result) if result else None

    def complete(self, id: str) -> Optional[Reminder]:
        """Mark a reminder as completed."""
        now = datetime.now()
        result = self.store.update(id, {
            'is_completed': True,
            'completed_at': now,
            'last_completed': now,
            'updated_at': now
        })
        return Reminder(**result) if result else None

    def snooze(self, id: str, until: datetime) -> Optional[Reminder]:
        """Snooze a reminder until a specific time."""
        result = self.store.update(id, {
            'snoozed_until': until,
            'updated_at': datetime.now()
        })
        return Reminder(**result) if result else None

    def delete(self, id: str) -> bool:
        """Delete a reminder."""
        return self.store.delete(id)

    def count(self, user_id: str) -> int:
        """Count reminders for a user."""
        return self.store.count(lambda x: x.get('user_id') == user_id)


# Singleton instance
reminder_repository = ReminderRepository()
