"""Abstract base class for all scheduled items (Appointment, Task, Event)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Optional


class ScheduledItem(ABC):
    """Abstract parent class holding shared attributes and polymorphic contract."""

    def __init__(
        self,
        user_id: int,
        title: str,
        item_date: date,
        description: str = "",
        item_id: Optional[int] = None,
    ) -> None:
        self._item_id: Optional[int] = item_id
        self._user_id: int = user_id
        self.title = title
        self.date = item_date
        self.description = description

    @property
    def item_id(self) -> Optional[int]:
        return self._item_id

    @item_id.setter
    def item_id(self, value: int) -> None:
        self._item_id = value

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
            raise ValueError("Title cannot be empty.")
        self._title = cleaned

    @property
    def date(self) -> date:
        return self._date

    @date.setter
    def date(self, value: date) -> None:
        if not isinstance(value, date):
            raise ValueError("Date must be a valid date object.")
        self._date = value

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str) -> None:
        self._description = (value or "").strip()

    def update(self, title: str, item_date: date, description: str = "") -> None:
        """Update shared fields of a scheduled item."""
        self.title = title
        self.date = item_date
        self.description = description

    @abstractmethod
    def get_summary(self) -> str:
        """Return a concise, human-readable summary of this scheduled item."""
        raise NotImplementedError
