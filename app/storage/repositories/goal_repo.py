"""
Goal repository for data access.
"""

from typing import List, Optional
from datetime import datetime

from app.storage.json_store import stores, JSONStore
from app.models.goal import (
    Goal, GoalCreate, GoalUpdate, GoalProgress, GoalProgressCreate, GoalStatus
)


class GoalProgressRepository:
    """Repository for goal progress entries."""

    def __init__(self):
        # Progress stored in a separate file
        self.store = JSONStore('goal_progress.json')

    def get_for_goal(self, goal_id: str) -> List[GoalProgress]:
        """Get all progress entries for a goal."""
        data = self.store.find(lambda x: x.get('goal_id') == goal_id)
        # Sort by recorded_at
        data.sort(key=lambda x: x.get('recorded_at', ''))
        return [GoalProgress(**item) for item in data]

    def get_latest(self, goal_id: str) -> Optional[GoalProgress]:
        """Get the latest progress entry for a goal."""
        entries = self.get_for_goal(goal_id)
        return entries[-1] if entries else None

    def create(self, goal_id: str, data: GoalProgressCreate) -> GoalProgress:
        """Create a new progress entry."""
        progress = GoalProgress(goal_id=goal_id, **data.model_dump())
        self.store.create(progress.model_dump())
        return progress

    def count(self, goal_id: str) -> int:
        """Count progress entries for a goal."""
        return self.store.count(lambda x: x.get('goal_id') == goal_id)


class GoalRepository:
    """Repository for Goal entity."""

    def __init__(self):
        self.store = stores.goals
        self.progress_repo = GoalProgressRepository()

    def get_by_id(self, id: str) -> Optional[Goal]:
        """Get goal by ID."""
        data = self.store.get_by_id(id)
        if data:
            data['progress_count'] = self.progress_repo.count(id)
            return Goal(**data)
        return None

    def get_all(self, user_id: str) -> List[Goal]:
        """Get all goals for a user."""
        data = self.store.find(lambda x: x.get('user_id') == user_id)
        goals = []
        for item in data:
            item['progress_count'] = self.progress_repo.count(item['id'])
            goals.append(Goal(**item))
        return goals

    def get_active(self, user_id: str) -> List[Goal]:
        """Get active goals for a user."""
        data = self.store.find(
            lambda x: x.get('user_id') == user_id and
                      x.get('status') == GoalStatus.ACTIVE.value
        )
        goals = []
        for item in data:
            item['progress_count'] = self.progress_repo.count(item['id'])
            goals.append(Goal(**item))
        return goals

    def get_needing_checkin(self, user_id: str) -> List[Goal]:
        """Get goals that need a check-in."""
        active = self.get_active(user_id)
        now = datetime.now()

        needing_checkin = []
        for goal in active:
            if goal.last_check_in is None:
                needing_checkin.append(goal)
            else:
                # Check based on frequency
                hours_since = (now - goal.last_check_in).total_seconds() / 3600
                if goal.check_in_frequency == "daily" and hours_since >= 24:
                    needing_checkin.append(goal)
                elif goal.check_in_frequency == "weekly" and hours_since >= 168:
                    needing_checkin.append(goal)

        return needing_checkin

    def create(self, data: GoalCreate, user_id: str) -> Goal:
        """Create a new goal."""
        goal = Goal(user_id=user_id, **data.model_dump())
        self.store.create(goal.model_dump())
        return goal

    def update(self, id: str, updates: GoalUpdate) -> Optional[Goal]:
        """Update a goal."""
        update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
        update_data['updated_at'] = datetime.now()
        result = self.store.update(id, update_data)
        if result:
            result['progress_count'] = self.progress_repo.count(id)
            return Goal(**result)
        return None

    def log_progress(self, goal_id: str, data: GoalProgressCreate) -> GoalProgress:
        """Log progress for a goal."""
        progress = self.progress_repo.create(goal_id, data)

        # Update goal's last check-in and streak
        goal = self.get_by_id(goal_id)
        if goal:
            new_streak = goal.current_streak + 1
            best_streak = max(goal.best_streak, new_streak)

            # Update target's current value
            target_data = goal.target.model_dump()
            target_data['current_value'] = data.value

            self.store.update(goal_id, {
                'last_check_in': datetime.now(),
                'current_streak': new_streak,
                'best_streak': best_streak,
                'target': target_data,
                'progress_count': self.progress_repo.count(goal_id),
                'updated_at': datetime.now()
            })

        return progress

    def get_progress_history(self, goal_id: str) -> List[GoalProgress]:
        """Get progress history for a goal."""
        return self.progress_repo.get_for_goal(goal_id)

    def delete(self, id: str) -> bool:
        """Delete a goal."""
        # Also delete progress entries
        self.progress_repo.store.delete_many(lambda x: x.get('goal_id') == id)
        return self.store.delete(id)

    def count(self, user_id: str) -> int:
        """Count goals for a user."""
        return self.store.count(lambda x: x.get('user_id') == user_id)


# Singleton instances
goal_repository = GoalRepository()
goal_progress_repository = GoalProgressRepository()
