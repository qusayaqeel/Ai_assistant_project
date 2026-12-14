"""SQLite implementation of IGoalRepository (user-scoped)."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import List, Optional

from models.goal import Goal
from .database import DatabaseManager
from .interfaces import IGoalRepository


class SQLiteGoalRepository(IGoalRepository):
    """Handles persistence of personal Goals with strict user isolation."""

    def __init__(self, db: DatabaseManager) -> None:
        self._conn = db.connection

    @staticmethod
    def _row_to_goal(row: sqlite3.Row) -> Goal:
        return Goal(
            goal_id=row["goal_id"],
            user_id=row["user_id"],
            title=row["title"],
            category=row["category"],
            target_date=date.fromisoformat(row["target_date"]),
            description=row["description"],
            progress=row["progress"],
        )

    def create(self, goal: Goal) -> Goal:
        cursor = self._conn.execute(
            """
            INSERT INTO goals (user_id, title, category, target_date, description, progress)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                goal.user_id,
                goal.title,
                goal.category,
                goal.target_date.isoformat(),
                goal.description,
                goal.progress,
            ),
        )
        self._conn.commit()
        goal.goal_id = int(cursor.lastrowid)
        return goal

    def get_by_id(self, user_id: int, goal_id: int) -> Optional[Goal]:
        row = self._conn.execute(
            "SELECT * FROM goals WHERE user_id = ? AND goal_id = ?",
            (user_id, goal_id),
        ).fetchone()
        return self._row_to_goal(row) if row else None

    def list_by_user(self, user_id: int) -> List[Goal]:
        rows = self._conn.execute(
            "SELECT * FROM goals WHERE user_id = ? ORDER BY target_date ASC, goal_id ASC",
            (user_id,),
        ).fetchall()
        return [self._row_to_goal(r) for r in rows]

    def update(self, goal: Goal) -> bool:
        cursor = self._conn.execute(
            """
            UPDATE goals
            SET title = ?, category = ?, target_date = ?, description = ?, progress = ?
            WHERE goal_id = ? AND user_id = ?
            """,
            (
                goal.title,
                goal.category,
                goal.target_date.isoformat(),
                goal.description,
                goal.progress,
                goal.goal_id,
                goal.user_id,
            ),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def delete(self, user_id: int, goal_id: int) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM goals WHERE goal_id = ? AND user_id = ?",
            (goal_id, user_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0
