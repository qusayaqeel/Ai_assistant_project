"""Goal domain model with progress validation and automatic status derivation."""

from __future__ import annotations

from datetime import date
from typing import Optional


class Goal:
    """Represents a personal goal with progress tracking (0-100%)."""

    def __init__(
        self,
        user_id: int,
        title: str,
        category: str,
        target_date: date,
        description: str = "",
        progress: float = 0.0,
        goal_id: Optional[int] = None,
    ) -> None:
        self._goal_id: Optional[int] = goal_id
        self._user_id: int = user_id
        self.title = title
        self.category = category
        self.target_date = target_date
        self.description = description
        self._progress: float = 0.0
        self.update_progress(progress)

    @property
    def goal_id(self) -> Optional[int]:
        return self._goal_id

    @goal_id.setter
    def goal_id(self, value: int) -> None:
        self._goal_id = value

    @property
    def user_id(self) -> int:
        return self._user_id

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("Goal title cannot be empty.")
        self._title = cleaned

    @property
    def category(self) -> str:
        return self._category

    @category.setter
    def category(self, value: str) -> None:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("Goal category cannot be empty.")
        self._category = cleaned

    @property
    def target_date(self) -> date:
        return self._target_date

    @target_date.setter
    def target_date(self, value: date) -> None:
        if not isinstance(value, date):
            raise ValueError("Target date must be a valid date object.")
        self._target_date = value

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str) -> None:
        self._description = (value or "").strip()

    @property
    def progress(self) -> float:
        return self._progress

    def update_progress(self, percent: float) -> None:
        """Update goal completion percentage (0-100%); auto-completes at 100% (FR8)."""
        if percent < 0 or percent > 100:
            raise ValueError("Goal progress must be between 0% and 100%.")
        self._progress = round(float(percent), 2)

    def get_status(self) -> str:
        """Derive lifecycle state per Section 14.2 Goal State Transition Diagram."""
        if self._progress <= 0:
            return "Not Started"
        if self._progress >= 100:
            return "Completed"
        return "In Progress"

    def get_progress_bar(self, width: int = 20) -> str:
        """Return an ASCII visual progress indicator."""
        filled = int(round((self._progress / 100.0) * width))
        return f"[{'#' * filled}{'-' * (width - filled)}] {self._progress:.0f}%"

    def get_summary(self) -> str:
        return (
            f"[Goal - {self._category}] {self._title} | "
            f"{self.get_progress_bar(10)} ({self.get_status()}) | "
            f"Target: {self._target_date.isoformat()}"
        )
