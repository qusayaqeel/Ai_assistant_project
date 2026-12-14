"""Task domain model inheriting from ScheduledItem."""

from __future__ import annotations

from datetime import date
from typing import Optional

from .scheduled_item import ScheduledItem


class Task(ScheduledItem):
    """A personal responsibility with due date, priority, and lifecycle status."""

    VALID_PRIORITIES = ("Low", "Medium", "High")
    VALID_STATUSES = ("Pending", "In Progress", "Completed", "Overdue")
    USER_SETTABLE_STATUSES = ("Pending", "In Progress", "Completed")

    _STATUS_BADGES = {
        "Pending": "[PENDING]",
        "In Progress": "[IN PROGRESS]",
        "Completed": "[COMPLETED]",
        "Overdue": "[OVERDUE!]",
    }

    def __init__(
        self,
        user_id: int,
        title: str,
        due_date: date,
        priority: str = "Medium",
        status: str = "Pending",
        description: str = "",
        item_id: Optional[int] = None,
    ) -> None:
        super().__init__(
            user_id=user_id,
            title=title,
            item_date=due_date,
            description=description,
            item_id=item_id,
        )
        self.priority = priority
        self._status = self._validate_status(status)

    @property
    def due_date(self) -> date:
        return self._date

    @due_date.setter
    def due_date(self, value: date) -> None:
        self.date = value

    @property
    def priority(self) -> str:
        return self._priority

    @priority.setter
    def priority(self, value: str) -> None:
        normalized = (value or "").strip().title()
        if normalized not in self.VALID_PRIORITIES:
            raise ValueError(
                f"Priority must be one of: {', '.join(self.VALID_PRIORITIES)}."
            )
        self._priority = normalized

    @property
    def status(self) -> str:
        return self._status

    @classmethod
    def _validate_status(cls, value: str) -> str:
        cleaned = (value or "").strip()
        for valid in cls.VALID_STATUSES:
            if cleaned.lower() == valid.lower():
                return valid
        raise ValueError(f"Status must be one of: {', '.join(cls.VALID_STATUSES)}.")

    def set_status(self, new_status: str) -> None:
        """Transition task status (Pending, In Progress, Completed, Overdue)."""
        self._status = self._validate_status(new_status)

    def mark_completed(self) -> None:
        """Mark the task as Completed."""
        self._status = "Completed"

    def is_overdue(self, reference_date: Optional[date] = None) -> bool:
        """Return True if the task is uncompleted and past its due date."""
        today = reference_date or date.today()
        return self._status != "Completed" and self._date < today

    def refresh_overdue_status(self, reference_date: Optional[date] = None) -> bool:
        """Automatically mark uncompleted past-due tasks as Overdue (FR6).

        Returns True if the status changed.
        """
        if self.is_overdue(reference_date) and self._status != "Overdue":
            self._status = "Overdue"
            return True
        return False

    def get_summary(self) -> str:
        badge = self._STATUS_BADGES.get(self._status, f"[{self._status.upper()}]")
        return (
            f"[Task] {badge} {self._title} | Due: {self._date.isoformat()} | "
            f"Priority: {self._priority}"
        )
