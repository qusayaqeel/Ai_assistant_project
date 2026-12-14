"""Personal goal management controller (FR7, FR8, FR15)."""

from __future__ import annotations

from datetime import date
from typing import List, Optional

from models.goal import Goal
from repositories.interfaces import IGoalRepository


class GoalController:
    """Manages personal goals, progress updates, and filtered goal summaries."""

    def __init__(self, goal_repo: IGoalRepository) -> None:
        self._repo = goal_repo

    def add_goal(
        self,
        user_id: int,
        title: str,
        category: str,
        target_date: date,
        description: str = "",
        allow_past_date: bool = False,
        reference_date: Optional[date] = None,
    ) -> Goal:
        """Create a new personal goal starting at 0% (Not Started) (FR7)."""
        today = reference_date or date.today()
        if not allow_past_date and target_date < today:
            raise ValueError("Goal target date cannot be in the past.")

        goal = Goal(
            user_id=user_id,
            title=title,
            category=category,
            target_date=target_date,
            description=description,
            progress=0.0,
        )
        return self._repo.create(goal)

    def get_goals(
        self,
        user_id: int,
        status: Optional[str] = None,
        category: Optional[str] = None,
        period_start: Optional[date] = None,
        period_end: Optional[date] = None,
    ) -> List[Goal]:
        """List goals for the user with optional status, category, and period filters (FR15)."""
        if period_start and period_end and period_start > period_end:
            raise ValueError("Filter start date cannot be after end date.")

        goals = self._repo.list_by_user(user_id)
        if status:
            target_status = status.strip().lower()
            goals = [g for g in goals if g.get_status().lower() == target_status]
        if category:
            target_cat = category.strip().lower()
            goals = [g for g in goals if g.category.lower() == target_cat]
        if period_start:
            goals = [g for g in goals if g.target_date >= period_start]
        if period_end:
            goals = [g for g in goals if g.target_date <= period_end]
        return goals

    def update_goal_progress(
        self, user_id: int, goal_id: int, progress: float
    ) -> Goal:
        """Update goal completion percentage (0-100%); auto-completes at 100% (FR8)."""
        goal = self._repo.get_by_id(user_id, goal_id)
        if goal is None:
            raise ValueError("Goal not found.")
        goal.update_progress(progress)
        self._repo.update(goal)
        return goal

    def edit_goal(
        self,
        user_id: int,
        goal_id: int,
        title: Optional[str] = None,
        category: Optional[str] = None,
        target_date: Optional[date] = None,
        description: Optional[str] = None,
    ) -> Goal:
        goal = self._repo.get_by_id(user_id, goal_id)
        if goal is None:
            raise ValueError("Goal not found.")
        if title is not None:
            goal.title = title
        if category is not None:
            goal.category = category
        if target_date is not None:
            goal.target_date = target_date
        if description is not None:
            goal.description = description
        self._repo.update(goal)
        return goal

    def delete_goal(self, user_id: int, goal_id: int) -> bool:
        return self._repo.delete(user_id, goal_id)
