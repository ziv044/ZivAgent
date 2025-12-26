"""
Reminder service for business logic.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from app.storage.repositories import reminder_repository
from app.models.reminder import (
    Reminder, ReminderCreate, ReminderUpdate, ReminderType, RecurrencePattern
)


class ReminderService:
    """Business logic for reminders."""

    def __init__(self):
        self.repo = reminder_repository

    def get_all(self, user_id: str) -> List[Reminder]:
        """Get all reminders for a user."""
        return self.repo.get_all(user_id)

    def get_active(self, user_id: str) -> List[Reminder]:
        """Get active (not completed) reminders."""
        return self.repo.get_active(user_id)

    def get_upcoming(self, user_id: str, hours: int = 24) -> List[Reminder]:
        """Get reminders due within specified hours."""
        return self.repo.get_upcoming(user_id, hours)

    def get_by_id(self, reminder_id: str) -> Optional[Reminder]:
        """Get a specific reminder."""
        return self.repo.get_by_id(reminder_id)

    def create(self, data: ReminderCreate, user_id: str) -> Reminder:
        """Create a new reminder."""
        return self.repo.create(data, user_id)

    def update(self, reminder_id: str, updates: ReminderUpdate) -> Optional[Reminder]:
        """Update a reminder."""
        return self.repo.update(reminder_id, updates)

    def complete(self, reminder_id: str) -> Optional[Reminder]:
        """
        Mark a reminder as completed.
        For recurring reminders, schedule the next occurrence.
        """
        reminder = self.repo.get_by_id(reminder_id)
        if not reminder:
            return None

        # Complete this instance
        completed = self.repo.complete(reminder_id)

        # If recurring, create next occurrence
        if reminder.reminder_type in [ReminderType.RECURRING, ReminderType.MAINTENANCE]:
            if reminder.recurrence:
                next_date = self._calculate_next_occurrence(
                    reminder.scheduled_at,
                    reminder.recurrence
                )

                if next_date:
                    # Create new reminder for next occurrence
                    new_reminder = ReminderCreate(
                        title=reminder.title,
                        description=reminder.description,
                        reminder_type=reminder.reminder_type,
                        scheduled_at=next_date,
                        recurrence=reminder.recurrence,
                        tags=reminder.tags,
                        notes=reminder.notes
                    )
                    self.repo.create(new_reminder, reminder.user_id)

        return completed

    def snooze(self, reminder_id: str, minutes: int = 15) -> Optional[Reminder]:
        """Snooze a reminder for specified minutes."""
        until = datetime.now() + timedelta(minutes=minutes)
        return self.repo.snooze(reminder_id, until)

    def delete(self, reminder_id: str) -> bool:
        """Delete a reminder."""
        return self.repo.delete(reminder_id)

    def _calculate_next_occurrence(
        self,
        current_date: datetime,
        pattern: RecurrencePattern
    ) -> Optional[datetime]:
        """Calculate the next occurrence based on recurrence pattern."""
        if pattern.frequency == "daily":
            return current_date + timedelta(days=pattern.interval)

        elif pattern.frequency == "weekly":
            return current_date + timedelta(weeks=pattern.interval)

        elif pattern.frequency == "monthly":
            return current_date + relativedelta(months=pattern.interval)

        elif pattern.frequency == "yearly":
            return current_date + relativedelta(years=pattern.interval)

        return None

    def suggest_frequency(self, task_type: str) -> Dict[str, Any]:
        """Suggest a frequency for common maintenance tasks."""
        suggestions = {
            "haircut": {
                "frequency": "weekly",
                "interval": 4,
                "description": "Every 4-6 weeks"
            },
            "dental": {
                "frequency": "monthly",
                "interval": 6,
                "description": "Every 6 months"
            },
            "dentist": {
                "frequency": "monthly",
                "interval": 6,
                "description": "Every 6 months"
            },
            "car_service": {
                "frequency": "monthly",
                "interval": 6,
                "description": "Every 6 months or 5000 km"
            },
            "oil_change": {
                "frequency": "monthly",
                "interval": 3,
                "description": "Every 3 months or 5000 km"
            },
            "ac_filter": {
                "frequency": "monthly",
                "interval": 1,
                "description": "Every 1-3 months"
            },
            "physical": {
                "frequency": "yearly",
                "interval": 1,
                "description": "Annual checkup"
            },
            "eye_exam": {
                "frequency": "yearly",
                "interval": 1,
                "description": "Annual eye exam"
            }
        }

        task_lower = task_type.lower().replace(" ", "_")
        for key, value in suggestions.items():
            if key in task_lower:
                return value

        return {
            "frequency": "monthly",
            "interval": 1,
            "description": "Monthly (adjust as needed)"
        }

    def get_stats(self, user_id: str) -> Dict[str, Any]:
        """Get reminder statistics for a user."""
        all_reminders = self.get_all(user_id)
        active = [r for r in all_reminders if r.is_active and not r.is_completed]
        completed = [r for r in all_reminders if r.is_completed]
        upcoming = self.get_upcoming(user_id, hours=48)

        return {
            "total": len(all_reminders),
            "active": len(active),
            "completed": len(completed),
            "upcoming_48h": len(upcoming),
            "by_type": {
                "one_time": len([r for r in active if r.reminder_type == ReminderType.ONE_TIME]),
                "recurring": len([r for r in active if r.reminder_type == ReminderType.RECURRING]),
                "maintenance": len([r for r in active if r.reminder_type == ReminderType.MAINTENANCE])
            }
        }


# Singleton instance
reminder_service = ReminderService()
