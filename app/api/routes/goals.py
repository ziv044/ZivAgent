"""
Goals API endpoints for ZivAgent.
"""

from fastapi import APIRouter, HTTPException
from typing import Optional

from app.config import get_settings
from app.core.goals.service import goal_service
from app.models.goal import GoalCreate, GoalUpdate, GoalProgressCreate

settings = get_settings()
router = APIRouter()


@router.get("")
async def list_goals(
    status: Optional[str] = None,
    limit: int = 50
):
    """
    List goals.

    Status filter: active, paused, completed, abandoned
    """
    user_id = settings.default_user_id

    if status == "active":
        goals = goal_service.get_active(user_id)
    else:
        goals = goal_service.get_all(user_id)
        if status:
            goals = [g for g in goals if g.status.value == status]

    goals = goals[:limit]

    return {
        "count": len(goals),
        "goals": [
            {
                "id": g.id,
                "title": g.title,
                "goal_type": g.goal_type.value,
                "status": g.status.value,
                "current_value": g.target.current_value,
                "target_value": g.target.target_value,
                "unit": g.target.unit,
                "streak": g.current_streak,
                "progress_count": g.progress_count
            }
            for g in goals
        ]
    }


@router.post("")
async def create_goal(data: GoalCreate):
    """
    Create a new goal.
    """
    goal = goal_service.create(data, settings.default_user_id)

    return {
        "success": True,
        "goal": {
            "id": goal.id,
            "title": goal.title,
            "initial_value": goal.initial_value,
            "target_value": goal.target.target_value,
            "unit": goal.target.unit
        }
    }


@router.get("/{goal_id}")
async def get_goal(goal_id: str):
    """
    Get a specific goal.
    """
    goal = goal_service.get_by_id(goal_id)

    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    return {
        "id": goal.id,
        "title": goal.title,
        "description": goal.description,
        "goal_type": goal.goal_type.value,
        "status": goal.status.value,
        "target": goal.target.model_dump(),
        "initial_value": goal.initial_value,
        "milestones": [m.model_dump() for m in goal.milestones],
        "start_date": goal.start_date.isoformat(),
        "target_date": goal.target_date.isoformat() if goal.target_date else None,
        "check_in_frequency": goal.check_in_frequency,
        "current_streak": goal.current_streak,
        "best_streak": goal.best_streak,
        "motivation": goal.motivation,
        "progress_count": goal.progress_count,
        "created_at": goal.created_at.isoformat()
    }


@router.put("/{goal_id}")
async def update_goal(goal_id: str, updates: GoalUpdate):
    """
    Update a goal.
    """
    goal = goal_service.update(goal_id, updates)

    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    return {
        "success": True,
        "goal": {
            "id": goal.id,
            "title": goal.title,
            "status": goal.status.value
        }
    }


@router.delete("/{goal_id}")
async def delete_goal(goal_id: str):
    """
    Delete a goal.
    """
    deleted = goal_service.delete(goal_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Goal not found")

    return {"success": True, "message": "Goal deleted"}


@router.post("/{goal_id}/progress")
async def log_progress(goal_id: str, data: GoalProgressCreate):
    """
    Log progress for a goal.
    """
    goal = goal_service.get_by_id(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    progress = goal_service.log_progress(
        goal_id=goal_id,
        value=data.value,
        notes=data.notes,
        mood=data.mood
    )

    return {
        "success": True,
        "progress": {
            "id": progress.id,
            "value": progress.value,
            "recorded_at": progress.recorded_at.isoformat()
        }
    }


@router.get("/{goal_id}/history")
async def get_progress_history(goal_id: str):
    """
    Get progress history for a goal.
    """
    history = goal_service.get_progress_history(goal_id)

    return {
        "count": len(history),
        "history": [
            {
                "id": p.id,
                "value": p.value,
                "notes": p.notes,
                "mood": p.mood,
                "recorded_at": p.recorded_at.isoformat()
            }
            for p in history
        ]
    }


@router.get("/{goal_id}/analytics")
async def get_goal_analytics(goal_id: str):
    """
    Get analytics for a goal.
    """
    analytics = goal_service.get_analytics(goal_id)

    if not analytics:
        raise HTTPException(status_code=404, detail="Goal not found")

    return analytics


@router.post("/{goal_id}/pause")
async def pause_goal(goal_id: str):
    """
    Pause a goal.
    """
    goal = goal_service.pause(goal_id)

    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    return {"success": True, "message": "Goal paused"}


@router.post("/{goal_id}/resume")
async def resume_goal(goal_id: str):
    """
    Resume a paused goal.
    """
    goal = goal_service.resume(goal_id)

    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    return {"success": True, "message": "Goal resumed"}


@router.get("/stats/summary")
async def get_goal_stats():
    """
    Get goal statistics.
    """
    stats = goal_service.get_stats(settings.default_user_id)
    return stats


@router.get("/needing/checkin")
async def get_goals_needing_checkin():
    """
    Get goals that need a check-in.
    """
    goals = goal_service.get_needing_checkin(settings.default_user_id)

    return {
        "count": len(goals),
        "goals": [
            {
                "id": g.id,
                "title": g.title,
                "last_check_in": g.last_check_in.isoformat() if g.last_check_in else None,
                "current_value": g.target.current_value,
                "target_value": g.target.target_value,
                "unit": g.target.unit
            }
            for g in goals
        ]
    }
