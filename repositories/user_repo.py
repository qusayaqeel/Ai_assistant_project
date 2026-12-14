"""SQLite implementation of IUserRepository."""

from __future__ import annotations

import sqlite3
from typing import Optional

from models.user import User
from .database import DatabaseManager
from .interfaces import IUserRepository


class SQLiteUserRepository(IUserRepository):
    """Handles persistence of User records in SQLite."""

    def __init__(self, db: DatabaseManager) -> None:
        self._conn = db.connection

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            user_id=row["user_id"],
            name=row["name"],
            email=row["email"],
            password_hash=row["password_hash"],
        )

    def create(self, user: User) -> User:
        cursor = self._conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (user.name, user.email, user.password_hash),
        )
        self._conn.commit()
        user.user_id = int(cursor.lastrowid)
        return user

    def get_by_id(self, user_id: int) -> Optional[User]:
        row = self._conn.execute(
            "SELECT user_id, name, email, password_hash FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return self._row_to_user(row) if row else None

    def get_by_email(self, email: str) -> Optional[User]:
        row = self._conn.execute(
            "SELECT user_id, name, email, password_hash FROM users WHERE LOWER(email) = LOWER(?)",
            (email.strip(),),
        ).fetchone()
        return self._row_to_user(row) if row else None

    def update(self, user: User) -> bool:
        cursor = self._conn.execute(
            "UPDATE users SET name = ?, email = ?, password_hash = ? WHERE user_id = ?",
            (user.name, user.email, user.password_hash, user.user_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0
