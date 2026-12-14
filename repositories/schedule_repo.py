"""SQLite implementation of IScheduleRepository (user-scoped)."""

from __future__ import annotations

import sqlite3
from datetime import date, time
from typing import List, Optional

from models.appointment import Appointment
from models.event import Event
from models.task import Task
from .database import DatabaseManager
from .interfaces import IScheduleRepository


class SQLiteScheduleRepository(IScheduleRepository):
    """Handles persistence of Appointments, Tasks, and Events with strict user isolation."""

    def __init__(self, db: DatabaseManager) -> None:
        self._conn = db.connection

    # --- Appointments ---
    @staticmethod
    def _row_to_appointment(row: sqlite3.Row) -> Appointment:
        return Appointment(
            item_id=row["item_id"],
            user_id=row["user_id"],
            title=row["title"],
            item_date=date.fromisoformat(row["date"]),
            start_time=time.fromisoformat(row["start_time"]),
            end_time=time.fromisoformat(row["end_time"]),
            location=row["location"],
            description=row["description"],
        )

    def create_appointment(self, appointment: Appointment) -> Appointment:
        cursor = self._conn.execute(
            """
            INSERT INTO appointments (user_id, title, date, start_time, end_time, location, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                appointment.user_id,
                appointment.title,
                appointment.date.isoformat(),
                appointment.start_time.strftime("%H:%M"),
                appointment.end_time.strftime("%H:%M"),
                appointment.location,
                appointment.description,
            ),
        )
        self._conn.commit()
        appointment.item_id = int(cursor.lastrowid)
        return appointment

    def get_appointment(self, user_id: int, item_id: int) -> Optional[Appointment]:
        row = self._conn.execute(
            "SELECT * FROM appointments WHERE user_id = ? AND item_id = ?",
            (user_id, item_id),
        ).fetchone()
        return self._row_to_appointment(row) if row else None

    def list_appointments(
        self,
        user_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[Appointment]:
        query = "SELECT * FROM appointments WHERE user_id = ?"
        params: list[object] = [user_id]
        if start_date is not None:
            query += " AND date >= ?"
            params.append(start_date.isoformat())
        if end_date is not None:
            query += " AND date <= ?"
            params.append(end_date.isoformat())
        query += " ORDER BY date ASC, start_time ASC"
        rows = self._conn.execute(query, params).fetchall()
        return [self._row_to_appointment(r) for r in rows]

    def update_appointment(self, appointment: Appointment) -> bool:
        cursor = self._conn.execute(
            """
            UPDATE appointments
            SET title = ?, date = ?, start_time = ?, end_time = ?, location = ?, description = ?
            WHERE item_id = ? AND user_id = ?
            """,
            (
                appointment.title,
                appointment.date.isoformat(),
                appointment.start_time.strftime("%H:%M"),
                appointment.end_time.strftime("%H:%M"),
                appointment.location,
                appointment.description,
                appointment.item_id,
                appointment.user_id,
            ),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def delete_appointment(self, user_id: int, item_id: int) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM appointments WHERE item_id = ? AND user_id = ?",
            (item_id, user_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    # --- Tasks ---
    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> Task:
        return Task(
            item_id=row["item_id"],
            user_id=row["user_id"],
            title=row["title"],
            due_date=date.fromisoformat(row["due_date"]),
            priority=row["priority"],
            status=row["status"],
            description=row["description"],
        )

    def create_task(self, task: Task) -> Task:
        cursor = self._conn.execute(
            """
            INSERT INTO tasks (user_id, title, due_date, priority, status, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                task.user_id,
                task.title,
                task.due_date.isoformat(),
                task.priority,
                task.status,
                task.description,
            ),
        )
        self._conn.commit()
        task.item_id = int(cursor.lastrowid)
        return task

    def get_task(self, user_id: int, item_id: int) -> Optional[Task]:
        row = self._conn.execute(
            "SELECT * FROM tasks WHERE user_id = ? AND item_id = ?",
            (user_id, item_id),
        ).fetchone()
        return self._row_to_task(row) if row else None

    def list_tasks(self, user_id: int) -> List[Task]:
        rows = self._conn.execute(
            "SELECT * FROM tasks WHERE user_id = ? ORDER BY due_date ASC, item_id ASC",
            (user_id,),
        ).fetchall()
        return [self._row_to_task(r) for r in rows]

    def update_task(self, task: Task) -> bool:
        cursor = self._conn.execute(
            """
            UPDATE tasks
            SET title = ?, due_date = ?, priority = ?, status = ?, description = ?
            WHERE item_id = ? AND user_id = ?
            """,
            (
                task.title,
                task.due_date.isoformat(),
                task.priority,
                task.status,
                task.description,
                task.item_id,
                task.user_id,
            ),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def delete_task(self, user_id: int, item_id: int) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM tasks WHERE item_id = ? AND user_id = ?",
            (item_id, user_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    # --- Events ---
    @staticmethod
    def _row_to_event(row: sqlite3.Row) -> Event:
        return Event(
            item_id=row["item_id"],
            user_id=row["user_id"],
            title=row["title"],
            event_date=date.fromisoformat(row["event_date"]),
            event_time=time.fromisoformat(row["event_time"]),
            event_type=row["event_type"],
            description=row["description"],
            notify_before_minutes=row["notify_before_minutes"],
        )

    def create_event(self, event: Event) -> Event:
        cursor = self._conn.execute(
            """
            INSERT INTO events (
                user_id, title, event_date, event_time, event_type, description, notify_before_minutes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.user_id,
                event.title,
                event.date.isoformat(),
                event.event_time.strftime("%H:%M"),
                event.event_type,
                event.description,
                event.notify_before_minutes,
            ),
        )
        self._conn.commit()
        event.item_id = int(cursor.lastrowid)
        return event

    def get_event(self, user_id: int, item_id: int) -> Optional[Event]:
        row = self._conn.execute(
            "SELECT * FROM events WHERE user_id = ? AND item_id = ?",
            (user_id, item_id),
        ).fetchone()
        return self._row_to_event(row) if row else None

    def list_events(
        self,
        user_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[Event]:
        query = "SELECT * FROM events WHERE user_id = ?"
        params: list[object] = [user_id]
        if start_date is not None:
            query += " AND event_date >= ?"
            params.append(start_date.isoformat())
        if end_date is not None:
            query += " AND event_date <= ?"
            params.append(end_date.isoformat())
        query += " ORDER BY event_date ASC, event_time ASC"
        rows = self._conn.execute(query, params).fetchall()
        return [self._row_to_event(r) for r in rows]

    def update_event(self, event: Event) -> bool:
        cursor = self._conn.execute(
            """
            UPDATE events
            SET title = ?, event_date = ?, event_time = ?, event_type = ?,
                description = ?, notify_before_minutes = ?
            WHERE item_id = ? AND user_id = ?
            """,
            (
                event.title,
                event.date.isoformat(),
                event.event_time.strftime("%H:%M"),
                event.event_type,
                event.description,
                event.notify_before_minutes,
                event.item_id,
                event.user_id,
            ),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def delete_event(self, user_id: int, item_id: int) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM events WHERE item_id = ? AND user_id = ?",
            (item_id, user_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0
