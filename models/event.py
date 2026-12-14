"""Event domain model inheriting from ScheduledItem."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Optional

from .scheduled_item import ScheduledItem


class Event(ScheduledItem):
    """A personal or social occasion with optional in-app reminder notification."""

    def __init__(
        self,
        user_id: int,
        title: str,
        event_date: date,
        event_time: time,
        event_type: str = "Personal",
        description: str = "",
        notify_before_minutes: Optional[int] = None,
        item_id: Optional[int] = None,
    ) -> None:
        super().__init__(
            user_id=user_id,
            title=title,
            item_date=event_date,
            description=description,
            item_id=item_id,
        )
        if not isinstance(event_time, time):
            raise ValueError("Event time must be a valid time object.")
        self._event_time: time = event_time
        self.event_type = event_type
        self._notify_before_minutes: Optional[int] = None
        self.set_notification(notify_before_minutes)

    @property
    def event_time(self) -> time:
        return self._event_time

    @event_time.setter
    def event_time(self, value: time) -> None:
        if not isinstance(value, time):
            raise ValueError("Event time must be a valid time object.")
        self._event_time = value

    @property
    def event_type(self) -> str:
        return self._event_type

    @event_type.setter
    def event_type(self, value: str) -> None:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("Event category/type cannot be empty.")
        self._event_type = cleaned

    @property
    def notify_before_minutes(self) -> Optional[int]:
        return self._notify_before_minutes

    def set_notification(self, minutes: Optional[int]) -> None:
        """Configure in-app reminder lead time in minutes before the event (FR10)."""
        if minutes is None:
            self._notify_before_minutes = None
            return
        if not isinstance(minutes, int) or minutes <= 0:
            raise ValueError(
                "Reminder lead time must be a positive number of minutes before the event."
            )
        self._notify_before_minutes = minutes

    def get_event_datetime(self) -> datetime:
        return datetime.combine(self._date, self._event_time)

    def get_reminder_datetime(self) -> Optional[datetime]:
        if self._notify_before_minutes is None:
            return None
        return self.get_event_datetime() - timedelta(minutes=self._notify_before_minutes)

    def should_trigger_notification(self, now: Optional[datetime] = None) -> bool:
        """Return True if an in-app notification should be shown at `now`."""
        reminder_dt = self.get_reminder_datetime()
        if reminder_dt is None:
            return False
        current = now or datetime.now()
        return reminder_dt <= current <= self.get_event_datetime()

    def trigger_notification(self, now: Optional[datetime] = None) -> Optional[str]:
        """Return formatted in-app notification text if due, else None."""
        if not self.should_trigger_notification(now):
            return None
        return (
            f"REMINDER: Upcoming {self._event_type} event '{self._title}' on "
            f"{self._date.isoformat()} at {self._event_time.strftime('%H:%M')}."
        )

    def get_summary(self) -> str:
        reminder_str = (
            f" | Reminder: {self._notify_before_minutes}m before"
            if self._notify_before_minutes is not None
            else ""
        )
        return (
            f"[Event - {self._event_type}] {self._date.isoformat()} "
            f"{self._event_time.strftime('%H:%M')} | {self._title}{reminder_str}"
        )
