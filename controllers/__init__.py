"""Controllers encapsulating application business logic (MVC + SOLID DIP)."""

from .auth_controller import AuthController
from .schedule_controller import ScheduleController
from .goal_controller import GoalController
from .budget_controller import BudgetController
from .dashboard_controller import DashboardController

__all__ = [
    "AuthController",
    "ScheduleController",
    "GoalController",
    "BudgetController",
    "DashboardController",
]
