"""Personal dashboard and filterable summaries controller (FR14, FR15)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from models.goal import Goal
from models.scheduled_item import ScheduledItem
from repositories.interfaces import IBudgetRepository, IGoalRepository, IScheduleRepository
from .budget_controller import BudgetController
from .goal_controller import GoalController
from .schedule_controller import ScheduleController


class DashboardController:
    """Aggregates upcoming items, tasks, goals, budgets, and alerts for a user.

    Demonstrates OCP & LSP by handling Appointment, Task, and Event
    polymorphically through the ScheduledItem abstraction.
    """

    DEFAULT_HORIZON_DAYS = 7

    def __init__(
        self,
        schedule_repo: IScheduleRepository,
        goal_repo: IGoalRepository,
        budget_repo: IBudgetRepository,
    ) -> None:
        self._schedule_repo = schedule_repo
        self._schedule_ctrl = ScheduleController(schedule_repo)
        self._goal_ctrl = GoalController(goal_repo)
        self._budget_ctrl = BudgetController(budget_repo)

    def get_dashboard_data(
        self, user_id: int, now: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Build the FR14 personal dashboard overview for `user_id`."""
        current_dt = now or datetime.now()
        today = current_dt.date()
        horizon_end = today + timedelta(days=self.DEFAULT_HORIZON_DAYS)

        # Upcoming appointments and events within the next 7 days (polymorphic list)
        upcoming_appts = self._schedule_repo.list_appointments(
            user_id, start_date=today, end_date=horizon_end
        )
        upcoming_events = self._schedule_repo.list_events(
            user_id, start_date=today, end_date=horizon_end
        )
        upcoming_items: List[ScheduledItem] = [*upcoming_appts, *upcoming_events]
        upcoming_items.sort(key=lambda item: item.date)

        # Pending & Overdue tasks (with automatic overdue refresh)
        all_tasks = self._schedule_ctrl.get_tasks(user_id, reference_date=today)
        open_tasks = [t for t in all_tasks if t.status in ("Pending", "In Progress", "Overdue")]

        # Active goals (Not Started or In Progress)
        all_goals = self._goal_ctrl.get_goals(user_id)
        active_goals = [g for g in all_goals if g.get_status() != "Completed"]

        # Current budgets & active in-app alerts
        budgets = self._budget_ctrl.get_budgets(user_id)
        budget_alerts = self._budget_ctrl.get_active_budget_alerts(user_id)
        event_notifications = [
            msg for _, msg in self._schedule_ctrl.get_due_notifications(user_id, now=current_dt)
        ]

        return {
            "upcoming_items": upcoming_items,
            "upcoming_summaries": [item.get_summary() for item in upcoming_items],
            "open_tasks": open_tasks,
            "task_summaries": [task.get_summary() for task in open_tasks],
            "active_goals": active_goals,
            "budgets": budgets,
            "alerts": [*event_notifications, *budget_alerts],
        }

    def get_goal_summary(
        self,
        user_id: int,
        status: Optional[str] = None,
        category: Optional[str] = None,
        period_start: Optional[date] = None,
        period_end: Optional[date] = None,
    ) -> List[Goal]:
        """Filterable goal progress summary (FR15)."""
        return self._goal_ctrl.get_goals(
            user_id=user_id,
            status=status,
            category=category,
            period_start=period_start,
            period_end=period_end,
        )

    def get_financial_summary(
        self,
        user_id: int,
        category: Optional[str] = None,
        period_start: Optional[date] = None,
        period_end: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Filterable financial activity summary (FR15)."""
        return self._budget_ctrl.get_financial_summary(
            user_id=user_id,
            category=category,
            period_start=period_start,
            period_end=period_end,
        )
