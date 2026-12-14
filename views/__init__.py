"""Console (CLI) presentation layer for the Personal Assistant Application."""

from .auth_view import AuthView
from .schedule_view import ScheduleView
from .goal_budget_view import GoalBudgetView
from .dashboard_view import DashboardView

__all__ = [
    "AuthView",
    "ScheduleView",
    "GoalBudgetView",
    "DashboardView",
]
