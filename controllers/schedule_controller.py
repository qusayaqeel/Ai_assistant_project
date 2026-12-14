"""Schedule controller for Appointments, Tasks, and Events (FR4-FR6, FR9-FR10)."""

from __future__ import annotations

import calendar
from datetime import date, datetime, time, timedelta
from typing import List, Optional, Tuple

from models.appointment import Appointment
from models.event import Event
from models.task import Task
from repositories.interfaces import IScheduleRepository


class ScheduleController:
    """Manages appointments (with conflict alerts), tasks (with auto-Overdue), and events."""

    def __init__(self, schedule_repo: IScheduleRepository) -> None:
        self._repo = schedule_repo

    # =========================================================================
    # Appointments (FR4, FR5)
    # =========================================================================
    def find_appointment_conflicts(
        self, user_id: int, candidate: Appointment
    ) -> List[Appointment]:
        """Return any existing appointments for this user that overlap `candidate`."""
        same_day = self._repo.list_appointments(
            user_id=user_id,
            start_date=candidate.date,
            end_date=candidate.date,
        )
        return candidate.check_conflict(same_day)

    def add_appointment(
        self,
        user_id: int,
        title: str,
        item_date: date,
        start_time: time,
        end_time: time,
        location: str = "",
        description: str = "",
        allow_conflict: bool = False,
    ) -> Tuple[Optional[Appointment], List[Appointment]]:
        """Add an appointment with FR5 non-blocking conflict detection.

        If conflicts exist and `allow_conflict` is False, returns (None, conflicts)
        so the caller can alert the user to Confirm or Reschedule.
        """
        candidate = Appointment(
            user_id=user_id,
            title=title,
            item_date=item_date,
            start_time=start_time,
            end_time=end_time,
            location=location,
            description=description,
        )
        conflicts = self.find_appointment_conflicts(user_id, candidate)
        if conflicts and not allow_conflict:
            return None, conflicts
        saved = self._repo.create_appointment(candidate)
        return saved, conflicts

    def get_appointments(
        self,
        user_id: int,
        view_mode: str = "all",
        reference_date: Optional[date] = None,
    ) -> List[Appointment]:
        """Retrieve appointments organized by day, week, month, or all (FR4)."""
        ref = reference_date or date.today()
        mode = (view_mode or "all").strip().lower()

        if mode == "day":
            return self._repo.list_appointments(user_id, start_date=ref, end_date=ref)
        if mode == "week":
            week_start = ref - timedelta(days=ref.weekday())
            week_end = week_start + timedelta(days=6)
            return self._repo.list_appointments(
                user_id, start_date=week_start, end_date=week_end
            )
        if mode == "month":
            month_start = ref.replace(day=1)
            last_day = calendar.monthrange(ref.year, ref.month)[1]
            month_end = ref.replace(day=last_day)
            return self._repo.list_appointments(
                user_id, start_date=month_start, end_date=month_end
            )
        if mode == "all":
            return self._repo.list_appointments(user_id)
        raise ValueError("View mode must be one of: day, week, month, all.")

    def edit_appointment(
        self,
        user_id: int,
        item_id: int,
        title: Optional[str] = None,
        item_date: Optional[date] = None,
        start_time: Optional[time] = None,
        end_time: Optional[time] = None,
        location: Optional[str] = None,
        description: Optional[str] = None,
        allow_conflict: bool = False,
    ) -> Tuple[Optional[Appointment], List[Appointment]]:
        """Edit an existing appointment with FR5 conflict detection."""
        existing = self._repo.get_appointment(user_id, item_id)
        if existing is None:
            raise ValueError("Appointment not found.")

        updated = Appointment(
            item_id=existing.item_id,
            user_id=user_id,
            title=title if title is not None else existing.title,
            item_date=item_date if item_date is not None else existing.date,
            start_time=start_time if start_time is not None else existing.start_time,
            end_time=end_time if end_time is not None else existing.end_time,
            location=location if location is not None else existing.location,
            description=description if description is not None else existing.description,
        )
        conflicts = self.find_appointment_conflicts(user_id, updated)
        if conflicts and not allow_conflict:
            return None, conflicts

        self._repo.update_appointment(updated)
        return updated, conflicts

    def delete_appointment(self, user_id: int, item_id: int) -> bool:
        return self._repo.delete_appointment(user_id, item_id)

    # =========================================================================
    # Tasks (FR6)
    # =========================================================================
    def add_task(
        self,
        user_id: int,
        title: str,
        due_date: date,
        priority: str = "Medium",
        description: str = "",
        allow_past_due: bool = False,
        reference_date: Optional[date] = None,
    ) -> Task:
        """Create a new task starting with status Pending (FR6 / UC5)."""
        today = reference_date or date.today()
        if not allow_past_due and due_date < today:
            raise ValueError("Task due date cannot be in the past.")

        task = Task(
            user_id=user_id,
            title=title,
            due_date=due_date,
            priority=priority,
            status="Pending",
            description=description,
        )
        return self._repo.create_task(task)

    def refresh_overdue_tasks(
        self, user_id: int, reference_date: Optional[date] = None
    ) -> List[Task]:
        """Automatically mark any uncompleted past-due tasks as Overdue (FR6)."""
        tasks = self._repo.list_tasks(user_id)
        for task in tasks:
            if task.refresh_overdue_status(reference_date=reference_date):
                self._repo.update_task(task)
        return tasks

    def get_tasks(
        self,
        user_id: int,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        reference_date: Optional[date] = None,
    ) -> List[Task]:
        """Return tasks (after refreshing Overdue statuses), optionally filtered."""
        tasks = self.refresh_overdue_tasks(user_id, reference_date=reference_date)
        if status:
            tasks = [t for t in tasks if t.status.lower() == status.strip().lower()]
        if priority:
            tasks = [t for t in tasks if t.priority.lower() == priority.strip().lower()]
        return tasks

    def update_task_status(
        self, user_id: int, item_id: int, new_status: str
    ) -> Task:
        """Update a task's status (Pending / In Progress / Completed)."""
        task = self._repo.get_task(user_id, item_id)
        if task is None:
            raise ValueError("Task not found.")
        task.set_status(new_status)
        self._repo.update_task(task)
        return task

    def edit_task(
        self,
        user_id: int,
        item_id: int,
        title: Optional[str] = None,
        due_date: Optional[date] = None,
        priority: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Task:
        task = self._repo.get_task(user_id, item_id)
        if task is None:
            raise ValueError("Task not found.")
        if title is not None:
            task.title = title
        if due_date is not None:
            task.due_date = due_date
        if priority is not None:
            task.priority = priority
        if description is not None:
            task.description = description
        task.refresh_overdue_status()
        self._repo.update_task(task)
        return task

    def delete_task(self, user_id: int, item_id: int) -> bool:
        return self._repo.delete_task(user_id, item_id)

    # =========================================================================
    # Events & In-App Notifications (FR9, FR10)
    # =========================================================================
    def add_event(
        self,
        user_id: int,
        title: str,
        event_date: date,
        event_time: time,
        event_type: str = "Personal",
        description: str = "",
        notify_before_minutes: Optional[int] = None,
        allow_past_date: bool = False,
        reference_date: Optional[date] = None,
    ) -> Event:
        """Create a personal or social event with optional in-app reminder."""
        today = reference_date or date.today()
        if not allow_past_date and event_date < today:
            raise ValueError("Event date cannot be in the past.")

        event = Event(
            user_id=user_id,
            title=title,
            event_date=event_date,
            event_time=event_time,
            event_type=event_type,
            description=description,
            notify_before_minutes=notify_before_minutes,
        )
        return self._repo.create_event(event)

    def get_events(self, user_id: int) -> List[Event]:
        return self._repo.list_events(user_id)

    def edit_event(
        self,
        user_id: int,
        item_id: int,
        title: Optional[str] = None,
        event_date: Optional[date] = None,
        event_time: Optional[time] = None,
        event_type: Optional[str] = None,
        description: Optional[str] = None,
        notify_before_minutes: Optional[int] = None,
        update_notification: bool = False,
    ) -> Event:
        event = self._repo.get_event(user_id, item_id)
        if event is None:
            raise ValueError("Event not found.")
        if title is not None:
            event.title = title
        if event_date is not None:
            event.date = event_date
        if event_time is not None:
            event.event_time = event_time
        if event_type is not None:
            event.event_type = event_type
        if description is not None:
            event.description = description
        if update_notification:
            event.set_notification(notify_before_minutes)
        self._repo.update_event(event)
        return event

    def delete_event(self, user_id: int, item_id: int) -> bool:
        return self._repo.delete_event(user_id, item_id)

    def get_due_notifications(
        self, user_id: int, now: Optional[datetime] = None
    ) -> List[Tuple[Event, str]]:
        """Return all in-app event notifications whose reminder time has been reached (FR10)."""
        current = now or datetime.now()
        due: List[Tuple[Event, str]] = []
        for event in self._repo.list_events(user_id):
            msg = event.trigger_notification(now=current)
            if msg is not None:
                due.append((event, msg))
        return due
