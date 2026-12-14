"""Segregated repository interfaces (SOLID: ISP & DIP)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import List, Optional

from models.appointment import Appointment
from models.event import Event
from models.finance import Budget, Expense
from models.goal import Goal
from models.task import Task
from models.user import User


class IUserRepository(ABC):
    """Persistence contract for User accounts."""

    @abstractmethod
    def create(self, user: User) -> User:
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, user_id: int) -> Optional[User]:
        raise NotImplementedError

    @abstractmethod
    def get_by_email(self, email: str) -> Optional[User]:
        raise NotImplementedError

    @abstractmethod
    def update(self, user: User) -> bool:
        raise NotImplementedError


class IScheduleRepository(ABC):
    """Persistence contract for Appointments, Tasks, and Events (user-scoped)."""

    # --- Appointments ---
    @abstractmethod
    def create_appointment(self, appointment: Appointment) -> Appointment:
        raise NotImplementedError

    @abstractmethod
    def get_appointment(self, user_id: int, item_id: int) -> Optional[Appointment]:
        raise NotImplementedError

    @abstractmethod
    def list_appointments(
        self,
        user_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[Appointment]:
        raise NotImplementedError

    @abstractmethod
    def update_appointment(self, appointment: Appointment) -> bool:
        raise NotImplementedError

    @abstractmethod
    def delete_appointment(self, user_id: int, item_id: int) -> bool:
        raise NotImplementedError

    # --- Tasks ---
    @abstractmethod
    def create_task(self, task: Task) -> Task:
        raise NotImplementedError

    @abstractmethod
    def get_task(self, user_id: int, item_id: int) -> Optional[Task]:
        raise NotImplementedError

    @abstractmethod
    def list_tasks(self, user_id: int) -> List[Task]:
        raise NotImplementedError

    @abstractmethod
    def update_task(self, task: Task) -> bool:
        raise NotImplementedError

    @abstractmethod
    def delete_task(self, user_id: int, item_id: int) -> bool:
        raise NotImplementedError

    # --- Events ---
    @abstractmethod
    def create_event(self, event: Event) -> Event:
        raise NotImplementedError

    @abstractmethod
    def get_event(self, user_id: int, item_id: int) -> Optional[Event]:
        raise NotImplementedError

    @abstractmethod
    def list_events(
        self,
        user_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[Event]:
        raise NotImplementedError

    @abstractmethod
    def update_event(self, event: Event) -> bool:
        raise NotImplementedError

    @abstractmethod
    def delete_event(self, user_id: int, item_id: int) -> bool:
        raise NotImplementedError


class IGoalRepository(ABC):
    """Persistence contract for Personal Goals (user-scoped)."""

    @abstractmethod
    def create(self, goal: Goal) -> Goal:
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, user_id: int, goal_id: int) -> Optional[Goal]:
        raise NotImplementedError

    @abstractmethod
    def list_by_user(self, user_id: int) -> List[Goal]:
        raise NotImplementedError

    @abstractmethod
    def update(self, goal: Goal) -> bool:
        raise NotImplementedError

    @abstractmethod
    def delete(self, user_id: int, goal_id: int) -> bool:
        raise NotImplementedError


class IBudgetRepository(ABC):
    """Persistence contract for Budgets and Expenses (user-scoped)."""

    # --- Budgets ---
    @abstractmethod
    def create_budget(self, budget: Budget) -> Budget:
        raise NotImplementedError

    @abstractmethod
    def get_budget(self, user_id: int, budget_id: int) -> Optional[Budget]:
        raise NotImplementedError

    @abstractmethod
    def list_budgets(self, user_id: int) -> List[Budget]:
        raise NotImplementedError

    @abstractmethod
    def update_budget(self, budget: Budget) -> bool:
        raise NotImplementedError

    @abstractmethod
    def delete_budget(self, user_id: int, budget_id: int) -> bool:
        raise NotImplementedError

    # --- Expenses ---
    @abstractmethod
    def create_expense(self, expense: Expense) -> Expense:
        raise NotImplementedError

    @abstractmethod
    def get_expense(self, user_id: int, expense_id: int) -> Optional[Expense]:
        raise NotImplementedError

    @abstractmethod
    def list_expenses(
        self,
        user_id: int,
        category: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[Expense]:
        raise NotImplementedError

    @abstractmethod
    def update_expense(self, expense: Expense) -> bool:
        raise NotImplementedError

    @abstractmethod
    def delete_expense(self, user_id: int, expense_id: int) -> bool:
        raise NotImplementedError

    @abstractmethod
    def calculate_spent_for_budget(self, budget: Budget) -> float:
        raise NotImplementedError
