"""Budget and Expense domain models with financial calculations and alerts."""

from __future__ import annotations

from datetime import date
from typing import Optional


class Expense:
    """A manually recorded personal expense (FR12)."""

    def __init__(
        self,
        user_id: int,
        amount: float,
        expense_date: date,
        category: str,
        description: str = "",
        budget_id: Optional[int] = None,
        expense_id: Optional[int] = None,
    ) -> None:
        self._expense_id: Optional[int] = expense_id
        self._user_id: int = user_id
        self._budget_id: Optional[int] = budget_id
        self.amount = amount
        self.date = expense_date
        self.category = category
        self.description = description

    @property
    def expense_id(self) -> Optional[int]:
        return self._expense_id

    @expense_id.setter
    def expense_id(self, value: int) -> None:
        self._expense_id = value

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def budget_id(self) -> Optional[int]:
        return self._budget_id

    @budget_id.setter
    def budget_id(self, value: Optional[int]) -> None:
        self._budget_id = value

    @property
    def amount(self) -> float:
        return self._amount

    @amount.setter
    def amount(self, value: float) -> None:
        if value <= 0:
            raise ValueError("Expense amount must be greater than zero.")
        self._amount = round(float(value), 2)

    @property
    def date(self) -> date:
        return self._date

    @date.setter
    def date(self, value: date) -> None:
        if not isinstance(value, date):
            raise ValueError("Expense date must be a valid date object.")
        self._date = value

    @property
    def category(self) -> str:
        return self._category

    @category.setter
    def category(self, value: str) -> None:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("Expense category cannot be empty.")
        self._category = cleaned

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str) -> None:
        self._description = (value or "").strip()

    def edit(
        self,
        amount: float,
        expense_date: date,
        category: str,
        description: str = "",
    ) -> None:
        """Update expense fields with validation."""
        self.amount = amount
        self.date = expense_date
        self.category = category
        self.description = description


class Budget:
    """A spending limit for a chosen period and category (FR11, FR13)."""

    DEFAULT_THRESHOLD = 80.0

    def __init__(
        self,
        user_id: int,
        category: str,
        period_start: date,
        period_end: date,
        limit_amount: float,
        threshold: float = DEFAULT_THRESHOLD,
        spent: float = 0.0,
        budget_id: Optional[int] = None,
    ) -> None:
        self._budget_id: Optional[int] = budget_id
        self._user_id: int = user_id
        self.category = category
        self._validate_period(period_start, period_end)
        self._period_start: date = period_start
        self._period_end: date = period_end
        self.limit_amount = limit_amount
        self.threshold = threshold
        self._spent: float = round(max(0.0, float(spent)), 2)

    @staticmethod
    def _validate_period(period_start: date, period_end: date) -> None:
        if not isinstance(period_start, date) or not isinstance(period_end, date):
            raise ValueError("Budget start and end dates must be valid dates.")
        if period_end < period_start:
            raise ValueError("Budget end date cannot be earlier than start date.")

    @property
    def budget_id(self) -> Optional[int]:
        return self._budget_id

    @budget_id.setter
    def budget_id(self, value: int) -> None:
        self._budget_id = value

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def category(self) -> str:
        return self._category

    @category.setter
    def category(self, value: str) -> None:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("Budget category cannot be empty.")
        self._category = cleaned

    @property
    def period_start(self) -> date:
        return self._period_start

    @property
    def period_end(self) -> date:
        return self._period_end

    def set_period(self, period_start: date, period_end: date) -> None:
        self._validate_period(period_start, period_end)
        self._period_start = period_start
        self._period_end = period_end

    @property
    def limit_amount(self) -> float:
        return self._limit_amount

    @limit_amount.setter
    def limit_amount(self, value: float) -> None:
        if value <= 0:
            raise ValueError("Budget limit must be greater than zero.")
        self._limit_amount = round(float(value), 2)

    @property
    def threshold(self) -> float:
        return self._threshold

    @threshold.setter
    def threshold(self, value: float) -> None:
        if value < 1 or value > 100:
            raise ValueError("Warning threshold must be between 1% and 100%.")
        self._threshold = round(float(value), 2)

    @property
    def spent(self) -> float:
        return self._spent

    @spent.setter
    def spent(self, value: float) -> None:
        self._spent = round(max(0.0, float(value)), 2)

    def matches_expense(self, expense: Expense) -> bool:
        """Return True if an expense falls within this budget's category and period."""
        return (
            expense.category.lower() == self._category.lower()
            and self._period_start <= expense.date <= self._period_end
        )

    def add_expense(self, expense: Expense) -> None:
        """Add an expense amount to this budget's spent total."""
        self._spent = round(self._spent + expense.amount, 2)

    def calculate_remaining(self) -> float:
        """Return remaining budget (Limit - Spent); negative when exceeded."""
        return round(self._limit_amount - self._spent, 2)

    def utilization_percent(self) -> float:
        """Return spending as a percentage of the budget limit."""
        return round((self._spent / self._limit_amount) * 100.0, 2)

    def check_threshold(self) -> bool:
        """Return True if spending has reached or exceeded the warning threshold."""
        return self.utilization_percent() >= self._threshold

    def is_exceeded(self) -> bool:
        """Return True if spending strictly exceeds 100% of the budget limit."""
        return self._spent > self._limit_amount

    def get_status(self) -> str:
        """Derive lifecycle state per Section 14.3 Budget State Transition Diagram."""
        if self.is_exceeded():
            return "Exceeded"
        if self.check_threshold():
            return "Threshold Reached"
        return "Within Budget"

    def get_alert_message(self) -> Optional[str]:
        """Return an in-app alert string if threshold reached or budget exceeded."""
        status = self.get_status()
        pct = self.utilization_percent()
        if status == "Exceeded":
            return (
                f"BUDGET EXCEEDED [{self._category}]: Spent {self._spent:.2f} / "
                f"{self._limit_amount:.2f} ({pct:.1f}%), remaining {self.calculate_remaining():.2f}."
            )
        if status == "Threshold Reached":
            return (
                f"THRESHOLD WARNING [{self._category}]: Spent {self._spent:.2f} / "
                f"{self._limit_amount:.2f} ({pct:.1f}% >= {self._threshold:.0f}% threshold), "
                f"remaining {self.calculate_remaining():.2f}."
            )
        return None

    def get_summary(self) -> str:
        return (
            f"[Budget - {self._category}] {self._period_start.isoformat()} to "
            f"{self._period_end.isoformat()} | Spent: {self._spent:.2f} / "
            f"{self._limit_amount:.2f} ({self.utilization_percent():.1f}%) | "
            f"Remaining: {self.calculate_remaining():.2f} | Status: {self.get_status()}"
        )
