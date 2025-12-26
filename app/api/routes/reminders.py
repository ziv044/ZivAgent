"""
Reminders API endpoints for ZivAgent.
"""

from fastapi import APIRouter, HTTPException
from typing import Optional, List
from datetime import datetime

from app.config import get_settings
from app.core.reminders.service import reminder_service
from app.models.reminder import ReminderCreate, ReminderUpdate

settings = get_settings()
router = APIRouter()


@router.get("")
async def list_reminders(
    filter: str = "active",
    limit: int = 50
):
    """
    List reminders.

    Filter options: all, active, upcoming, completed
    """
    user_id = settings.default_user_id

    if filter == "active":
        reminders = reminder_service.get_active(user_id)
    elif filter == "upcoming":
        reminders = reminder_service.get_upcoming(user_id, hours=168)
    else:
        reminders = reminder_service.get_all(user_id)

    # Sort by scheduled_at
    reminders.sort(key=lambda r: r.scheduled_at)
    reminders = reminders[:limit]

    return {
        "count": len(reminders),
        "reminders": [
            {
                "id": r.id,
                "title": r.title,
                "description": r.description,
                "scheduled_at": r.scheduled_at.isoformat(),
                "reminder_type": r.reminder_type.value,
                "is_active": r.is_active,
                "is_completed": r.is_completed,
                "tags": r.tags
            }
            for r in reminders
        ]
    }


@router.post("")
async def create_reminder(data: ReminderCreate):
    """
    Create a new reminder.
    """
    reminder = reminder_service.create(data, settings.default_user_id)

    return {
        "success": True,
        "reminder": {
            "id": reminder.id,
            "title": reminder.title,
            "scheduled_at": reminder.scheduled_at.isoformat()
        }
    }


@router.get("/{reminder_id}")
async def get_reminder(reminder_id: str):
    """
    Get a specific reminder.
    """
    reminder = reminder_service.get_by_id(reminder_id)

    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")

    return {
        "id": reminder.id,
        "title": reminder.title,
        "description": reminder.description,
        "scheduled_at": reminder.scheduled_at.isoformat(),
        "reminder_type": reminder.reminder_type.value,
        "recurrence": reminder.recurrence.model_dump() if reminder.recurrence else None,
        "is_active": reminder.is_active,
        "is_completed": reminder.is_completed,
        "completed_at": reminder.completed_at.isoformat() if reminder.completed_at else None,
        "tags": reminder.tags,
        "notes": reminder.notes,
        "created_at": reminder.created_at.isoformat()
    }


@router.put("/{reminder_id}")
async def update_reminder(reminder_id: str, updates: ReminderUpdate):
    """
    Update a reminder.
    """
    reminder = reminder_service.update(reminder_id, updates)

    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")

    return {
        "success": True,
        "reminder": {
            "id": reminder.id,
            "title": reminder.title,
            "scheduled_at": reminder.scheduled_at.isoformat()
        }
    }


@router.delete("/{reminder_id}")
async def delete_reminder(reminder_id: str):
    """
    Delete a reminder.
    """
    deleted = reminder_service.delete(reminder_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Reminder not found")

    return {"success": True, "message": "Reminder deleted"}


@router.post("/{reminder_id}/complete")
async def complete_reminder(reminder_id: str):
    """
    Mark a reminder as completed.
    """
    reminder = reminder_service.complete(reminder_id)

    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")

    return {
        "success": True,
        "message": f"Completed: {reminder.title}"
    }


@router.post("/{reminder_id}/snooze")
async def snooze_reminder(reminder_id: str, minutes: int = 15):
    """
    Snooze a reminder.
    """
    reminder = reminder_service.snooze(reminder_id, minutes)

    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")

    return {
        "success": True,
        "snoozed_until": reminder.snoozed_until.isoformat() if reminder.snoozed_until else None
    }


@router.get("/stats/summary")
async def get_reminder_stats():
    """
    Get reminder statistics.
    """
    stats = reminder_service.get_stats(settings.default_user_id)
    return stats


@router.get("/suggest/frequency")
async def suggest_frequency(task_type: str):
    """
    Get suggested frequency for a maintenance task.
    """
    suggestion = reminder_service.suggest_frequency(task_type)
    return suggestion
