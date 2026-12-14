"""Appointment domain model inheriting from ScheduledItem."""

from __future__ import annotations

from datetime import date, time
from typing import Iterable, List, Optional

from .scheduled_item import ScheduledItem


class Appointment(ScheduledItem):
    """A scheduled commitment with a specific date, start time, and end time."""

    def __init__(
        self,
        user_id: int,
        title: str,
        item_date: date,
        start_time: time,
        end_time: time,
        location: str = "",
        description: str = "",
        item_id: Optional[int] = None,
    ) -> None:
        super().__init__(
            user_id=user_id,
            title=title,
            item_date=item_date,
            description=description,
            item_id=item_id,
        )
        self._validate_times(start_time, end_time)
        self._start_time: time = start_time
        self._end_time: time = end_time
        self._location: str = (location or "").strip()

    @staticmethod
    def _validate_times(start_time: time, end_time: time) -> None:
        if not isinstance(start_time, time) or not isinstance(end_time, time):
            raise ValueError("Start time and end time must be valid time objects.")
        if end_time <= start_time:
            raise ValueError("End time must be after start time.")

    @property
    def start_time(self) -> time:
        return self._start_time

    @property
    def end_time(self) -> time:
        return self._end_time

    @property
    def location(self) -> str:
        return self._location

    @location.setter
    def location(self, value: str) -> None:
        self._location = (value or "").strip()

    def reschedule(self, new_date: date, start_time: time, end_time: time) -> None:
        """Update the appointment date and time window after validation."""
        self._validate_times(start_time, end_time)
        self.date = new_date
        self._start_time = start_time
        self._end_time = end_time

    def overlaps_with(self, other: Appointment) -> bool:
        """Check FR5 overlap rule: Start_A < End_B and Start_B < End_A on same date.

        Touching intervals (e.g., 10:00-11:00 and 11:00-12:00) do not overlap.
        """
        if self._item_id is not None and other.item_id == self._item_id:
            return False
        if self._date != other.date:
            return False
        return self._start_time < other.end_time and other.start_time < self._end_time

    def check_conflict(self, others: Iterable[Appointment]) -> List[Appointment]:
        """Return all appointments from `others` that conflict with this one."""
        return [other for other in others if self.overlaps_with(other)]

    def get_summary(self) -> str:
        loc = f" @ {self._location}" if self._location else ""
        notes = f" — {self._description}" if self._description else ""
        return (
            f"[Appointment] {self._date.isoformat()} "
            f"{self._start_time.strftime('%H:%M')}-{self._end_time.strftime('%H:%M')} | "
            f"{self._title}{loc}{notes}"
        )
