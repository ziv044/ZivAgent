"""
Goal service for business logic.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime

from app.storage.repositories import goal_repository
from app.models.goal import (
    Goal, GoalCreate, GoalUpdate, GoalProgress, GoalProgressCreate,
    GoalType, GoalStatus
)


class GoalService:
    """Business logic for goal tracking."""

    def __init__(self):
        self.repo = goal_repository

    def get_all(self, user_id: str) -> List[Goal]:
        """Get all goals for a user."""
        return self.repo.get_all(user_id)

    def get_active(self, user_id: str) -> List[Goal]:
        """Get active goals."""
        return self.repo.get_active(user_id)

    def get_by_id(self, goal_id: str) -> Optional[Goal]:
        """Get a specific goal."""
        return self.repo.get_by_id(goal_id)

    def get_needing_checkin(self, user_id: str) -> List[Goal]:
        """Get goals that need a progress check-in."""
        return self.repo.get_needing_checkin(user_id)

    def create(self, data: GoalCreate, user_id: str) -> Goal:
        """Create a new goal."""
        return self.repo.create(data, user_id)

    def update(self, goal_id: str, updates: GoalUpdate) -> Optional[Goal]:
        """Update a goal."""
        return self.repo.update(goal_id, updates)

    def log_progress(
        self,
        goal_id: str,
        value: float,
        notes: Optional[str] = None,
        mood: Optional[str] = None
    ) -> GoalProgress:
        """Log progress for a goal."""
        data = GoalProgressCreate(value=value, notes=notes, mood=mood)
        return self.repo.log_progress(goal_id, data)

    def get_progress_history(self, goal_id: str) -> List[GoalProgress]:
        """Get progress history for a goal."""
        return self.repo.get_progress_history(goal_id)

    def pause(self, goal_id: str) -> Optional[Goal]:
        """Pause a goal."""
        return self.repo.update(goal_id, GoalUpdate(status=GoalStatus.PAUSED))

    def resume(self, goal_id: str) -> Optional[Goal]:
        """Resume a paused goal."""
        return self.repo.update(goal_id, GoalUpdate(status=GoalStatus.ACTIVE))

    def complete(self, goal_id: str) -> Optional[Goal]:
        """Mark a goal as completed."""
        return self.repo.update(goal_id, GoalUpdate(status=GoalStatus.COMPLETED))

    def abandon(self, goal_id: str) -> Optional[Goal]:
        """Mark a goal as abandoned."""
        return self.repo.update(goal_id, GoalUpdate(status=GoalStatus.ABANDONED))

    def delete(self, goal_id: str) -> bool:
        """Delete a goal."""
        return self.repo.delete(goal_id)

    def get_analytics(self, goal_id: str) -> Dict[str, Any]:
        """Get analytics for a goal."""
        goal = self.repo.get_by_id(goal_id)
        if not goal:
            return {}

        history = self.get_progress_history(goal_id)

        # Calculate progress percentage
        if goal.target.direction == "decrease":
            progress_pct = (
                (goal.initial_value - goal.target.current_value) /
                (goal.initial_value - goal.target.target_value) * 100
            ) if goal.initial_value != goal.target.target_value else 100
        else:
            progress_pct = (
                (goal.target.current_value - goal.initial_value) /
                (goal.target.target_value - goal.initial_value) * 100
            ) if goal.target.target_value != goal.initial_value else 100

        progress_pct = max(0, min(100, progress_pct))

        # Calculate trend (last 7 entries)
        recent = history[-7:] if len(history) >= 7 else history
        trend = "stable"
        if len(recent) >= 2:
            avg_first = sum(p.value for p in recent[:len(recent)//2]) / (len(recent)//2)
            avg_second = sum(p.value for p in recent[len(recent)//2:]) / (len(recent) - len(recent)//2)

            if goal.target.direction == "decrease":
                if avg_second < avg_first * 0.95:
                    trend = "improving"
                elif avg_second > avg_first * 1.05:
                    trend = "declining"
            else:
                if avg_second > avg_first * 1.05:
                    trend = "improving"
                elif avg_second < avg_first * 0.95:
                    trend = "declining"

        # Days active
        days_active = (datetime.now() - goal.start_date).days

        return {
            "goal_id": goal_id,
            "title": goal.title,
            "progress_percentage": round(progress_pct, 1),
            "current_value": goal.target.current_value,
            "target_value": goal.target.target_value,
            "initial_value": goal.initial_value,
            "unit": goal.target.unit,
            "current_streak": goal.current_streak,
            "best_streak": goal.best_streak,
            "total_check_ins": len(history),
            "days_active": days_active,
            "trend": trend,
            "status": goal.status.value
        }

    def get_stats(self, user_id: str) -> Dict[str, Any]:
        """Get goal statistics for a user."""
        all_goals = self.get_all(user_id)
        active = [g for g in all_goals if g.status == GoalStatus.ACTIVE]
        completed = [g for g in all_goals if g.status == GoalStatus.COMPLETED]

        # Total check-ins across all goals
        total_checkins = sum(g.progress_count for g in all_goals)

        return {
            "total": len(all_goals),
            "active": len(active),
            "completed": len(completed),
            "paused": len([g for g in all_goals if g.status == GoalStatus.PAUSED]),
            "abandoned": len([g for g in all_goals if g.status == GoalStatus.ABANDONED]),
            "total_check_ins": total_checkins,
            "completion_rate": round(len(completed) / len(all_goals) * 100, 1) if all_goals else 0,
            "by_type": {
                "reduction": len([g for g in active if g.goal_type == GoalType.REDUCTION]),
                "increase": len([g for g in active if g.goal_type == GoalType.INCREASE]),
                "habit": len([g for g in active if g.goal_type == GoalType.HABIT]),
                "milestone": len([g for g in active if g.goal_type == GoalType.MILESTONE])
            }
        }


# Singleton instance
goal_service = GoalService()
