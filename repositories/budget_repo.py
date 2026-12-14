"""SQLite implementation of IBudgetRepository (user-scoped)."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import List, Optional

from models.finance import Budget, Expense
from .database import DatabaseManager
from .interfaces import IBudgetRepository


class SQLiteBudgetRepository(IBudgetRepository):
    """Handles persistence of Budgets and Expenses with strict user isolation."""

    def __init__(self, db: DatabaseManager) -> None:
        self._conn = db.connection

    def _row_to_budget(self, row: sqlite3.Row) -> Budget:
        budget = Budget(
            budget_id=row["budget_id"],
            user_id=row["user_id"],
            category=row["category"],
            period_start=date.fromisoformat(row["period_start"]),
            period_end=date.fromisoformat(row["period_end"]),
            limit_amount=row["limit_amount"],
            threshold=row["threshold"],
        )
        budget.spent = self.calculate_spent_for_budget(budget)
        return budget

    @staticmethod
    def _row_to_expense(row: sqlite3.Row) -> Expense:
        return Expense(
            expense_id=row["expense_id"],
            user_id=row["user_id"],
            budget_id=row["budget_id"],
            amount=row["amount"],
            expense_date=date.fromisoformat(row["expense_date"]),
            category=row["category"],
            description=row["description"],
        )

    # --- Budgets ---
    def create_budget(self, budget: Budget) -> Budget:
        cursor = self._conn.execute(
            """
            INSERT INTO budgets (user_id, category, period_start, period_end, limit_amount, threshold)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                budget.user_id,
                budget.category,
                budget.period_start.isoformat(),
                budget.period_end.isoformat(),
                budget.limit_amount,
                budget.threshold,
            ),
        )
        self._conn.commit()
        budget.budget_id = int(cursor.lastrowid)
        budget.spent = self.calculate_spent_for_budget(budget)
        return budget

    def get_budget(self, user_id: int, budget_id: int) -> Optional[Budget]:
        row = self._conn.execute(
            "SELECT * FROM budgets WHERE user_id = ? AND budget_id = ?",
            (user_id, budget_id),
        ).fetchone()
        return self._row_to_budget(row) if row else None

    def list_budgets(self, user_id: int) -> List[Budget]:
        rows = self._conn.execute(
            "SELECT * FROM budgets WHERE user_id = ? ORDER BY period_start DESC, category ASC",
            (user_id,),
        ).fetchall()
        return [self._row_to_budget(r) for r in rows]

    def update_budget(self, budget: Budget) -> bool:
        cursor = self._conn.execute(
            """
            UPDATE budgets
            SET category = ?, period_start = ?, period_end = ?, limit_amount = ?, threshold = ?
            WHERE budget_id = ? AND user_id = ?
            """,
            (
                budget.category,
                budget.period_start.isoformat(),
                budget.period_end.isoformat(),
                budget.limit_amount,
                budget.threshold,
                budget.budget_id,
                budget.user_id,
            ),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def delete_budget(self, user_id: int, budget_id: int) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM budgets WHERE budget_id = ? AND user_id = ?",
            (budget_id, user_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    # --- Expenses ---
    def create_expense(self, expense: Expense) -> Expense:
        cursor = self._conn.execute(
            """
            INSERT INTO expenses (user_id, budget_id, amount, expense_date, category, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                expense.user_id,
                expense.budget_id,
                expense.amount,
                expense.date.isoformat(),
                expense.category,
                expense.description,
            ),
        )
        self._conn.commit()
        expense.expense_id = int(cursor.lastrowid)
        return expense

    def get_expense(self, user_id: int, expense_id: int) -> Optional[Expense]:
        row = self._conn.execute(
            "SELECT * FROM expenses WHERE user_id = ? AND expense_id = ?",
            (user_id, expense_id),
        ).fetchone()
        return self._row_to_expense(row) if row else None

    def list_expenses(
        self,
        user_id: int,
        category: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> List[Expense]:
        query = "SELECT * FROM expenses WHERE user_id = ?"
        params: list[object] = [user_id]
        if category:
            query += " AND LOWER(category) = LOWER(?)"
            params.append(category.strip())
        if start_date is not None:
            query += " AND expense_date >= ?"
            params.append(start_date.isoformat())
        if end_date is not None:
            query += " AND expense_date <= ?"
            params.append(end_date.isoformat())
        query += " ORDER BY expense_date DESC, expense_id DESC"
        rows = self._conn.execute(query, params).fetchall()
        return [self._row_to_expense(r) for r in rows]

    def update_expense(self, expense: Expense) -> bool:
        cursor = self._conn.execute(
            """
            UPDATE expenses
            SET budget_id = ?, amount = ?, expense_date = ?, category = ?, description = ?
            WHERE expense_id = ? AND user_id = ?
            """,
            (
                expense.budget_id,
                expense.amount,
                expense.date.isoformat(),
                expense.category,
                expense.description,
                expense.expense_id,
                expense.user_id,
            ),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def delete_expense(self, user_id: int, expense_id: int) -> bool:
        cursor = self._conn.execute(
            "DELETE FROM expenses WHERE expense_id = ? AND user_id = ?",
            (expense_id, user_id),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def calculate_spent_for_budget(self, budget: Budget) -> float:
        row = self._conn.execute(
            """
            SELECT COALESCE(SUM(amount), 0.0) AS total_spent
            FROM expenses
            WHERE user_id = ?
              AND LOWER(category) = LOWER(?)
              AND expense_date >= ?
              AND expense_date <= ?
            """,
            (
                budget.user_id,
                budget.category,
                budget.period_start.isoformat(),
                budget.period_end.isoformat(),
            ),
        ).fetchone()
        return round(float(row["total_spent"]), 2) if row else 0.0
